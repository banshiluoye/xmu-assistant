"""OS-backed secret protection for desktop config and session cookies.

凭据敏感字段（统一身份认证密码 / SMTP 授权码 / PushPlus token / 会话 cookie）的
本机用户级加密存储。设计目标：

- Windows：pywin32 ``win32crypt.CryptProtectData / CryptUnprotectData``（DPAPI），
  密文前缀 ``dpapi:``；在模块导入期一次性加载并缓存，保存路径绝不懒加载。
- macOS：系统钥匙串（Keychain，通过 ``/usr/bin/security -i`` 经 stdin 写入，不在
  命令行参数中暴露明文），密文引用前缀 ``keychain:``，桌面端与 MCP 共用同一
  Keychain service 以便复用登录态；若运行环境无可用钥匙串（如无头 CI 或用户拒绝
  授权），打印一次告警并自动降级为 ``0600`` 权限的本机私有文件保存。
- 向后兼容旧明文：读取时无已知密文前缀视为旧明文原样返回；幂等防双重加密。
"""
from __future__ import annotations

import base64
import os
import re
import secrets as _stdlib_secrets
import subprocess
import sys
import threading

DPAPI_PREFIX = "dpapi:"
KEYCHAIN_PREFIX = "keychain:"
KEYCHAIN_SERVICE = "com.xmu.assistant.secrets"
_KEYCHAIN_SLOT_RE = re.compile(r"^[0-9a-f]{16,64}$")

_warned_unsupported = False
_warned_unavailable = False
_warned_keychain_unavailable = False

_keychain_lock = threading.RLock()
_keychain_slot_to_plain: dict[str, str] = {}
_keychain_plain_to_slot: dict[str, str] = {}

_win32crypt = None
_win32crypt_error: str | None = None
if os.name == "nt":
    # 启动期导入并把失败原因记下来。此刻不直接 _warn：secrets 被 config 顶层引用，
    # config 尚在初始化、diag 通道未就绪（见 _warn 的延迟导入注释），
    # 告警延到首次使用时补发（_require_win32crypt）。
    try:
        import win32crypt as _win32crypt
    except ImportError as exc:
        _win32crypt = None
        _win32crypt_error = repr(exc)


def _warn(message: str) -> None:
    """安全降级告警双通道：print（源码运行可见）+ diag.log 落盘（exe 无 stdout 可见）。

    diag_log 经函数内延迟导入：secrets 被 config 顶层引用，而 diag_log 模块级
    `from . import config`，模块期直连会成环；调用期导入两模块均已就绪。
    """
    print(message)
    try:
        from .diag_log import log

        log(message)
    except Exception:
        pass


def _require_win32crypt():
    """返回启动期缓存的 win32crypt 模块；不可用时补发一次带根因的告警并返回 None。"""
    global _warned_unavailable
    if _win32crypt is None and os.name == "nt" and not _warned_unavailable:
        _warned_unavailable = True
        reason = _win32crypt_error or "未知原因"
        _warn(
            f"警告：win32crypt 不可用（{reason}），无法加密保存凭据。"
            "请检查 pywin32 安装或打包配置。"
        )
    return _win32crypt


def is_protected(value: str) -> bool:
    """判断字符串是否带有本模块管理的密文/钥匙串引用前缀。"""
    return bool(value and (value.startswith(DPAPI_PREFIX) or value.startswith(KEYCHAIN_PREFIX)))


def is_supported() -> bool:
    return os.name == "nt" or sys.platform == "darwin"


def _warn_keychain_unavailable_once(reason: str) -> None:
    global _warned_keychain_unavailable
    if not _warned_keychain_unavailable:
        _warned_keychain_unavailable = True
        _warn(
            f"警告：macOS 钥匙串不可用（{reason}），本次将回退为 0600 本机私有文件保存凭据。"
        )


