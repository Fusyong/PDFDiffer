"""用 VS Code 命令行打开左右对照。

Windows 上的 `code` 不是直接把参数交给 Code.exe，而是：

    set ELECTRON_RUN_AS_NODE=1
    Code.exe <install>\\<hash>\\resources\\app\\out\\cli.js %*

因此这里定位 Code.exe 与 cli.js，再执行 `cli.js --diff <左> <右>`。
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

_INVALID_FILENAME = set('<>:"/\\|?*')


def find_vscode_launch() -> Optional[Tuple[str, str]]:
    """返回 (Code.exe, cli.js)。找不到则返回 None。"""
    seen = set()
    for install in _install_dirs():
        try:
            resolved = install.resolve()
        except OSError:
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        exe = resolved / "Code.exe"
        cli = _find_cli_js(resolved)
        if exe.is_file() and cli is not None:
            return str(exe), str(cli)
    return None


def write_diff_files(
    left_text: str,
    right_text: str,
    left_desc: str,
    right_desc: str,
) -> Tuple[Path, Path]:
    """把两页文本写到临时目录，供 VS Code 打开。文件名用作对照标题。"""
    directory = Path(tempfile.gettempdir()) / "PDFDiffer"
    directory.mkdir(parents=True, exist_ok=True)

    left_name = _safe_filename(left_desc, "left")
    right_name = _safe_filename(right_desc, "right")
    if left_name.lower() == right_name.lower():
        left_name = "L_" + left_name
        right_name = "R_" + right_name

    left_path = directory / left_name
    right_path = directory / right_name
    _write_text(left_path, _as_file_text(left_text))
    _write_text(right_path, _as_file_text(right_text))
    return left_path, right_path


def launch_vscode_diff(exe: str, cli: str, left: Path, right: Path) -> None:
    """启动 VS Code 差异编辑器。不等待窗口关闭。"""
    env = os.environ.copy()
    env["ELECTRON_RUN_AS_NODE"] = "1"
    env.pop("VSCODE_DEV", None)

    kwargs = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "env": env,
    }
    if os.name == "nt":
        kwargs["creationflags"] = (
            subprocess.DETACHED_PROCESS
            | subprocess.CREATE_NEW_PROCESS_GROUP
            | subprocess.CREATE_NO_WINDOW
        )
    subprocess.Popen(
        [exe, cli, "--diff", str(left), str(right)],
        **kwargs,
    )


def _install_dirs() -> Iterable[Path]:
    which = shutil.which("code")
    if which:
        cli_path = Path(which)
        if cli_path.parent.name.lower() == "bin":
            yield cli_path.parent.parent
        else:
            yield cli_path.parent

    local = os.environ.get("LOCALAPPDATA")
    if local:
        yield Path(local) / "Programs" / "Microsoft VS Code"
    for key in ("ProgramFiles", "ProgramFiles(x86)"):
        root = os.environ.get(key)
        if root:
            yield Path(root) / "Microsoft VS Code"


def _find_cli_js(install: Path) -> Optional[Path]:
    direct = install / "resources" / "app" / "out" / "cli.js"
    if direct.is_file():
        return direct
    try:
        children = list(install.iterdir())
    except OSError:
        return None
    for child in children:
        candidate = child / "resources" / "app" / "out" / "cli.js"
        if candidate.is_file():
            return candidate
    return None


def _safe_filename(desc: str, fallback: str) -> str:
    chars: List[str] = []
    for char in desc.strip():
        if char in _INVALID_FILENAME or ord(char) < 32:
            chars.append("_")
        else:
            chars.append(char)
    name = "".join(chars).strip(" .") or fallback
    if len(name) > 80:
        name = name[:80].rstrip(" .")
    return (name or fallback) + ".txt"


def _as_file_text(text: str) -> str:
    if not text or text.endswith("\n"):
        return text
    return text + "\n"


def _write_text(path: Path, text: str) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(text, encoding="utf-8", newline="\n")
    temporary.replace(path)
