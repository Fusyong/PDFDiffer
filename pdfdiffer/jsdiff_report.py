"""用 jsdiff 计算差异，并用 diff2html 画成左右对照页面。

jsdiff 自己的 `convertChangesToXML` 是行内审阅（接近 Word），没有双栏。
diff2html 接收 jsdiff 的 unified patch，`outputFormat: "side-by-side"`
配合 `diffStyle: "char"`，得到左右两栏、栏内按字符高亮的界面。
脚本与样式随页面内嵌，打开时不需要网络。
"""

from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict

def vendor_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS")) / "pdfdiffer" / "vendor"
    return Path(__file__).resolve().parent / "vendor"


def write_side_by_side_html(
    left_text: str,
    right_text: str,
    left_desc: str,
    right_desc: str,
    output_path: str,
) -> str:
    """写入自包含 HTML，返回绝对路径。"""
    html = build_side_by_side_html(left_text, right_text, left_desc, right_desc)
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8", newline="\n")
    return str(path.resolve())


def build_side_by_side_html(
    left_text: str,
    right_text: str,
    left_desc: str,
    right_desc: str,
) -> str:
    css, jsdiff, diff2html = _bundled_assets()
    payload = _json_for_script(
        {
            "left": left_text,
            "right": right_text,
            "leftLabel": left_desc,
            "rightLabel": right_desc,
        }
    )
    return (
        """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>文本差异</title>
<style>
"""
        + css
        + """
body {
  margin: 0;
  background: #f6f8fa;
  color: #1f2328;
  font-family: "Segoe UI", "Microsoft YaHei", sans-serif;
}
.page-head {
  padding: 12px 16px 10px;
  background: #fff;
  border-bottom: 1px solid #d0d7de;
}
.page-head h1 {
  margin: 0 0 6px;
  font-size: 16px;
  font-weight: 600;
}
.labels { margin: 0; font-size: 13px; line-height: 1.6; }
.tag-left, .tag-right {
  display: inline-block;
  margin-right: 4px;
  padding: 0 6px;
  border-radius: 4px;
  font-size: 12px;
}
.tag-left { background: #ffebe9; color: #82071e; }
.tag-right { background: #dafbe1; color: #116329; }
.d2h-file-header,
tr:has(> .d2h-info) { display: none; }
.d2h-code-line-prefix { display: none !important; }
.d2h-wrapper, .d2h-code-line, .d2h-code-side-line, .d2h-code-line-ctn {
  font-family: "Noto Serif CJK SC", "Source Han Serif SC", SimSun, "Songti SC", PMingLiU, serif;
}
.d2h-code-line-ctn {
  font-size: 16px !important;
  line-height: 1.75 !important;
}
.banner { margin: 16px 16px 0; }
.same-text {
  margin: 16px;
  padding: 16px;
  white-space: pre-wrap;
  word-break: break-word;
  font-family: "Noto Serif CJK SC", "Source Han Serif SC", SimSun, "Songti SC", serif;
  font-size: 16px;
  line-height: 1.75;
  background: #fff;
  border: 1px solid #d0d7de;
  border-radius: 6px;
}
</style>
</head>
<body>
<header class="page-head">
  <h1>文本差异 · 左右对照</h1>
  <p class="labels" id="labels"></p>
</header>
<div id="diff"></div>
<script>
"""
        + jsdiff
        + """
</script>
<script>
window.pdfdifferJsDiff = window.Diff;
</script>
<script>
"""
        + diff2html
        + """
</script>
<script type="application/json" id="diff-payload">"""
        + payload
        + """</script>
<script>
(function () {
  const Diff = window.pdfdifferJsDiff;
  const input = JSON.parse(document.getElementById("diff-payload").textContent);
  document.title = input.leftLabel + " \u2194 " + input.rightLabel;

  const labels = document.getElementById("labels");
  function addTag(className, title, desc) {
    const tag = document.createElement("span");
    tag.className = className;
    tag.textContent = title;
    labels.appendChild(tag);
    labels.appendChild(document.createTextNode(" " + desc));
  }
  addTag("tag-left", "左", input.leftLabel);
  labels.appendChild(document.createTextNode("　"));
  addTag("tag-right", "右", input.rightLabel);

  const root = document.getElementById("diff");
  if (input.left === input.right) {
    const banner = document.createElement("p");
    banner.className = "banner";
    banner.textContent = "两页文本相同。";
    const pre = document.createElement("pre");
    pre.className = "same-text";
    pre.textContent = input.left;
    root.appendChild(banner);
    root.appendChild(pre);
    return;
  }

  const left = input.left.endsWith("\\n") || input.left === "" ? input.left : input.left + "\\n";
  const right = input.right.endsWith("\\n") || input.right === "" ? input.right : input.right + "\\n";
  try {
    const patch = Diff.createTwoFilesPatch(
      "left.txt",
      "right.txt",
      left,
      right,
      "",
      "",
      { context: Number.MAX_SAFE_INTEGER }
    );
    const ui = new Diff2HtmlUI(root, patch, {
      drawFileList: false,
      fileContentToggle: false,
      matching: "lines",
      outputFormat: "side-by-side",
      diffStyle: "char",
      synchronisedScroll: true,
      highlight: false,
      wrapLines: true,
      colorScheme: "light",
      maxLineLengthHighlight: 200000,
      maxEditLengthHighlight: 200000,
      highlightBudget: Infinity,
      maxLineSizeInBlockForComparison: 200000,
      renderNothingWhenEmpty: false
    });
    ui.draw();
    // 整行插入、整行删除没有包在 ins/del 里，只有淡色行底、黑字。
    // 局部修改的增删字用更深的绿或红，整行与之对齐。
    function markWholeLines(selector, tag) {
      root.querySelectorAll(selector).forEach(function (node) {
        if (node.querySelector(tag)) return;
        const mark = document.createElement(tag);
        while (node.firstChild) mark.appendChild(node.firstChild);
        node.appendChild(mark);
      });
    }
    markWholeLines("td.d2h-ins:not(.d2h-change) .d2h-code-line-ctn", "ins");
    markWholeLines("td.d2h-del:not(.d2h-change) .d2h-code-line-ctn", "del");
  } catch (err) {
    const banner = document.createElement("p");
    banner.className = "banner";
    banner.textContent = "无法生成差异：" + err;
    root.appendChild(banner);
  }
})();
</script>
</body>
</html>
"""
    )


def _json_for_script(data: Dict[str, Any]) -> str:
    """JSON 放进 script 时要避开 `</` 与行分隔符。"""
    text = json.dumps(data, ensure_ascii=False)
    return (
        text.replace("<", "\\u003c")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


@lru_cache(maxsize=1)
def _bundled_assets() -> tuple:
    return (
        _read_asset("diff2html.min.css"),
        _read_asset("diff.min.js"),
        _read_asset("diff2html-ui-base.min.js"),
    )


def _read_asset(name: str) -> str:
    path = vendor_dir() / name
    if not path.is_file():
        raise FileNotFoundError(f"缺少差异界面资源：{path}")
    return path.read_text(encoding="utf-8")
