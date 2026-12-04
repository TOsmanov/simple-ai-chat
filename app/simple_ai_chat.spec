# PyInstaller spec for building Simple AI Chat into a single executable.
# Build from the repository root:
#   pyinstaller app/simple_ai_chat.spec --distpath dist --workpath build --noconfirm
# or simply run build.bat (Windows).

import os

from PyInstaller.utils.hooks import collect_all

# OpenVINO packages ship native DLLs and data files that PyInstaller
# cannot discover by import analysis alone — collect them wholesale.
datas, binaries, hiddenimports = [], [], []
for pkg in ('openvino', 'openvino_genai', 'openvino_tokenizers'):
    pkg_datas, pkg_binaries, pkg_hiddenimports = collect_all(pkg)
    datas += pkg_datas
    binaries += pkg_binaries
    hiddenimports += pkg_hiddenimports

a = Analysis(
    [os.path.join(SPECPATH, 'main.py')],
    pathex=[SPECPATH],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[
        # Heavy packages that must never leak into the bundle
        'torch', 'tensorflow', 'jax', 'matplotlib', 'tkinter',
        'PyQt5', 'PyQt6', 'PySide2', 'PySide6',
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='simple_ai_chat',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
)
