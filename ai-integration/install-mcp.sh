#!/usr/bin/env bash
set -euo pipefail

CLIENT="auto"
PROJECT_DIR=""
DRAFT_ONLY=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --client)
      CLIENT="${2:-auto}"
      shift 2
      ;;
    --project-dir)
      PROJECT_DIR="${2:-}"
      shift 2
      ;;
    --draft-only)
      DRAFT_ONLY=1
      shift
      ;;
    -h|--help)
      cat <<'EOF'
用法: ./install-mcp.sh [--client auto|json|dsh|codex|claude|cursor|kimi|all] [--project-dir PATH] [--draft-only]

功能:
  1. 自动放行 macOS 隔离属性 (xattr -cr) 并赋予 xmu-study-mcp 可执行权限
  2. 在运行包目录生成带真实绝对路径的 MCP通用配置.json / dsh配置片段.json / Codex配置片段.toml
  3. 安装学习 Skill 到 ~/.agents/skills/xmu-study-assistant
  4. 按需自动写入 Codex / Claude Desktop / Cursor / Kimi CLI / dsh 配置（修改前自动备份）
EOF
      exit 0
      ;;
    *)
      echo "未知参数: $1" >&2
      exit 2
      ;;
  esac
done

BUNDLE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

SERVER=""
for candidate in "$BUNDLE_ROOT"/xmu-study-mcp*; do
  if [[ -f "$candidate" && "$candidate" != *.zip && "$candidate" != *.sha256 && "$candidate" != *.txt && "$candidate" != *.before-* ]]; then
    SERVER="$candidate"
    break
  fi
done

if [[ -z "$SERVER" ]]; then
  echo "请从完整运行包执行脚本，当前目录缺少 xmu-study-mcp 可执行文件：$BUNDLE_ROOT" >&2
  exit 1
fi

if [[ "$(uname -s)" == "Darwin" ]]; then
  xattr -cr "$BUNDLE_ROOT" 2>/dev/null || true
fi
chmod +x "$SERVER"

if command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="python3"
else
  echo "缺少 python3，请先安装 Python 3 或直接手动复制路径：$SERVER" >&2
  exit 1
fi

"$PYTHON_BIN" - "$BUNDLE_ROOT" "$SERVER" "$CLIENT" "$PROJECT_DIR" "$DRAFT_ONLY" <<'PY'
import datetime
import json
import os
from pathlib import Path
import re
import shutil
import sys

bundle_root = Path(sys.argv[1]).resolve()
server = str(Path(sys.argv[2]).resolve())
client = sys.argv[3]
project_dir = sys.argv[4]
draft_only = sys.argv[5] == "1"
args = ["--draft-only"] if draft_only else []

