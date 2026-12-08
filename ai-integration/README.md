# 厦大 AI 学习助手（MCP + Skill）

与桌面助手（Windows 正式版 / macOS Apple Silicon Beta）配套的本地 **STDIO MCP 服务**与 **Agent Skill**。按需启动，复用当前桌面账号保存的登录态，无常驻后台进程。

## 一键生成配置 / 接入主流 AI Agent 客户端

先在桌面助手完成校园登录，再按你的系统在解压后的运行包目录执行配置脚本：

- **Windows（PowerShell）**：
  ```powershell
  .\配置AI客户端.ps1
  ```
- **macOS（Apple Silicon Beta，终端）**：
  ```bash
  xattr -cr . && chmod +x ./install-mcp.sh && ./install-mcp.sh
  ```

脚本会自动：
1. 生成带当前真实绝对路径的 `MCP通用配置.json`、`dsh配置片段.json`、`Codex配置片段.toml`；
2. 将 `xmu-study-assistant` 学习 Skill 同步到 `~/.agents/skills/xmu-study-assistant`；
3. 自动检测本机已存在的配置目录（Codex / Claude Desktop / Cursor / Kimi CLI / dsh）并安全写入（改动前自动同目录备份）。

也可直接运行可执行文件打印配置片段（例如 `xmu-study-mcp-1.10.3.exe --print-config all` 或 `./xmu-study-mcp-1.10.3 --print-config all`）。

### 常见客户端接入对照表

| 客户端 | 接入方式 |
| :--- | :--- |
| **豆包 Work** | 在「设置 / 工具 / MCP」选择 **新增 STDIO MCP** 或 **导入 JSON**，直接粘贴生成的 `MCP通用配置.json`（或填入命令路径、参数留空） |
| **Kimi（Kimi CLI / 桌面端）** | Kimi CLI 可直接运行 `.\配置AI客户端.ps1 -Client kimi`（macOS 用 `./install-mcp.sh --client kimi`）写入 `~/.kimi/mcp.json`；桌面端可直接粘贴 `MCP通用配置.json` |
| **dsh** | 运行 `.\配置AI客户端.ps1 -Client dsh -ProjectDir <项目目录>`（macOS 用 `./install-mcp.sh --client dsh --project-dir <项目目录>`）写入 `.dsh/mcp.json`，或直接复制 `dsh配置片段.json` |
| **Codex** | 运行 `.\配置AI客户端.ps1 -Client codex` 或旧脚本 `.\安装到Codex.ps1`（macOS 用 `./install-mcp.sh --client codex`），写入 `~/.codex/config.toml` 并安装 Skill |
| **Claude Desktop / Claude Code** | 运行 `.\配置AI客户端.ps1 -Client claude`（macOS 用 `./install-mcp.sh --client claude`），或粘贴 `MCP通用配置.json` |
| **Cursor / Windsurf / Trae / Cline** | Cursor 可用 `-Client cursor` 写入 `~/.cursor/mcp.json`；其余 IDE 在 MCP 设置中粘贴 `MCP通用配置.json` |
| **Cherry Studio / Antigravity / 其他 STDIO 客户端** | 添加本地 STDIO 服务，命令填 `xmu-study-mcp` 绝对路径，参数留空（`[]`），或直接导入 `MCP通用配置.json` |

> **不支持 Agent Skills 的客户端也能直接用**：服务内置了 `study_assistant` Prompt 和 `xmu://guide` Resource，客户端加载 MCP 工具后即可自动遵循课程与作业流程。  
> **纯网页 AI 说明**：纯浏览器网页无法直接拉起本机进程；需使用带本地 MCP 桥接的桌面/CLI 客户端。

完成配置后重启客户端或重载 MCP，输入下面任意一句验证：

> 用厦大学习助手列出我的课程和未过期待办。

> 根据《计算机网络与通信》课件讲解 IPv6，注明课件页码，并给我几道练习。

> 查这门课期末、实验和平时成绩各占多少，给出依据。

> 读取实验作业的要求和附件，参考相关课件生成报告和代码，先保存本地成果。

## 会话与诊断

桌面端收到平台续期的会话后会同步到本机缓存，供 MCP 读取。排查连接时调用 `get_status(verify=true)`，用教学平台只读请求核验会话。默认返回的 `unchecked` 表示尚未验证，`unknown` 表示暂时无法确认，`expired` 表示平台拒绝会话。`bundled_desktop_version` 记录打包所用源码版本。

