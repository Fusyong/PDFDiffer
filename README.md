# PDFDiffer

PDFDiffer用于比较两个 PDF 或两组页面图像的差异，支持叠置比较、像素比较和页面文字（要求文字可提取）比较。

目标使用场景是，图书编辑检查同一个排版文件生成的两个版本的PDF，是否发生了微量图文变动。（变动较大的文本、长篇文本，则建议用VSCode比较差异。）

可以打包为exe程序。

叠置比较时可以反复切换快捷键（Alt+Q），这样更容易看清变动位置。

项目地址如下：

https://github.com/Fusyong/PDFDiffer

如果你不会安装使用，可以把上面的地址告诉Workbuddy，让它帮你下载、安装，并打包为可直接运行的程序。

*本库在[compare-image](https://github.com/Fusyong/compare-image)的基础上改造而成。*

## 目录结构

```
PDFDiffer/
├── main.py                 # 启动入口
├── pdfdiffer/              # 应用包
│   ├── app.py              # Tk 界面
│   ├── sources.py          # 图组 / PDF 数据源
│   ├── image_processor.py  # 像素与叠置
│   ├── text_diff.py        # 文本 HTML diff
│   └── cv_utils.py
├── tests/                  # 测试夹具与单元测试
│   ├── fixtures/*.typ      # Typst 样张源文件
│   ├── generate_fixtures.ps1
│   └── output/             # 生成的 pdf/png（gitignore）
├── docs/
├── scripts/
│   └── build_exe.ps1       # PyInstaller 打包
├── PDFDiffer.spec          # 打包配置（onedir）
├── requirements.txt
└── README.md
```

## 安装

```bash
# 建议使用标准 CPython 3.10–3.12（勿用 free-threaded / 3.13t）
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## 运行

```bash
python main.py
# 或
python -m pdfdiffer
```

- **PDF**：加载左/右 PDF；按页渲染；可用像素 / 叠置 / 文本比较。  
- **图组**：加载左/右图组，或自动读取 `img/L`、`img/R`。  
- **文本模式**：两侧均为带活字 PDF 时可用；扫描件请用像素/叠置。顺序默认按 PDF 原始文本流（换行保留，字距写成空格），也可改为版面顺序。文本组里可取消「优先用 VS Code」：勾选时用 VS Code 打开左右对照，未安装则自动改用浏览器。

## 打包为 Windows exe

在已激活并装好依赖的 `.venv` 下执行：

```powershell
.\scripts\build_exe.ps1
# 清理后重打：  
.\scripts\build_exe.ps1 -Clean
# 单文件 exe：  
.\scripts\build_exe.ps1 -OneFile
```

默认生成 **目录版**（启动更快）：`dist\PDFDiffer\PDFDiffer.exe`，分发时请拷贝整个 `dist\PDFDiffer\` 文件夹。`-OneFile` 则生成单个 `dist\PDFDiffer.exe`（体积大、首次启动较慢）。

## 测试样张（Typst）

已安装 Typst 时，可生成对照用 PDF/PNG：

```powershell
cd tests
.\generate_fixtures.ps1
```

详见 [`tests/README.md`](tests/README.md)。样张刻意包含改字、增删句、数字/日期、标点与行距变化等常见校对场景。

```powershell
# 单元测试（PDF 相关用例需先生成夹具）
python -m unittest tests.test_fixtures -v
```

## 技术实现

- **PyMuPDF**：PDF 渲染与文本抽取  
- **OpenCV / NumPy / Pillow**：图像处理与显示  
- **VS Code `--diff`**：文本左右对照（可在界面关闭）  
- **jsdiff + diff2html**：未安装 VS Code 时的浏览器左右对照（`text_diff.html`，字符级高亮）  
- **difflib**：侧栏中的简短差异摘要  
- **Tkinter**：界面  

## 参考资料

- Beyond Compare、Adobe Acrobat Pro  
- [ImageMagick image diff](https://stackoverflow.com/questions/5132749/diff-an-image-using-imagemagick)
