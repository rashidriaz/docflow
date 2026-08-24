# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('vendor/tesseract', 'tesseract'),
        ('resources', 'resources'),
        (r'C:\Users\rashid.riaz\AppData\Local\Programs\Python\Python312\Lib\site-packages\magika\models', 'magika/models'),
        (r'C:\Users\rashid.riaz\AppData\Local\Programs\Python\Python312\Lib\site-packages\magika\config', 'magika/config'),
        (r'C:\Users\rashid.riaz\AppData\Local\Programs\Python\Python312\Lib\site-packages\docling_parse\pdf_resources', 'docling_parse/pdf_resources'),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='DocFlow',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='resources/icon.ico',
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='DocFlow',
)
