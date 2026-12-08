"""Standalone STDIO MCP process (Windows & macOS); no Qt or embedded language model."""
from pathlib import Path
import sys
from PyInstaller.utils.hooks import collect_data_files

root = Path(SPECPATH).parent
sys.path.insert(0, str(root / 'xmu-rollcall-cli'))
from xmu_rollcall.mcp_bridge import __version__ as _mcp_version

_hidden = ['pypdf']
if sys.platform == 'win32':
    _hidden.insert(0, 'win32crypt')

a = Analysis(
    [str(root / 'scripts/xmu_mcp_launcher.py')],
    pathex=[str(root / 'xmu-rollcall-cli')],
    datas=collect_data_files('mcp'),
    hiddenimports=_hidden,
    excludes=['PySide6', 'PyQt6', 'PyQt5', 'tkinter', 'pytest', 'unittest', 'xmulogin', 'numpy', 'pandas', 'matplotlib'],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name=f'xmu-study-mcp-{_mcp_version}',
    debug=False,
    strip=False,
    upx=False,
    console=True,
    icon=str(root / 'assets/xmu-assistant.ico') if sys.platform == 'win32' else None,
)
