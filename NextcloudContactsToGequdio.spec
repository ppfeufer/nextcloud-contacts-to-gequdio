# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['nextcloud_contacts_to_gequdio/desktop_app/desktop.py'],
    pathex=[],
    binaries=[],
    datas=[('nextcloud_contacts_to_gequdio/desktop_app/resources/appicon.png', 'nextcloud_contacts_to_gequdio/desktop_app/resources')],
    hiddenimports=['PySide6.QtCore', 'PySide6.QtGui', 'PySide6.QtWidgets'],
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
    a.binaries,
    a.datas,
    [],
    name='NextcloudContactsToGequdio',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['nextcloud_contacts_to_gequdio/desktop_app/resources/appicon.ico'],
)
