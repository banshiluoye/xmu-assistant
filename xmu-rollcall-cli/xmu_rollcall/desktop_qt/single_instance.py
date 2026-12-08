"""单实例互斥与跨进程「双击唤起」事件：常量与模块级函数。

Windows 沿用 Win32 命名互斥量 + 命名事件（避免依赖 PySide6.QtNetwork）；
macOS / POSIX 使用 fcntl 文件锁 + 配置目录触发文件，同样零额外 Qt 依赖且在
PyInstaller 打包环境下稳定释放。
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QTimer

if TYPE_CHECKING:
    from .app import DashboardWindow

# 单例互斥量名：OS 在进程退出时自动释放。选 Win32 命名互斥量而非 Qt QLocalServer，
# 后者依赖 PySide6.QtNetwork 的命名管道后端，在 PyInstaller onefile 打包后不可靠。
SINGLE_INSTANCE_MUTEX_NAME = "xmu_assistant_dashboard_single"
# 首个实例持有的互斥量句柄（保活到进程结束，避免 GC 提前关闭导致单例失效）
_single_instance_mutex_handle = None
# POSIX / macOS 持有的文件锁句柄（进程退出后 OS 自动释放）
_posix_lock_file = None
# 跨进程「双击唤起开窗口」命名事件：FindWindow 按标题找窗口的方案在目标实例为
# --startup、主窗口从未创建/不可见（仅托盘）时够不到，改用命名事件置位通知。
SHOW_EVENT_NAME = "xmu_assistant_dashboard_show"
# 独占实例持有的事件句柄（保活到进程退出）；新实例双击时 OpenEvent + SetEvent。
_show_event_handle = None
# 监听 QTimer 的强引用（局部 QTimer 会被 GC 提前销毁导致不再触发）
_active_show_timers: list[QTimer] = []
MAIN_WINDOW_TITLE = "xmu助手"  # 跨版本 FindWindow 兼容标识，不随展示品牌改名


def _posix_lock_paths() -> tuple[Path, Path]:
    from ..config import get_config_dir

    config_dir = get_config_dir()
    config_dir.mkdir(parents=True, exist_ok=True)
    return (
        config_dir / f".{SINGLE_INSTANCE_MUTEX_NAME}.lock",
        config_dir / f".{SHOW_EVENT_NAME}.trigger",
    )


def _bring_window_to_front(window: "DashboardWindow") -> None:
    # 从未显示（仅托盘/--startup）→ 显示；最小化 → 恢复正常；再置顶激活
    if not window.isVisible():
        window.show()
    elif window.isMinimized():
        window.showNormal()
    if not window.isActiveWindow():
        window.raise_()
        window.activateWindow()


def acquire_single_instance() -> bool:
    """创建单实例锁。True=本实例是首个（持锁）；False=已有实例在跑。"""
    global _single_instance_mutex_handle, _show_event_handle, _posix_lock_file
    if os.name != "nt":
        try:
            import fcntl

            lock_path, trigger_path = _posix_lock_paths()
            stream = open(lock_path, "a+", encoding="utf-8")
            try:
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                stream.close()
                return False
            _posix_lock_file = stream
            try:
                if trigger_path.exists():
                    trigger_path.unlink()
            except OSError:
                pass
            return True
        except Exception:
            return True

    try:
        import win32event
        import win32api
        import winerror
    except ImportError:
        return True
    try:
        handle = win32event.CreateMutex(None, False, SINGLE_INSTANCE_MUTEX_NAME)
    except Exception:
        return True
    # ERROR_ALREADY_EXISTS(=183) 定义在 winerror（不在 win32event/win32con）：
    # CreateMutex 后立即查 LastError，已存在同名互斥量=首个实例已持有
    if win32api.GetLastError() == winerror.ERROR_ALREADY_EXISTS:
        try:
            win32api.CloseHandle(handle)
        except Exception:
            pass
        return False
    _single_instance_mutex_handle = handle  # 持有到进程退出，OS 自动释放
    # 首个实例额外创建命名「显示主窗口」事件：供后续实例双击唤起时跨进程置位。
    try:
        _show_event_handle = win32event.CreateEvent(None, True, False, SHOW_EVENT_NAME)
    except Exception:
        _show_event_handle = None
    return True


def raise_existing_instance_window() -> None:
    """找到已有实例的主窗口并唤到前台（用户再次双击 exe 时把托盘里的窗口弹出）。"""
    if os.name != "nt":
        return
    try:
        import win32gui
        import win32con
    except ImportError:
        return
    try:
        hwnd = win32gui.FindWindow(None, "厦大助手") or win32gui.FindWindow(None, MAIN_WINDOW_TITLE)
        if not hwnd:
            return
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        win32gui.SetForegroundWindow(hwnd)
    except Exception:
        pass


def activate_existing_instance() -> None:
    """非首个实例：通知独占实例把主窗口显示到前台。"""
    if os.name != "nt":
        try:
            _, trigger_path = _posix_lock_paths()
            trigger_path.write_text("show", encoding="utf-8")
        except Exception:
            pass
        return

    try:
        import win32event
        import win32api
    except ImportError:
        raise_existing_instance_window()
        return
    try:
        handle = win32event.OpenEvent(win32event.EVENT_MODIFY_STATE, False, SHOW_EVENT_NAME)
        if handle:
            win32event.SetEvent(handle)
            win32api.CloseHandle(handle)
            return
    except Exception:
        pass
    raise_existing_instance_window()


def _show_event_tick(window: "DashboardWindow") -> None:
    """事件已置位：把主窗口显示到前台并复位事件（QTimer 周期回调）。"""
    if os.name != "nt":
        try:
            _, trigger_path = _posix_lock_paths()
            if not trigger_path.exists():
                return
            try:
                trigger_path.unlink()
            except OSError:
                pass
        except Exception:
            return
        _bring_window_to_front(window)
        return

    try:
        import win32event
    except ImportError:
        return
    try:
        if win32event.WaitForSingleObject(_show_event_handle, 0) != win32event.WAIT_OBJECT_0:
            return
        win32event.ResetEvent(_show_event_handle)
    except Exception:
        return
    _bring_window_to_front(window)


def install_show_event_watcher(window: "DashboardWindow") -> None:
    """独占实例侧：监听「双击唤起」事件并周期检查（覆盖仅托盘常驻场景）。"""
    if os.name == "nt":
        try:
            import win32event  # noqa: F401  验证 pywin32 可用
        except ImportError:
            return
        if _show_event_handle is None:
            return
    elif _posix_lock_file is None:
        return

    timer = QTimer()
    timer.setInterval(500)
    timer.timeout.connect(lambda: _show_event_tick(window))
    timer.start()
    _active_show_timers.append(timer)  # 保强引用防 GC