def backup_and_write(path: Path, new_text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        old_text = path.read_text(encoding="utf-8", errors="replace")
        if old_text != new_text:
            stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
            shutil.copy2(path, path.with_name(f"{path.name}.before-xmu-study-{stamp}"))
    tmp = path.with_name(f"{path.name}.xmu-study.tmp")
    tmp.write_text(new_text, encoding="utf-8")
    os.replace(tmp, path)

def merge_json(path: Path, include_cwd_env: bool = False) -> None:
    data = {}
    if path.exists():
        raw = path.read_text(encoding="utf-8", errors="replace").strip()
        if raw:
            data = json.loads(raw)
    servers = data.get("mcpServers")
    if not isinstance(servers, dict):
        servers = {}
    entry = {"command": server, "args": args}
    if include_cwd_env:
        entry["cwd"] = str(bundle_root)
        entry["env"] = {}
    servers["xmu-study"] = entry
    data["mcpServers"] = servers
    backup_and_write(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")

def install_codex(path: Path) -> None:
    old = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
    new_section = (
        "[mcp_servers.xmu-study]\n"
        f"command = {json.dumps(server, ensure_ascii=False)}\n"
        f"args = {json.dumps(args, ensure_ascii=False)}\n"
        "startup_timeout_sec = 30\n"
        "tool_timeout_sec = 600\n\n"
    )
    pattern = re.compile(r"(?ms)^\[mcp_servers\.xmu-study\]\s*\r?\n.*?(?=^\[|\Z)")
    if pattern.search(old):
        updated = pattern.sub(lambda _: new_section, old)
    elif old.strip():
        updated = old.rstrip() + "\n\n" + new_section
    else:
        updated = new_section
    backup_and_write(path, updated)

generic_path = bundle_root / "MCP通用配置.json"
dsh_snippet = bundle_root / "dsh配置片段.json"
codex_snippet = bundle_root / "Codex配置片段.toml"

backup_and_write(
    generic_path,
    json.dumps({"mcpServers": {"xmu-study": {"command": server, "args": args}}}, ensure_ascii=False, indent=2) + "\n",
)
backup_and_write(
    dsh_snippet,
    json.dumps({"mcpServers": {"xmu-study": {"command": server, "args": args, "cwd": str(bundle_root), "env": {}}}}, ensure_ascii=False, indent=2) + "\n",
)
backup_and_write(
    codex_snippet,
    "[mcp_servers.xmu-study]\n"
    f"command = {json.dumps(server, ensure_ascii=False)}\n"
    f"args = {json.dumps(args, ensure_ascii=False)}\n"
    "startup_timeout_sec = 30\n"
    "tool_timeout_sec = 600\n",
)

home = Path.home()
skill_src = bundle_root / "skills" / "xmu-study-assistant"
skill_dst = home / ".agents" / "skills" / "xmu-study-assistant"
installed_skill = None
if (skill_src / "SKILL.md").is_file():
    skill_dst.mkdir(parents=True, exist_ok=True)
    shutil.copy2(skill_src / "SKILL.md", skill_dst / "SKILL.md")
    for sub in ("agents", "references"):
        src_sub = skill_src / sub
        if src_sub.is_dir():
            dst_sub = skill_dst / sub
            dst_sub.mkdir(parents=True, exist_ok=True)
            for item in src_sub.iterdir():
                if item.is_file():
                    shutil.copy2(item, dst_sub / item.name)
    installed_skill = str(skill_dst)

if client == "all":
    targets = ["codex", "claude", "cursor", "kimi", "dsh"]
elif client == "auto":
    targets = []
    if (home / ".codex").exists():
        targets.append("codex")
    if (home / "Library" / "Application Support" / "Claude").exists():
        targets.append("claude")
    if (home / ".cursor").exists():
        targets.append("cursor")
    if (home / ".kimi").exists():
        targets.append("kimi")
    if project_dir or (Path.cwd() / ".dsh").exists():
        targets.append("dsh")
elif client == "json":
    targets = []
else:
    targets = [client]

configured = []
for t in targets:
    if t == "codex":
        p = Path(os.environ.get("CODEX_HOME", str(home / ".codex"))) / "config.toml"
        install_codex(p)
        configured.append(f"Codex: {p}")
    elif t == "claude":
        p = home / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json"
        merge_json(p)
        configured.append(f"Claude Desktop: {p}")
    elif t == "cursor":
        p = home / ".cursor" / "mcp.json"
        merge_json(p)
        configured.append(f"Cursor: {p}")
    elif t == "kimi":
        p = home / ".kimi" / "mcp.json"
        merge_json(p)
        configured.append(f"Kimi CLI: {p}")
    elif t == "dsh":
        base = Path(project_dir).resolve() if project_dir else Path.cwd()
        p = base / ".dsh" / "mcp.json"
        merge_json(p, include_cwd_env=True)
        configured.append(f"dsh: {p}")

print("已生成最新通用配置片段：")
print(f"  - 通用 JSON（豆包 Work / Kimi / Cherry Studio / Trae / Windsurf / Cline / Antigravity 等）：{generic_path}")
print(f"  - dsh 片段：{dsh_snippet}")
print(f"  - Codex 片段：{codex_snippet}")
if installed_skill:
    print(f"已同步学习 Skill：{installed_skill}")
if configured:
    print("已自动写入以下客户端配置（原配置均已同目录备份）：")
    for item in configured:
        print(f"  - {item}")
else:
    print("未自动修改任何客户端文件；如需自动写入指定客户端，可传 --client codex|claude|cursor|kimi|dsh|all。")
print("正式交付：" + ("未启用（仅草稿）" if draft_only else "已启用（提交前由 macOS 本机窗口请求确认）"))
PY