诊断桌面监控时，使用 `get_monitor_logs` 读取最近的启停、轮询、会话过期和处理结果（默认 100 条，最多 300 条）。它与点校徽导出使用同一份固定诊断日志，无需校园登录。

成绩构成来自实际课程介绍/大纲；个人分布需要提供成绩文件，班级分布需要真实的班级数据。当前扩展不连接教务成绩接口，也不自动获取全班成绩。默认 `score,credits` 两列的 CSV 或 JSON 数组可做均分、学分加权均分和分段统计，支持自定义中文列名，不推算 GPA。

## 资料与成果

首次 `get_status` 会返回当前账号的工作目录。默认是桌面配置目录下 `mcp-workspaces/账号摘要`，可以用启动参数 `--workspace <目录>` 更改根目录，仍自动按账号隔离。如果桌面助手使用 `XMU_ROLLCALL_CONFIG_DIR` 自定义配置目录，MCP 启动环境需使用相同值。

`list_course_materials` 查标题与章节；选取文件下载后，`read_document` 按页/幻灯片读取，`search_documents` 在已索引内容中找关键词。下载默认缓存，课件更新后用 `refresh=true` 重新获取。搜索不会暗中扫描全盘或自动下载全部课程。

内置读取 PDF 文字、DOCX、PPTX、XLSX、常见文本/代码和 ZIP 目录及选定成员。PDF 扫描页、旧版 DOC/PPT、音视频需要客户端现有视觉/OCR或专用工具；图片可用 `read_image`。不会执行附件中的宏或代码。

使用桌面助手添加本地教材或笔记后，可用 `list_local_materials` 按课程列出资料，`open_local_material` 直接引用原文件（不复制），大于 64 MiB 的有效 PDF 可按指定页读取（最大 1 GiB）。

`create_artifact` 新建文本成果，保存在账号工作目录的 `outputs` 内。DOCX/PDF 等可由 AI 客户端文件工具生成，再调用 `register_artifact` 登记相对此账号目录的路径。文件命名冲突不覆盖原成果；课程、作业 ID 可用于防止错传。

自动下载单文件 256 MiB；文本解析单文件 64 MiB、文本最多 200 万字符，PDF/PPTX 最多 500 页/张；一次读取最多 24000 字符。全文查询一次最多检索 100 个已索引文件，请用课程筛选缩小范围。

## 平台写入与本机确认

先用 `prepare_submission` 生成本地计划和预览。省略 `content_html` 保留原正文，空字符串清空。原附件默认保留。用户只要求平台草稿时调用 `commit_submission(mode="draft")`。

作业允许时优先只交附件，新作业的正文留空。用户或作业要求明确指定正文时，在提交预览中提醒一次：畅课可能把正文转为 PDF，网页附件栏里可能多出一项，名称有时显示为空。

正式交付时，AI 先展示预览，再调用 `commit_submission(mode="submit")`：
- **Windows**：弹出原生 Windows 确认窗口（默认聚焦「取消」）；
- **macOS（Beta）**：通过系统 `osascript` 弹出原生确认窗口（默认聚焦「取消」）。

用户点击确认后才开始上传，取消即终止该计划。只需草稿时可传 `--draft-only`（或脚本的 `-DraftOnly` / `--draft-only`）。`--allow-submit` 仅保留旧配置兼容。

计划有效期 30 分钟。确认后以文件摘要校验实际上传的内容，平台记录改变时阻止写入。工具超时或回执不明时调用 `get_submission_status` 核对，MCP 会阻止同一作业的其他计划重复写入。分组作业支持读取和生成本地成果，交付由用户处理。

账号登录态在服务内部复用，不传密码、Cookie 或任意系统文件。云端 AI 会收到你选择读取的课程和作业内容；本地 MCP 本身不代表模型在本地运行。

## 开发与验证

源码安装可用 `pip install -e ./xmu-rollcall-cli[mcp]`，或安装 `ai-integration/requirements.txt` 后设置源码目录。启动：

```bash
python -m xmu_rollcall.mcp_bridge
```

独立程序构建：`python -m PyInstaller --noconfirm scripts/xmu-mcp.spec`（支持 Windows 与 macOS）。使用官方 Python SDK 1.30.0；PDF 解析器 6.21.4。扩展是可选依赖，原桌面打包排除了 MCP 模块。
