"""PDFDiffer 的少量用户偏好。

记住文本比较是否优先调用 VS Code，以及按原始文本流还是按版面提取。
文件放在 %APPDATA%\\PDFDiffer\\settings.json。测试可设环境变量
PDFDIFFER_SETTINGS 指向临时文件。
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict

_PREFER_VSCODE = "prefer_vscode_diff"
_TEXT_EXTRACT_MODE = "text_extract_mode"
TEXT_EXTRACT_RAW = "raw"
TEXT_EXTRACT_LAYOUT = "layout"


def settings_path() -> Path:
    override = os.environ.get("PDFDIFFER_SETTINGS")
    if override:
        return Path(override)
    appdata = os.environ.get("APPDATA")
    base = Path(appdata) if appdata else Path.home()
    return base / "PDFDiffer" / "settings.json"


def load_settings() -> Dict[str, Any]:
    path = settings_path()
    if not path.is_file():
        return {_PREFER_VSCODE: True}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {_PREFER_VSCODE: True}
    if not isinstance(data, dict):
        return {_PREFER_VSCODE: True}
    return data


def prefer_vscode_diff() -> bool:
    """文本比较是否优先打开 VS Code。缺省为开启。"""
    return bool(load_settings().get(_PREFER_VSCODE, True))


def set_prefer_vscode_diff(enabled: bool) -> None:
    data = load_settings()
    data[_PREFER_VSCODE] = bool(enabled)
    _write_settings(data)


def text_extract_mode() -> str:
    """文本提取方式。缺省为原始文本流 raw，版面为 layout。"""
    mode = load_settings().get(_TEXT_EXTRACT_MODE, TEXT_EXTRACT_RAW)
    if mode not in (TEXT_EXTRACT_RAW, TEXT_EXTRACT_LAYOUT):
        return TEXT_EXTRACT_RAW
    return str(mode)


def set_text_extract_mode(mode: str) -> None:
    if mode not in (TEXT_EXTRACT_RAW, TEXT_EXTRACT_LAYOUT):
        raise ValueError(f"未知文本提取方式: {mode}")
    data = load_settings()
    data[_TEXT_EXTRACT_MODE] = mode
    _write_settings(data)


def _write_settings(data: Dict[str, Any]) -> None:
    path = settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
