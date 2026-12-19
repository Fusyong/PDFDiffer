"""按页文本差异。

PDF 抽出的正文常在句中硬换行。先合并软换行，再按中文句末（。！？）
分成若干行，供左右对照使用：未改的句子仍对齐，改动落在句内。

展示时优先调用 VS Code 的 `--diff`。未安装或用户关闭该选项时，
改由浏览器打开 jsdiff + diff2html 的左右对照页。侧栏里的短摘要
仍用标准库 difflib 的字符级 opcode，不参与界面排版。
"""

from __future__ import annotations

import difflib
import webbrowser
from pathlib import Path
from typing import List, NamedTuple

from .jsdiff_report import write_side_by_side_html
from .vscode_diff import find_vscode_launch, launch_vscode_diff, write_diff_files

DEFAULT_OUTPUT = "text_diff.html"
_SENTENCE_ENDERS = set("。！？!?")
_SENTENCE_CLOSERS = set("”’\"'）)】]》」』")


def normalize_text(text: str) -> str:
    """规范化换行与行尾空白。"""
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def join_text_pieces(parts: List[str]) -> str:
    """按书写顺序拼接片段：汉字之间不插空格，拉丁词之间补空格，已有空白保留。"""
    return _join_soft_wrapped_lines(parts)


def _join_soft_wrapped_lines(parts: List[str]) -> str:
    """合并软换行：汉字之间不插空格，拉丁词之间补空格。"""
    if not parts:
        return ""
    result = parts[0]
    for part in parts[1:]:
        if not part:
            continue
        if not result:
            result = part
            continue
        left, right = result[-1], part[0]
        need_space = (
            left.isascii()
            and right.isascii()
            and (left.isalnum() or left in "-'")
            and (right.isalnum() or right in "-'")
        )
        result += (" " if need_space else "") + part
    return result


def merge_soft_wraps(text: str) -> str:
    """将段落内的版心换行合并为连续文本；空行仍作段分隔。"""
    text = normalize_text(text)
    paragraphs: List[str] = []
    buf: List[str] = []

    def flush() -> None:
        nonlocal buf
        if buf:
            paragraphs.append(_join_soft_wrapped_lines(buf))
            buf = []

    for line in text.split("\n"):
        stripped = line.strip()
        if not stripped:
            flush()
            if paragraphs and paragraphs[-1] != "":
                paragraphs.append("")
            continue
        buf.append(stripped)
    flush()

    while paragraphs and paragraphs[-1] == "":
        paragraphs.pop()
    return "\n".join(paragraphs)


def page_text_for_diff(text: str, *, merge_lines: bool = True) -> str:
    """版面模式把整页收成连续文本。文本流模式保留换行。"""
    if not merge_lines:
        return normalize_text(text)
    merged = merge_soft_wraps(text)
    parts = [p.strip() for p in merged.split("\n") if p.strip()]
    return _join_soft_wrapped_lines(parts)


def prepare_diff_lines(text: str) -> List[str]:
    """整页作为唯一一行。摘要与旧测试仍用它；左右对照改走 text_for_viewer。"""
    page = page_text_for_diff(text)
    return [page] if page else [""]


def _split_cjk_sentences(paragraph: str) -> List[str]:
    """在。！？以及英文 ! ? 处断句，并带上紧随的闭引号、括号。不断开小数点。"""
    parts: List[str] = []
    start = 0
    index = 0
    length = len(paragraph)
    while index < length:
        if paragraph[index] in _SENTENCE_ENDERS:
            end = index + 1
            while end < length and paragraph[end] in _SENTENCE_ENDERS:
                end += 1
            while end < length and paragraph[end] in _SENTENCE_CLOSERS:
                end += 1
            sentence = paragraph[start:end].strip()
            if sentence:
                parts.append(sentence)
            start = end
            index = end
            continue
        index += 1
    tail = paragraph[start:].strip()
    if tail:
        parts.append(tail)
    return parts


def text_for_viewer(text: str, *, merge_lines: bool = True) -> str:
    """左右对照用的正文。版面模式合并软换行；文本流模式保留换行。"""
    merged = merge_soft_wraps(text) if merge_lines else normalize_text(text)
    lines: List[str] = []
    for paragraph in merged.split("\n"):
        if not paragraph.strip():
            if lines and lines[-1] != "":
                lines.append("")
            continue
        lines.extend(_split_cjk_sentences(paragraph.strip()))
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def build_unified_summary(
    left_text: str,
    right_text: str,
    left_desc: str,
    right_desc: str,
    *,
    merge_lines: bool = True,
) -> str:
    """基于字符级 opcode 生成可读摘要（非整行删增）。"""
    left = page_text_for_diff(left_text, merge_lines=merge_lines)
    right = page_text_for_diff(right_text, merge_lines=merge_lines)
    if left == right:
        return ""

    lines = [f"--- {left_desc}", f"+++ {right_desc}"]
    matcher = difflib.SequenceMatcher(None, left, right, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        if tag in ("delete", "replace") and i1 != i2:
            chunk = left[i1:i2]
            if len(chunk) > 80:
                chunk = chunk[:80] + "…"
            lines.append(f"- {chunk}")
        if tag in ("insert", "replace") and j1 != j2:
            chunk = right[j1:j2]
            if len(chunk) > 80:
                chunk = chunk[:80] + "…"
            lines.append(f"+ {chunk}")
    return "\n".join(lines)


class TextDiffResult(NamedTuple):
    """一次文本比较的结果。method 为 "vscode" 或 "html"。"""

    path: str
    summary: str
    has_diff: bool
    method: str
    note: str = ""


def compare_page_text(
    left_text: str,
    right_text: str,
    left_desc: str = "Left",
    right_desc: str = "Right",
    output_path: str = DEFAULT_OUTPUT,
    open_browser: bool = True,
    prefer_vscode: bool = False,
    merge_lines: bool = True,
) -> TextDiffResult:
    """比较两页文本并打开左右对照。

    prefer_vscode 为真时先尝试 VS Code；找不到或启动失败则写 HTML。
    open_browser 为假时只写文件，不打开查看器（供测试）。
    merge_lines 为假时保留文本流里的换行，不再把版心折行接回去。
    """
    left_view = text_for_viewer(left_text, merge_lines=merge_lines)
    right_view = text_for_viewer(right_text, merge_lines=merge_lines)
    has_diff = left_view != right_view
    summary = build_unified_summary(
        left_text, right_text, left_desc, right_desc, merge_lines=merge_lines
    )

    note = ""
    if prefer_vscode:
        launch = find_vscode_launch()
        if launch is None:
            note = "未检测到 VS Code，已改用浏览器左右对照"
        else:
            try:
                left_path, right_path = write_diff_files(
                    left_view, right_view, left_desc, right_desc
                )
                if open_browser:
                    launch_vscode_diff(launch[0], launch[1], left_path, right_path)
                return TextDiffResult(str(left_path), summary, has_diff, "vscode", "")
            except OSError as exc:
                note = f"无法启动 VS Code（{exc}），已改用浏览器左右对照"

    html_path = write_side_by_side_html(
        left_view, right_view, left_desc, right_desc, output_path
    )
    if open_browser:
        webbrowser.open(Path(html_path).as_uri())
    return TextDiffResult(html_path, summary, has_diff, "html", note)
