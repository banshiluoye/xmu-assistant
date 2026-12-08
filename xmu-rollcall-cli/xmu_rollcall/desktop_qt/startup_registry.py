"""开机自启逻辑：Windows 注册表与 macOS LaunchAgent。

Windows 沿用 HKCU Run 注册表项与旧 Startup 快捷方式清理；
macOS 写入用户级 ~/Library/LaunchAgents/com.xmu.assistant.plist；
其余非支持平台静默降级为无操作。
"""

from __future__ import annotations

import os
import plistlib
import sys
from pathlib import Path

STARTUP_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
STARTUP_VALUE_NAME = "xmu助手"
MACOS_LAUNCH_AGENT_LABEL = "com.xmu.assistant"


class StartupRegistryMixin:
    REQUIRED_HOST_ATTRS: tuple[str, ...] = ()

    def _startup_legacy_paths(self) -> tuple[Path, ...]:
        startup_dir = (
            Path(os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming")))
            / "Microsoft"
            / "Windows"
            / "Start Menu"
            / "Programs"
            / "Startup"
        )
        return (startup_dir / "xmu助手.vbs", startup_dir / "xmu助手.lnk")

    def _macos_launch_agent_path(self) -> Path:
        return Path.home() / "Library" / "LaunchAgents" / f"{MACOS_LAUNCH_AGENT_LABEL}.plist"

    def _startup_target_path(self) -> Path:
        if getattr(sys, "frozen", False):
            return Path(sys.executable)
        desktop_exe = Path.home() / "Desktop" / "xmu助手.exe"
        if desktop_exe.exists():
            return desktop_exe
        return Path(sys.executable)

    def _startup_command(self) -> str:
        return f'"{self._startup_target_path()}" --startup'

    def _startup_program_arguments(self) -> list[str]:
        return [str(self._startup_target_path()), "--startup"]

    def _cleanup_legacy_startup_entries(self):
        for path in self._startup_legacy_paths():
            if path.exists():
                path.unlink()

    def _startup_registered_command(self) -> str | None:
        if os.name == "nt":
            # winreg 仅 Windows 可用：延迟导入，避免非 Windows 平台 import 本模块即崩溃
            import winreg
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP_RUN_KEY, 0, winreg.KEY_READ) as key:
                    command, _value_type = winreg.QueryValueEx(key, STARTUP_VALUE_NAME)
                return str(command).strip()
            except FileNotFoundError:
                return None
        if sys.platform == "darwin":
            plist_path = self._macos_launch_agent_path()
            if not plist_path.is_file():
                return None
            try:
                with open(plist_path, "rb") as file:
                    payload = plistlib.load(file)
                args = payload.get("ProgramArguments")
                if isinstance(args, list) and len(args) >= 2 and args[1] == "--startup":
                    return f'"{args[0]}" --startup'
            except Exception:
                return None
            return None
        return None

    def _launch_on_startup_enabled(self) -> bool:
        registered = self._startup_registered_command()
        return registered is not None and registered == self._startup_command()

    def _reconcile_startup_registration(self, preferred_enabled: bool) -> bool:
        """清理或更新仍指向旧程序路径的开机自启项，返回最终开机自启状态。"""
        registered = self._startup_registered_command()
        if registered is None:
            return False
        if registered == self._startup_command():
            return True
        self._set_launch_on_startup(preferred_enabled)
        return preferred_enabled

    def _set_launch_on_startup(self, enabled: bool):
        if os.name == "nt":
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP_RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
                if enabled:
                    winreg.SetValueEx(key, STARTUP_VALUE_NAME, 0, winreg.REG_SZ, self._startup_command())
                else:
                    try:
                        winreg.DeleteValue(key, STARTUP_VALUE_NAME)
                    except FileNotFoundError:
                        pass
            self._cleanup_legacy_startup_entries()
            return
        if sys.platform == "darwin":
            plist_path = self._macos_launch_agent_path()
            if enabled:
                plist_path.parent.mkdir(parents=True, exist_ok=True)
                payload = {
                    "Label": MACOS_LAUNCH_AGENT_LABEL,
                    "ProgramArguments": self._startup_program_arguments(),
                    "RunAtLoad": True,
                    "KeepAlive": False,
                }
                with open(plist_path, "wb") as file:
                    plistlib.dump(payload, file)
            else:
                try:
                    plist_path.unlink()
                except FileNotFoundError:
                    pass
