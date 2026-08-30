// PDFDiffer 测试样例 · 修订稿（右 / revised）
// 相对 page_base.typ 的刻意差异（常用校对场景）：
//   1. 标题用字改动（校对样张 → 校对付型）
//   2. 字词替换（温柔 → 绵长）
//   3. 增句（风铃段后新增一句）
//   4. 删句（删除「责编提示…」整句）
//   5. 数字改动（128 → 132）
//   6. 日期改动（3月15日 → 3月20日）
//   7. 标点改动（「」→『』；句号微调）
//   8. 版式微调（段间距 leading 略增，便于像素/叠置看出位移）
// 生成：在 tests 目录运行 .\generate_fixtures.ps1

#set page(
  paper: "a5",
  margin: (x: 2cm, y: 2.2cm),
  numbering: "1",
)
#set text(
  font: ("Noto Serif CJK SC", "SimSun"),
  size: 11pt,
  lang: "zh",
  region: "CN",
)
// 版式微调：行距略增 → 叠置/像素模式可见整体位移
#set par(justify: true, leading: 0.95em, first-line-indent: 2em)
#set heading(numbering: "一、")

#align(center)[
  #text(size: 16pt, weight: "bold")[校对付型 · 修订页]
  #v(0.4em)
  #text(size: 9pt, fill: luma(80))[PDFDiffer 测试夹具 · page\_revised]
]

#v(0.8em)

= 引言

校对是图书出版中的关键环节。本文模拟一页书稿，用于验证『像素比较』『叠置比较』与『文本比较』三种模式。请对照基准稿（page\_base）观察差异。

= 正文示例

春天来了，江南的雨丝细密而绵长。老屋檐下挂着一串风铃，偶尔被风吹响，发出清脆的声音。远处传来卖花人的吆喝，巷子里多了几分热闹。孩子们在巷口追逐，笑声落在青石板上。

据出版社统计，本次付型稿共 #text(weight: "bold")[132] 页，计划于 #text(weight: "bold")[2026年3月20日] 付印。

另附一句英文摘录，便于检查西文间距：_The quick brown fox jumps over the lazy dog._

= 注意事项

+ 标点使用中文全角，如『』与《》。
+ 数字与日期以稿面为准，勿擅自改动。
+ 段首缩进两个汉字；段间不空行。

#v(1em)
#align(right)[
  #text(size: 9pt, fill: luma(100))[—— 修订稿完 ——]
]

#pagebreak()

= 正文示例

春天来了，江南的雨 丝细密 而绵长。老屋檐下挂着一串风铃，偶尔被风吹响，发出清脆的声音。远处传来卖花人的吆喝，巷子里多了几分热闹。孩子们在巷口追逐，笑声落在青石板上。
