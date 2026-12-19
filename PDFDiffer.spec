# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for PDFDiffer (Windows)
# Build:  .\scripts\build_exe.ps1

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ("pdfdiffer/vendor/diff.min.js", "pdfdiffer/vendor"),
        ("pdfdiffer/vendor/diff2html-ui-base.min.js", "pdfdiffer/vendor"),
        ("pdfdiffer/vendor/diff2html.min.css", "pdfdiffer/vendor"),
        ("pdfdiffer/vendor/diff.LICENSE", "pdfdiffer/vendor"),
        ("pdfdiffer/vendor/diff2html.LICENSE.md", "pdfdiffer/vendor"),
        ("pdfdiffer/vendor/VERSIONS.txt", "pdfdiffer/vendor"),
    ],
    hiddenimports=[
        'pymupdf',
        'fitz',
        'tkinter',
        'tkinter.ttk',
        'tkinter.filedialog',
        'PIL._tkinter_finder',
        'numpy',
        'cv2',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib',
        'scipy',
        'pandas',
        'pytest',
        'IPython',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# onedir: faster startup; distribute the whole dist/PDFDiffer/ folder
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='PDFDiffer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='PDFDiffer',
)
