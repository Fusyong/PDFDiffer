"""轻量单元测试：文本 diff 与 PDF 数据源（需先 generate_fixtures）。"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pdfdiffer.settings import (
    prefer_vscode_diff,
    set_prefer_vscode_diff,
    set_text_extract_mode,
    text_extract_mode,
)
from pdfdiffer.text_diff import (
    compare_page_text,
    join_text_pieces,
    merge_soft_wraps,
    normalize_text,
    page_text_for_diff,
    prepare_diff_lines,
    text_for_viewer,
)
from pdfdiffer.sources import StreamGlyph, render_text_stream
from pdfdiffer.vscode_diff import find_vscode_launch

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"


class TestTextDiff(unittest.TestCase):
    def test_normalize_and_diff(self) -> None:
        left = "甲句。乙句。"
        right = "甲句。丙句。"
        result = compare_page_text(
            left, right, open_browser=False, output_path=str(OUTPUT / "_unit_diff.html")
        )
        self.assertTrue(result.has_diff)
        self.assertEqual(result.method, "html")
        self.assertTrue(Path(result.path).is_file())
        self.assertIn("乙", result.summary)
        html = Path(result.path).read_text(encoding="utf-8")
        self.assertIn("side-by-side", html)
        self.assertIn('diffStyle: "char"', html)
        self.assertIn("createTwoFilesPatch", html)
        self.assertNotIn("difflib", html)
        self.assertGreater(len(html), 100_000)
        self.assertEqual(normalize_text("a  \r\n\r\n"), "a")

    def test_merge_soft_wraps_cjk(self) -> None:
        raw = (
            "老屋檐下挂着一串风铃，偶\n"
            "尔被风吹响，发出清脆的声音。孩子们在巷口追逐，笑声落在青\n"
            "石板上。"
        )
        merged = merge_soft_wraps(raw)
        self.assertNotIn("\n", merged)
        self.assertIn("偶尔被风吹响", merged)
        self.assertIn("青石板上", merged)

    def test_text_stream_keeps_breaks_and_inserts_spaces(self) -> None:
        glyphs = [
            StreamGlyph("像", 0, 11, 100, 11, 2.75, True),
            StreamGlyph("素", 0, 11, 118, 11, 2.75, True),
            StreamGlyph("6", 0, 6, 140, 11, 2.75, True),
            StreamGlyph("年", 8.5, 19.5, 140, 11, 2.75, True),
            StreamGlyph("一、", 56, 87.5, 160, 15.4, 3.85, True),
            StreamGlyph("引", 92.1, 107.5, 160, 15.4, 3.85, True),
        ]
        text = render_text_stream(glyphs)
        self.assertEqual(text, "像\n素\n6 年\n一、 引")

    def test_join_text_pieces_keeps_stream_spaces(self) -> None:
        joined = join_text_pieces(["共 ", "128", " 页", "像", "素比较", "brown", "fox"])
        self.assertEqual(joined, "共 128 页像素比较brown fox")

    def test_english_soft_wrap_joins_with_space(self) -> None:
        raw = "The quick brown\nfox jumps over the lazy dog."
        page = page_text_for_diff(raw)
        self.assertEqual(page, "The quick brown fox jumps over the lazy dog.")
        self.assertEqual(len(prepare_diff_lines(raw)), 1)

    def test_viewer_splits_cjk_sentences_not_decimals(self) -> None:
        self.assertEqual(
            text_for_viewer('他说：“春天来了。”孩子们笑了。'),
            "他说：“春天来了。”\n孩子们笑了。",
        )
        self.assertEqual(
            text_for_viewer("版本 3.14 已于 2026 年付印。请核对。"),
            "版本 3.14 已于 2026 年付印。\n请核对。",
        )
        self.assertEqual(text_for_viewer("Hello! 下一句。"), "Hello!\n下一句。")

    def test_settings_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "settings.json")
            with patch.dict(os.environ, {"PDFDIFFER_SETTINGS": path}):
                self.assertTrue(prefer_vscode_diff())
                self.assertEqual(text_extract_mode(), "raw")
                set_prefer_vscode_diff(False)
                set_text_extract_mode("layout")
                self.assertFalse(prefer_vscode_diff())
                self.assertEqual(text_extract_mode(), "layout")
                set_prefer_vscode_diff(True)
                set_text_extract_mode("raw")
                self.assertTrue(prefer_vscode_diff())
                self.assertEqual(text_extract_mode(), "raw")

    def test_vscode_preferred_when_available(self) -> None:
        with patch("pdfdiffer.text_diff.find_vscode_launch", return_value=(r"C:\fake\Code.exe", r"C:\fake\cli.js")), \
             patch("pdfdiffer.text_diff.launch_vscode_diff") as launch, \
             patch("pdfdiffer.text_diff.write_diff_files", return_value=(Path("L.txt"), Path("R.txt"))):
            result = compare_page_text("甲句。", "乙句。", prefer_vscode=True, open_browser=True)
        self.assertEqual(result.method, "vscode")
        self.assertEqual(result.note, "")
        launch.assert_called_once()

    def test_vscode_missing_falls_back_to_html(self) -> None:
        with patch("pdfdiffer.text_diff.find_vscode_launch", return_value=None):
            result = compare_page_text(
                "甲句。",
                "乙句。",
                prefer_vscode=True,
                open_browser=False,
                output_path=str(OUTPUT / "_fallback_diff.html"),
            )
        self.assertEqual(result.method, "html")
        self.assertIn("VS Code", result.note)
        self.assertIn("side-by-side", Path(result.path).read_text(encoding="utf-8"))

    def test_find_vscode_launch_if_installed(self) -> None:
        found = find_vscode_launch()
        if found is None:
            return
        exe, cli = found
        self.assertTrue(exe.lower().endswith("code.exe"))
        self.assertTrue(cli.replace("\\", "/").endswith("resources/app/out/cli.js"))
        self.assertTrue(Path(exe).is_file())
        self.assertTrue(Path(cli).is_file())

    def test_whole_page_as_single_unit(self) -> None:
        """整页合并为一行比较；插入句时共享前后文仍参与字符对齐。"""
        left = (
            "老屋檐下挂着一串风铃，偶尔被风吹响，发出清脆的声音。"
            "孩子们在巷口追逐，笑声落在青石板上。"
        )
        right_wrapped = (
            "老屋檐下挂着一串风铃，偶\n"
            "尔被风吹响，发出清脆的声音。远处传来卖花人的吆喝，巷子里\n"
            "多了几分热闹。孩子们在巷口追逐，笑声落在青石板上。"
        )
        left_units = prepare_diff_lines(left)
        right_units = prepare_diff_lines(right_wrapped)
        self.assertEqual(len(left_units), 1)
        self.assertEqual(len(right_units), 1)
        self.assertIn("发出清脆的声音", left_units[0])
        self.assertIn("发出清脆的声音", right_units[0])
        self.assertIn("卖花人", right_units[0])
        self.assertNotIn("brown\nfox", page_text_for_diff(
            "The quick brown\nfox jumps."
        ))

        viewed = text_for_viewer(right_wrapped)
        self.assertIn("偶尔被风吹响", viewed)
        self.assertIn("远处传来卖花人的吆喝，巷子里多了几分热闹。\n孩子们", viewed)

        result = compare_page_text(
            left,
            right_wrapped,
            open_browser=False,
            output_path=str(OUTPUT / "_cjk_insert_diff.html"),
        )
        self.assertTrue(result.has_diff)
        self.assertIn("卖花人", result.summary)
        html = Path(result.path).read_text(encoding="utf-8")
        self.assertIn("发出清脆的声音", html)
        self.assertIn("卖花人", html)


@unittest.skipUnless(
    (OUTPUT / "page_base.pdf").is_file() and (OUTPUT / "page_revised.pdf").is_file(),
    "先运行 tests/generate_fixtures.ps1",
)
class TestPdfFixtures(unittest.TestCase):
    def test_extract_and_diff_pages(self) -> None:
        from pdfdiffer.sources import PdfDocumentSource

        left = PdfDocumentSource(str(OUTPUT / "page_base.pdf"))
        right = PdfDocumentSource(str(OUTPUT / "page_revised.pdf"))
        try:
            raw = left.get_text(0, "raw") or ""
            layout = left.get_text(0, "layout") or ""
            self.assertNotEqual(raw, layout)
            self.assertIn("PDFDiffer 测试夹具 · page_base", layout)
            self.assertIn("2026 年3 月", layout)
            self.assertIn("像\n素比较", raw)
            self.assertNotIn("像素比较", raw)
            self.assertIn("2026 年 3 月", raw)
            self.assertIn("偶\n尔被风吹响", raw)
            self.assertIn("像素比较", page_text_for_diff(layout))
            self.assertIn("brown fox", page_text_for_diff(layout))
            lt = raw
            rt = right.get_text(0, "raw") or ""
            result = compare_page_text(
                lt,
                rt,
                open_browser=False,
                output_path=str(OUTPUT / "_fixture_diff.html"),
                merge_lines=False,
            )
            self.assertTrue(result.has_diff)
            self.assertTrue(
                "绵长" in result.summary or "温柔" in result.summary or "卖花" in result.summary
            )
        finally:
            left.close()
            right.close()


if __name__ == "__main__":
    unittest.main()
