# -*- mode: python ; coding: utf-8 -*-
"""
isa-calculator.spec - Ricetta di build PyInstaller per macOS.

Questo file dice a PyInstaller COME costruire il bundle .app:
quali file includere, quale icona usare, come chiamare l'app, ecc.

Si lancia con:
    pyinstaller isa-calculator.spec

Va eseguito dalla cartella packaging/ del progetto, su macOS.
Produce:
    dist/ISA Calculator.app        <- il bundle pronto al doppio click
"""

import os

# Cartella radice del progetto (un livello sopra packaging/)
ROOT = os.path.abspath(os.path.join(os.getcwd(), ".."))
SRC = os.path.join(ROOT, "src")

block_cipher = None

a = Analysis(
    [os.path.join(SRC, "main.py")],
    pathex=[SRC],
    binaries=[],
    datas=[],
    # atmosphere.py viene raccolto automaticamente perche' importato da main.py,
    # ma lo dichiariamo esplicitamente in pathex per sicurezza.
    hiddenimports=[
        "matplotlib.backends.backend_qtagg",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    # Escludiamo moduli pesanti e inutili per ridurre la dimensione del bundle
    excludes=[
        "tkinter",
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineWidgets",
        "PySide6.QtMultimedia",
        "PySide6.Qt3DCore",
        "PySide6.QtQuick",
        "PySide6.QtQml",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ISA Calculator",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,          # False = app GUI, niente finestra terminale
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,       # None = architettura nativa (arm64 sul tuo M2)
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="ISA Calculator",
)

# Bundle .app vero e proprio (specifico macOS)
app = BUNDLE(
    coll,
    name="ISA Calculator.app",
    icon=os.path.join(os.getcwd(), "isa-calculator.icns"),
    bundle_identifier="io.github.braucci.IsaCalculator",
    version="1.0.0",
    info_plist={
        "CFBundleName": "ISA Calculator",
        "CFBundleDisplayName": "ISA Calculator",
        "CFBundleShortVersionString": "1.0.0",
        "CFBundleVersion": "1.0.0",
        "NSHumanReadableCopyright": "\u00a9 2026 Biagio Raucci - MIT License",
        "NSHighResolutionCapable": True,
        "LSMinimumSystemVersion": "11.0",
        # Categoria per Launchpad / App Store (Education)
        "LSApplicationCategoryType": "public.app-category.education",
    },
)
