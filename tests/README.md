# 测试夹具说明

本目录提供两份 Typst 样张，用于手工验证 PDFDiffer 的常见比较场景。

| 文件 | 角色 |
|------|------|
| [`fixtures/page_base.typ`](fixtures/page_base.typ) | 基准稿（左） |
| [`fixtures/page_revised.typ`](fixtures/page_revised.typ) | 修订稿（右） |

## 刻意差异（page_revised 相对 page_base）

1. 标题用字改动  
2. 字词替换（如「温柔」→「绵长」）  
3. 增句  
4. 删句  
5. 数字改动（页数）  
6. 日期改动  
7. 引号等标点改动  
8. 行距略增（叠置/像素可见位移）

## 生成 PDF / PNG

需已安装 [Typst](https://typst.app/)，且 `typst` 在 PATH 中。

```powershell
cd tests
.\generate_fixtures.ps1
```

产物写入 `tests/output/`（已 gitignore）：

- `page_base.pdf` / `page_revised.pdf` — 加载左/右 PDF  
- `L/{0p}.png` / `R/{0p}.png`（如 `1.png`、`2.png`）— 加载左/右图组  
- `page_base-{0p}.png` 等便于单独预览  

> Typst 导出 PNG 时路径必须含页码模板 `{p}` 或 `{0p}`；脚本里用单引号避免 PowerShell 改写花括号。

## 在应用中验证

```powershell
# 项目根目录
.venv\Scripts\activate
python main.py
```

然后分别用 PDF 对与图组对试「文本 / 像素 / 叠置」。
