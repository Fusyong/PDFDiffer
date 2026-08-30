"""PDFDiffer：比较两个 PDF 或两组页面图像。"""

__version__ = "0.2.0"

from .app import ImageComparisonApp, main

__all__ = ["ImageComparisonApp", "main", "__version__"]