def _keychain_store(slot: str, plaintext: str) -> bool:
    payload_b64 = base64.b64encode(plaintext.encode("utf-8")).decode("ascii")
    # 经 stdin 调用 security -i，避免明文或载荷出现在进程 argv（ps 可见）中
    command_line = (
        f'add-generic-password -U -s "{KEYCHAIN_SERVICE}" '
        f'-a "{slot}" -w "{payload_b64}"\n'
    )
    try:
        result = subprocess.run(
            ["/usr/bin/security", "-i"],
            input=command_line,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        _warn_keychain_unavailable_once(repr(exc))
        return False
    if result.returncode != 0:
        reason = (result.stderr or result.stdout or f"exit={result.returncode}").strip()
        _warn_keychain_unavailable_once(reason)
        return False
    return True


def _keychain_load(slot: str) -> str | None:
    with _keychain_lock:
        if slot in _keychain_slot_to_plain:
            return _keychain_slot_to_plain[slot]
    try:
        result = subprocess.run(
            [
                "/usr/bin/security",
                "find-generic-password",
                "-s",
                KEYCHAIN_SERVICE,
                "-a",
                slot,
                "-w",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    raw = result.stdout.strip()
    if not raw:
        return None
    try:
        plaintext = base64.b64decode(raw, validate=True).decode("utf-8")
    except Exception:
        return None
    with _keychain_lock:
        _keychain_slot_to_plain[slot] = plaintext
        _keychain_plain_to_slot[plaintext] = slot
    return plaintext


def _protect_macos(plaintext: str) -> str:
    with _keychain_lock:
        existing_slot = _keychain_plain_to_slot.get(plaintext)
    if existing_slot:
        return KEYCHAIN_PREFIX + existing_slot
    slot = _stdlib_secrets.token_hex(16)
    if not _keychain_store(slot, plaintext):
        # 方案 1 兜底：钥匙串不可用（如无头 CI / 锁定状态）时降级回 0600 私有文件
        return plaintext
    with _keychain_lock:
        _keychain_slot_to_plain[slot] = plaintext
        _keychain_plain_to_slot[plaintext] = slot
    return KEYCHAIN_PREFIX + slot


def protect(plaintext: str, *, force_plaintext: bool = False) -> str:
    """加密凭据；force_plaintext 用于已知明文输入，默认保留旧密文幂等行为。"""
    if not plaintext:
        return plaintext
    if not force_plaintext and is_protected(plaintext):
        # 兼容旧调用方传入已加密值；config 的已知明文使用 force_plaintext。
        return plaintext
    if os.name == "nt":
        module = _require_win32crypt()
        if module is None:
            raise RuntimeError("Windows 凭据加密不可用，已停止保存；请修复安装后重试。")
        try:
            blob = module.CryptProtectData(plaintext.encode("utf-8"), None, None, None, None, 0)
            return DPAPI_PREFIX + base64.b64encode(blob).decode("ascii")
        except Exception as exc:
            raise RuntimeError("Windows 凭据加密失败，已保留原配置，未写入明文。") from exc
    if sys.platform == "darwin":
        return _protect_macos(plaintext)
    return plaintext


def unprotect(stored: str) -> str:
    """解密 ``dpapi:<base64>`` 或读取 ``keychain:<slot>``；无前缀视为旧明文原样返回。"""
    if not stored:
        return stored
    if stored.startswith(KEYCHAIN_PREFIX):
        slot = stored[len(KEYCHAIN_PREFIX):]
        if not _KEYCHAIN_SLOT_RE.fullmatch(slot):
            # 前缀命中但非合法随机句柄：视为真实密码恰以 keychain: 开头
            return stored
        if sys.platform != "darwin":
            global _warned_unsupported
            if not _warned_unsupported:
                _warn("警告：检测到 macOS 钥匙串凭据但当前平台非 macOS，无法读取。")
                _warned_unsupported = True
            return ""
        loaded = _keychain_load(slot)
        return "" if loaded is None else loaded
    if not stored.startswith(DPAPI_PREFIX):
        return stored
    payload = stored[len(DPAPI_PREFIX):]
    # 前缀命中但载荷非合法 base64：视为「真实密码恰以 dpapi: 开头」的明文原样返回，
    # 避免把普通凭据误判为密文去解码失败后清空（凭据丢失需重登）。
    try:
        blob = base64.b64decode(payload, validate=True)
    except Exception:
        return stored
    if os.name != "nt":
        if not _warned_unsupported:
            _warn("警告：检测到加密凭据但当前平台非 Windows，无法解密。")
            _warned_unsupported = True
        return ""
    module = _require_win32crypt()
    if module is None:
        return ""
    try:
        # CryptUnprotectData 返回 (description, plaintext_bytes)
        return module.CryptUnprotectData(blob, None, None, None, 0)[1].decode("utf-8")
    except Exception:
        # 跨用户/损坏：返回空，让上层走"凭据失效需重新登录"路径，而不是报崩溃
        return ""
