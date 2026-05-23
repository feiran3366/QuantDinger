# -*- mode: python ; coding: utf-8 -*-
import os

backend_dir = os.path.dirname(os.path.abspath(SPEC))

a = Analysis(
    ['run.py'],
    pathex=[backend_dir],
    binaries=[],
    datas=[
        ('app/services/agent/skills', 'app/services/agent/skills'),
    ],
    hiddenimports=[
        'duckdb', 'httpx', 'akshare', 'yfinance', 'mootdx',
        'flask', 'gunicorn',
        'app', 'app.routes', 'app.services', 'app.utils',
        'app.services.agent', 'app.services.agent.tools',
        'app.services.agent.llm', 'app.services.agent.skills',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['matplotlib', 'tkinter', 'PyQt5', 'scipy'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='axiquant-server',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)