"""PDFDiffer 入口：python main.py 或 python -m pdfdiffer"""

import os
import sys

# PyInstaller --windowed 时 stdout/stderr 可能为 None，避免第三方库 print 报错
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

from pdfdiffer.app import main

if __name__ == "__main__":
    main()
