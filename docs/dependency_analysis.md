# 依赖分析报告

## 代码中直接使用的包

1. **numpy** — 数值计算与数组
2. **opencv-python**（cv2）— 图像处理与对齐
3. **pillow**（PIL）— Tk 画布显示
4. **pymupdf**（`import pymupdf`）— PDF 渲染与嵌入文本抽取

标准库：`difflib`（侧栏差异摘要）、`tkinter`、`webbrowser` 等。文本左右对照不另装 Python 包：优先调用本机 VS Code；否则使用随包附带的 jsdiff 与 diff2html（见 `pdfdiffer/vendor/`）。

应用代码位于 `pdfdiffer/` 包内。

## requirements.txt

| 包 | 用途 |
|----|------|
| `numpy` | 直接依赖 |
| `opencv-python` | 直接依赖 |
| `pillow` | 直接依赖 |
| `pymupdf` | 直接依赖（AGPL；个人工具可用） |

已移除：`rapidocr-onnxruntime` 及 onnxruntime / shapely / pyclipper 等 OCR 连带依赖。

## 说明

- 文本比较依赖 PDF **嵌入文字**；纯扫描页无文本可抽，请改用像素/叠置。
- 建议使用 **CPython 3.10–3.12** 创建 `.venv`。free-threaded 构建（如 `python3.13t`）可能无法安装 PyMuPDF 预编译轮子。
- 测试夹具见 `tests/`（Typst 源文件 + `generate_fixtures.ps1`）。
