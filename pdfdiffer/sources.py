"""页面数据源：图像文件夹与 PDF 文档。"""

from __future__ import annotations

import glob
import os
from abc import ABC, abstractmethod
from typing import List, NamedTuple, Optional, Sequence, Tuple, Union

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

    def get_text(self, index: int, mode: str = "raw") -> Optional[str]:
        """按页取文本；不支持时返回 None。

        mode 为 raw（内容流顺序）或 layout（版面重排）。图像源忽略 mode。
        """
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

    def get_text(self, index: int, mode: str = "raw") -> Optional[str]:
        """raw：内容流顺序，换行不拼接，字距写成空格。layout：按版面重排成行。"""
        if not 0 <= index < self._doc.page_count:
            return None
        page = self._doc.load_page(index)
        if mode == "layout":
            return page.get_text("text") or ""
        if mode == "raw":
            return _text_from_content_stream(page)
        raise ValueError(f"未知文本提取方式: {mode}")

    def cache_key(self, index: int) -> CacheKey:
        return (self._path, index)

    def close(self) -> None:
        if self._doc is not None:
            self._doc.close()
            self._doc = None  # type: ignore[assignment]


class StreamGlyph(NamedTuple):
    """内容流中的一个字符及其位置。x0/x1 为字形左右缘，y 为基线。"""

    text: str
    x0: float
    x1: float
    y: float
    size: float
    space_width: float
    ltr: bool


def render_text_stream(glyphs: Sequence[StreamGlyph]) -> str:
    """按内容流顺序写出文本。

    版心换行和同一行上的盒子边界都不把两侧文字接成一段：
    换行保留为换行；同一行上的空隙按字距写成空格。
    """
    parts: List[str] = []
    previous: Optional[StreamGlyph] = None
    for glyph in glyphs:
        if not glyph.text:
            continue
        if previous is not None:
            if _is_line_break(previous, glyph):
                parts.append("\n")
            else:
                spaces = _spaces_for_gap(previous, glyph)
                if spaces:
                    parts.append(" " * spaces)
        parts.append(glyph.text)
        previous = glyph
    return "".join(parts)


def _text_from_content_stream(page) -> str:
    """按 PDF 内容流中的文字顺序提取，不按版面重排。"""
    glyphs: List[StreamGlyph] = []
    for span in page.get_texttrace():
        direction = span.get("dir") or (1.0, 0.0)
        ltr = abs(direction[0]) >= abs(direction[1]) and direction[0] >= 0
        size = float(span.get("size") or 0.0)
        space_width = _usable_space_width(size, float(span.get("spacewidth") or 0.0))
        for item in span.get("chars") or ():
            text = _glyph_text(item[0])
            if not text:
                continue
            origin = item[2]
            bbox = item[3]
            glyphs.append(
                StreamGlyph(
                    text=text,
                    x0=float(bbox[0]),
                    x1=float(bbox[2]),
                    y=float(origin[1]),
                    size=size,
                    space_width=space_width,
                    ltr=ltr,
                )
            )
    return render_text_stream(glyphs)


def _glyph_text(ucs) -> str:
    if isinstance(ucs, str):
        return ucs if ucs != "\x00" else ""
    if not ucs:
        return ""
    try:
        return chr(ucs)
    except ValueError:
        return ""


def _usable_space_width(size: float, spacewidth: float) -> float:
    """全角空格宽度等于字号时，改用约四分之一字号，才能反映拉丁字距。"""
    if size > 0 and 0 < spacewidth < size * 0.85:
        return spacewidth
    if size > 0:
        return size * 0.25
    return spacewidth or 1.0


def _is_line_break(previous: StreamGlyph, current: StreamGlyph) -> bool:
    """基线明显下移（或书写方向改变）视为换行，包括版心折行。"""
    if previous.ltr != current.ltr:
        return True
    size = max(previous.size, current.size, 1.0)
    return abs(current.y - previous.y) > max(1.5, 0.45 * size)


def _spaces_for_gap(previous: StreamGlyph, current: StreamGlyph) -> int:
    """同一行上，按两字之间的空隙决定插入几个空格。"""
    if previous.ltr:
        gap = current.x0 - previous.x1
    else:
        gap = previous.x0 - current.x1
    if gap <= 0.2:
        return 0
    width = previous.space_width or current.space_width or 1.0
    return max(0, int(round(gap / width)))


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
