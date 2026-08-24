# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import copy_metadata, collect_submodules

# docling.models.plugins.defaults is loaded ONLY via pluggy's dynamic
# entry_points-driven import (a string in dist-info, never a real `import`
# statement anywhere in the codebase) -- PyInstaller's static analyzer walks
# actual import statements reachable from main.py, so it can never discover
# this module on its own, no matter what package metadata is bundled. That's
# the actual cause of "No module named 'docling.models.plugins'" at runtime:
# the entry point now resolves (metadata is bundled), but the module it
# points at was never compiled into the app because nothing statically
# imports it. collect_submodules forces the whole plugins subpackage in.
docling_plugin_modules = collect_submodules('docling.models.plugins')

# docling registers its own built-in OCR/picture-description/etc. model classes
# through a setuptools entry point (importlib.metadata), not a plain import --
# without the package's dist-info bundled, that lookup silently returns zero
# classes when frozen and every factory.create_instance() call fails with
# "No class found ... known classes are:" (empty). The actual [docling] entry
# point group lives in docling_slim's dist-info, NOT docling's own -- docling's
# entry_points.txt only has its CLI console_scripts. copy_metadata bundles the
# dist-info so entry_points() can actually find it at runtime.
docling_metadata = copy_metadata('docling') + copy_metadata('docling_slim')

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
    ] + docling_metadata,
    hiddenimports=docling_plugin_modules,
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
