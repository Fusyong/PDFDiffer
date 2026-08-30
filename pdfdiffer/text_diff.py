"""按页文本差异：面向中文校对优化的 HTML 报告。

PDF 抽出的正文常在句中硬换行。处理方式：合并整页软换行后，将整页
作为单一文本单元做字符级比较（HtmlDiff 句内高亮），避免按行/按句
切开导致中英文误断。
"""

from __future__ import annotations

import difflib
import os
import webbrowser
from typing import List, Tuple

DEFAULT_OUTPUT = "text_diff.html"


def normalize_text(text: str) -> str:
    """规范化换行与行尾空白。"""
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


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


def page_text_for_diff(text: str) -> str:
    """整页合并为一段连续文本（不分句、不按版心行切开）。"""
    merged = merge_soft_wraps(text)
    parts = [p.strip() for p in merged.split("\n") if p.strip()]
    return _join_soft_wrapped_lines(parts)


def prepare_diff_lines(text: str) -> List[str]:
    """供 HtmlDiff 使用：整页作为唯一一行，以便做全文字符级对比。"""
    page = page_text_for_diff(text)
    return [page] if page else [""]


def build_unified_summary(left_text: str, right_text: str, left_desc: str, right_desc: str) -> str:
    """基于字符级 opcode 生成可读摘要（非整行删增）。"""
    left = page_text_for_diff(left_text)
    right = page_text_for_diff(right_text)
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


def compare_page_text(
    left_text: str,
    right_text: str,
    left_desc: str = "Left",
    right_desc: str = "Right",
    output_path: str = DEFAULT_OUTPUT,
    open_browser: bool = True,
) -> Tuple[str, str, bool]:
    """比较两页文本，写入 HTML 并可选打开浏览器。

    Returns:
        (html_path, unified_summary, has_diff)
    """
    left_lines = prepare_diff_lines(left_text)
    right_lines = prepare_diff_lines(right_text)

    has_diff = left_lines != right_lines
    summary = build_unified_summary(left_text, right_text, left_desc, right_desc)

    # 整页一行时靠 wrapcolumn 折行显示；字符级高亮由 HtmlDiff 完成
    html = difflib.HtmlDiff(wrapcolumn=40).make_file(
        left_lines,
        right_lines,
        fromdesc=left_desc,
        todesc=right_desc,
    )
    html = html.replace(
        "table.diff {font-family:Courier; border:medium;}",
        "table.diff {font-family:'Noto Serif CJK SC','SimSun',Consolas,monospace; "
        "border:medium; font-size:14px; line-height:1.5;}",
    )

    abs_path = os.path.abspath(output_path)
    with open(abs_path, "w", encoding="utf-8") as f:
        f.write(html)

    if open_browser:
        webbrowser.open(abs_path)

    return abs_path, summary, has_diff
