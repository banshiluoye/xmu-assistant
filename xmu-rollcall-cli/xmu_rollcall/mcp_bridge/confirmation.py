"""A local OS confirmation owned by the MCP process, independent of the AI client."""
import ctypes
import subprocess
import sys


CONFIRMATION_TITLE = "厦大助手 · 确认正式提交"


def _label(value, limit=120):
    text = " ".join(str(value).replace("\0", "").split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _format_confirmation_message(plan, *, confirm_button="确定"):
    course = _label(plan.get("course_name") or plan["course_id"])
    title = _label(plan.get("title") or plan["activity_id"])
    lines = [
        f"课程：{course}",
        f"作业：{title}（{_label(plan['activity_id'])}）",
        f"计划：{plan['plan_id'][:8]}",
        "已有正式提交，将更新平台记录。" if plan.get("previously_submitted")
        else "确认后向教学平台正式交付。",
        "正文：有正文" if plan["content_html"] else "正文：空",
    ]
    for label, files in (
        ("新增附件", plan["files"]),
        ("保留附件", plan["existing"]),
        ("移除附件", plan.get("removed_existing_files", [])),
    ):
        lines.append(f"{label}：{len(files)} 项")
        lines.extend(f"  {_label(item['name'], 72)}" for item in files[:4])
        if len(files) > 4:
            lines.append("  其余文件见 AI 展示的提交预览。")
    lines.append(f"\n请与 AI 展示的完整预览核对，点「{confirm_button}」正式提交。")
    return "\n".join(lines)


def confirm_on_windows(plan):
    message = _format_confirmation_message(plan, confirm_button="确定")
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    message_box = user32.MessageBoxW
    message_box.argtypes = (ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint)
    message_box.restype = ctypes.c_int
    ok_cancel = 0x1
    warning_icon = 0x30
    default_cancel = 0x100
    foreground = 0x10000
    topmost = 0x40000
    return message_box(
        None, message, CONFIRMATION_TITLE,
        ok_cancel | warning_icon | default_cancel | foreground | topmost,
    ) == 1


_MACOS_DIALOG_SCRIPT = """on run argv
    set msg to item 1 of argv
    set dlgTitle to item 2 of argv
    set btn to button returned of (display dialog msg with title dlgTitle buttons {"取消", "确认提交"} default button "取消" cancel button "取消" with icon caution)
    return btn
end run"""


def confirm_on_macos(plan):
    message = _format_confirmation_message(plan, confirm_button="确认提交")
    try:
        result = subprocess.run(
            ["/usr/bin/osascript", "-e", _MACOS_DIALOG_SCRIPT, "--", message, CONFIRMATION_TITLE],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=300,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode == 0 and result.stdout.strip() == "确认提交"


def get_platform_confirmer(platform=None):
    target = sys.platform if platform is None else platform
    if target == "win32":
        return confirm_on_windows
    if target == "darwin":
        return confirm_on_macos
    return None
