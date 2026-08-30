"""页面数据源：图像文件夹与 PDF 文档。"""

from __future__ import annotations

import glob
import os
from abc import ABC, abstractmethod
from typing import List, Optional, Tuple, Union

import numpy as np
from numpy.typing import NDArray

from .cv_utils import ImageArray, cv_imread

CacheKey = Union[str, Tuple[str, int]]

# PDF 渲染默认 DPI（约 150）
DEFAULT_PDF_DPI = 150
_PDF_ZOOM = DEFAULT_PDF_DPI / 72.0


class PageSource(ABC):
    """左右两侧共用的页面数据源接口。"""

    @property
    @abstractmethod
    def page_count(self) -> int:
        """页数（图像张数或 PDF 页数）。"""

    @property
    @abstractmethod
    def label(self) -> str:
        """用于提示的简短描述。"""

    @property
    def supports_text(self) -> bool:
        """是否可提取嵌入文本（活字 PDF）。"""
        return False

    @abstractmethod
    def get_image(self, index: int) -> Optional[ImageArray]:
        """按 0-based 索引取页面图像（BGR）。"""

    def get_text(self, index: int) -> Optional[str]:
        """按页取文本；不支持时返回 None。"""
        return None

    @abstractmethod
    def cache_key(self, index: int) -> CacheKey:
        """比较结果缓存键。"""

    def close(self) -> None:
        """释放资源（默认无操作）。"""


class ImageFolderSource(PageSource):
    """目录中的 png/jpg/jpeg 图像序列。"""

    IMAGE_GLOBS = ("*.png", "*.jpg", "*.jpeg")

    def __init__(self, paths: List[str], label: Optional[str] = None) -> None:
        if not paths:
            raise ValueError("图像路径列表不能为空")
        self._paths = list(paths)
        self._label = label or os.path.basename(os.path.dirname(paths[0])) or "图像组"

    @classmethod
    def from_directory(cls, dir_path: str) -> Optional["ImageFolderSource"]:
        """扫描目录，无图像时返回 None。"""
        image_files: List[str] = []
        for pattern in cls.IMAGE_GLOBS:
            image_files.extend(sorted(glob.glob(os.path.join(dir_path, pattern))))
        if not image_files:
            return None
        return cls(image_files, label=os.path.basename(dir_path) or dir_path)

    @property
    def page_count(self) -> int:
        return len(self._paths)

    @property
    def label(self) -> str:
        return self._label

    def get_image(self, index: int) -> Optional[ImageArray]:
        if not 0 <= index < len(self._paths):
            return None
        return cv_imread(self._paths[index])

    def cache_key(self, index: int) -> CacheKey:
        return self._paths[index]


class PdfDocumentSource(PageSource):
    """PDF 文档：按页渲染预览图并抽取嵌入文本。"""

    def __init__(self, path: str, dpi: int = DEFAULT_PDF_DPI) -> None:
        import pymupdf as fitz

        self._path = os.path.abspath(path)
        self._doc = fitz.open(self._path)
        self._zoom = dpi / 72.0
        self._label = os.path.basename(self._path)

    @property
    def page_count(self) -> int:
        return self._doc.page_count

    @property
    def label(self) -> str:
        return self._label

    @property
    def supports_text(self) -> bool:
        return True

    def get_image(self, index: int) -> Optional[ImageArray]:
        import pymupdf as fitz

        if not 0 <= index < self._doc.page_count:
            return None
        page = self._doc.load_page(index)
        matrix = fitz.Matrix(self._zoom, self._zoom)
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        # Pixmap samples: RGB
        arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)
        # OpenCV 使用 BGR
        return arr[:, :, ::-1].copy()

    def get_text(self, index: int) -> Optional[str]:
        if not 0 <= index < self._doc.page_count:
            return None
        page = self._doc.load_page(index)
        return page.get_text("text") or ""

    def cache_key(self, index: int) -> CacheKey:
        return (self._path, index)

    def close(self) -> None:
        if self._doc is not None:
            self._doc.close()
            self._doc = None  # type: ignore[assignment]


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("用法: python sources.py <file.pdf|image_dir>")
        sys.exit(1)
    target = sys.argv[1]
    if os.path.isdir(target):
        src: Optional[PageSource] = ImageFolderSource.from_directory(target)
        if src is None:
            print("目录中无图像")
            sys.exit(1)
    else:
        src = PdfDocumentSource(target)
    print(f"label={src.label} pages={src.page_count} supports_text={src.supports_text}")
    img = src.get_image(0)
    print(f"page0 image: {None if img is None else img.shape}")
    if src.supports_text:
        text = src.get_text(0) or ""
        preview = text[:200].replace("\n", "\\n")
        print(f"page0 text ({len(text)} chars): {preview}")
    src.close()
