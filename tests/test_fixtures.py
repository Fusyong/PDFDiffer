"""轻量单元测试：文本 diff 与 PDF 数据源（需先 generate_fixtures）。"""

from __future__ import annotations

import unittest
from pathlib import Path

from pdfdiffer.text_diff import (
    compare_page_text,
    merge_soft_wraps,
    normalize_text,
    page_text_for_diff,
    prepare_diff_lines,
)

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"


class TestTextDiff(unittest.TestCase):
    def test_normalize_and_diff(self) -> None:
        left = "甲句。乙句。"
        right = "甲句。丙句。"
        path, summary, has_diff = compare_page_text(
            left, right, open_browser=False, output_path=str(OUTPUT / "_unit_diff.html")
        )
        self.assertTrue(has_diff)
        self.assertTrue(Path(path).is_file())
        self.assertIn("乙", summary)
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

    def test_english_soft_wrap_joins_with_space(self) -> None:
        raw = "The quick brown\nfox jumps over the lazy dog."
        page = page_text_for_diff(raw)
        self.assertEqual(page, "The quick brown fox jumps over the lazy dog.")
        self.assertEqual(len(prepare_diff_lines(raw)), 1)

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

        path, summary, has_diff = compare_page_text(
            left,
            right_wrapped,
            open_browser=False,
            output_path=str(OUTPUT / "_cjk_insert_diff.html"),
        )
        self.assertTrue(has_diff)
        self.assertIn("卖花人", summary)
        html = Path(path).read_text(encoding="utf-8")
        self.assertIn("发出清脆的声音", html)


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
            lt = left.get_text(0) or ""
            rt = right.get_text(0) or ""
            page_l = page_text_for_diff(lt)
            self.assertIn("brown fox", page_l)  # 英文软换行已拼合
            _, summary, has_diff = compare_page_text(
                lt, rt, open_browser=False, output_path=str(OUTPUT / "_fixture_diff.html")
            )
            self.assertTrue(has_diff)
            self.assertTrue("绵长" in summary or "温柔" in summary or "卖花" in summary)
        finally:
            left.close()
            right.close()


if __name__ == "__main__":
    unittest.main()
