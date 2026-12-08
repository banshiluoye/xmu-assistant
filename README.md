# 厦大助手 · XMU Assistant

**在手机上看课表和待办，在电脑上管理课件与作业，让 AI Agent 读懂具体的课程任务。**

[下载 Windows](https://github.com/banshiluoye/xmu-assistant/releases/download/v1.10.3/XMU-Assistant-1.10.3.exe) · [下载 Android](https://github.com/banshiluoye/xmu-assistant/releases/download/v1.10.3/XMU-Assistant-Android-1.10.3.apk) · [接入 AI 客户端](#安装-mcp-和-skill) · [观看实验演示](#一句话启动实验任务)

</div>

我以 [democard/xmu_assistant v1.8.4](https://github.com/democard/xmu_assistant/tree/v1.8.4) 为基础，围绕自己的课程学习流程做了大幅改造。原作者提供了 Windows 和 Android 客户端、后台监控、教务查询和课件下载的基础。这个版本在此基础上重做了课件和作业流程、Android 周课表与后台恢复，并新增了可接入其他 AI 客户端的 MCP 和学习 Skill。

## 一句话启动实验任务

> 完成 TF 的环境配置与麻雀推荐系统的模型训练实验并提交。

[![观看实验录屏：从一句指令到核对报告](assets/screenshots/tensorflow-experiment-cover.png)](https://github.com/banshiluoye/xmu-assistant/blob/main/assets/screenshots/tensorflow-experiment.mp4)

[观看 42 秒实验录屏](https://github.com/banshiluoye/xmu-assistant/blob/main/assets/screenshots/tensorflow-experiment.mp4) · [下载 MP4](https://raw.githubusercontent.com/banshiluoye/xmu-assistant/main/assets/screenshots/tensorflow-experiment.mp4)

这是一次真实任务的录屏节选。Codex 通过厦大学习助手 MCP 核对作业要求，在本机验证 TensorFlow 环境，运行 TestModel 和 EmbeddingMLP，并检查保存的模型能否重新加载。视频后半段展示了实验报告的提交预览，以及交付后返回的报告和运行记录。正式提交前，由用户在 Windows 确认窗口核对并授权。

也可以只让 AI 给出实验方案，或让它根据课件讲解某个知识点并标出页码。Skill 指导 AI 查找资料和核对成果，MCP 提供课程与作业工具，代码运行使用 AI 客户端的本地环境。

## 相比原版，升级在哪里

对比基线为本项目采用的上游 **v1.8.4**。[查看原版功能与说明](https://github.com/democard/xmu_assistant/blob/v1.8.4/README.md)

| 场景 | 上游 v1.8.4 | 厦大助手 v1.10.3 |
| --- | --- | --- |
| **Android 锁屏监控** | 已有前台服务、会话恢复和电池设置提示，长期后台运行仍受厂商省电策略影响 | 新增分厂商的「锁屏监控设置」入口。监控期间可尝试续登，网络恢复后唤醒等待、失败时退避重试，并记录最近检查与异常 |
| **学习待办** | 可查学习记录和提醒 | Windows / Android 独立待办页，按课程、类型、截止时间和完成状态筛选。默认隐藏过期项，临期提醒可配置，测验可在浏览器打开 |
| **课件与自带资料** | 可按课程浏览和批量下载，Windows 列表已有平台章节目次 | Windows 下载目录细化到课程、章节和课件活动，目录分支按需展开。可添加外部教材或笔记，大文件保留原位置引用；已关联资料可供 MCP 读取 |
| **写作业与交附件** | 原版主要提供学习记录和课件下载 | 待办直达作业要求、教师附件及撰写界面，支持富文本和本地草稿。Windows 可拖入文件，Android 可拍照上传。作业允许时，学习 Skill 优先交附件，提交前可核对正文与文件清单 |
| **Android 课表** | 已有七天周表、日程视图和桌面小组件 | 重做周课表，打开即看整周，课程卡展示教室。支持单次改期、临时加课、节假日调课，以及平板横屏的周表与详情并排 |
| **AI 工作流** | 学习信息主要通过应用界面查询 | Windows 提供独立 MCP 与学习 Skill，AI 可按课程读取要求、附件和课件，处理本地成果，或分析用户给出的成绩表 |
| **故障排查与界面** | 已有系统通知与状态查看 | 双端连点校徽五次可导出诊断日志，Windows MCP 可读监控摘要。双端有浅色和深色模式，Android 适配平板 |

**锁屏漏检是这次改造针对的实际问题。** 荣耀等系统可能在长时间锁屏后限制应用，监控中断就有可能错过签到。此版本把厂商设置入口、会话续登、网络重试和诊断记录做进了监控流程。使用时从 Android 首页进入「锁屏监控设置」，按设备提示允许后台活动，再观察通知里的「最近检查」是否持续更新。后台行为仍取决于设备设置、系统、校园网络和会话，签到结果以教学平台记录为准。[荣耀后台运行说明](https://www.honor.com/cn/support/content/zh-cn00406916/) · [Android 休眠与应用待机机制](https://developer.android.com/training/monitoring-device-state/doze-standby)

## 界面预览

以下是应用的离线截图，课程、附件和教师均为演示数据。

### Windows

**课程课件** · 按章节和活动查找文件，课程目录可收纳本地教材与笔记。

<img src="assets/screenshots/windows-courseware.png" width="860" alt="Windows 课程课件，展示章节结构、文件图标和本地补充资料">

**学习待办与作业** · 在待办筛选课程任务，打开作业要求和附件，在编辑器里写正文或拖入文件。

| 学习待办 | 作业编辑 · 深色模式 |
| --- | --- |
| <img src="assets/screenshots/windows-tasks.png" width="460" alt="Windows 待办筛选与 UNIX 实验条目"> | <img src="assets/screenshots/windows-homework-dark.png" width="460" alt="Windows 深色作业编辑界面、教师附件和拖放区"> |

### Android 手机与平板

<p align="center">
<img src="assets/screenshots/android-phone-timetable.png" width="242" alt="Android 手机七天周课表，课程卡显示教室">
<img src="assets/screenshots/android-phone-tasks.png" width="242" alt="Android 手机学习待办与状态">
<img src="assets/screenshots/android-phone-homework.png" width="242" alt="Android 手机作业页，支持添加附件和拍照">
</p>

**平板横屏** · 周课表保留整周总览，右侧查看教室、教师和节次。

<img src="assets/screenshots/android-tablet-timetable.png" width="860" alt="Android 平板横屏的周课表与课程详情">

## 安装

| 平台 | 发布文件 | 使用方式 |
| --- | --- | --- |
| Windows | [1.10.3 EXE](https://github.com/banshiluoye/xmu-assistant/releases/download/v1.10.3/XMU-Assistant-1.10.3.exe) | 从托盘退出旧版，再运行新文件 |
| macOS（Apple Silicon · **Beta**） | [Releases · macOS arm64 Beta](https://github.com/banshiluoye/xmu-assistant/releases) | 拖入「应用程序」后执行下方放行命令（见 macOS Beta 说明） |
| Android | [1.10.3 APK](https://github.com/banshiluoye/xmu-assistant/releases/download/v1.10.3/XMU-Assistant-Android-1.10.3.apk) | Android 8.0 及以上，兼容同签名旧版覆盖安装 |
| AI 扩展（Windows / macOS arm64 Beta） | [Windows MCP 1.10.3](https://github.com/banshiluoye/xmu-assistant/releases/download/v1.10.3/XMU-Study-MCP-1.10.3-Windows.zip) · [Releases（含 macOS Beta）](https://github.com/banshiluoye/xmu-assistant/releases) | 解压后运行一键配置脚本或导入 `MCP通用配置.json` |
| 学习 Skill | [Skill 1.10.3](https://github.com/banshiluoye/xmu-assistant/releases/download/v1.10.3/xmu-study-assistant-skill-1.10.3.zip) | 解压后把 `xmu-study-assistant` 放入支持 Agent Skills 的客户端技能目录 |

首次使用请用自己的校园账号登录。发布文件的 SHA-256 见对应 Release 中的 `SHA256SUMS*.txt`，可用 PowerShell 的 `Get-FileHash` 或 macOS 的 `shasum -a 256` 核对。安卓沿用历史版本的调试签名用于覆盖更新，请以本仓库的发布文件与校验值核实来源。iOS 暂缓。

### macOS（Apple Silicon / arm64）Beta 说明

> **长期 Beta 提示**：由于维护者没有 MacBook 真机，macOS 版（仅支持 Apple Silicon M 系列芯片 `arm64`，含桌面端 `.dmg` 与独立 MCP）完全由 GitHub Actions 云端 Apple Silicon 构建机自动构建并通过自动化测试，**可能很长一段时间都会保持 Beta 状态**。欢迎 Mac 同学实测并在 Issue 反馈。

- **首次打开放行命令**：因未购买 Apple Developer 开发者公证，将 `XMU-Assistant.app` 拖入「应用程序」后如提示“无法验证开发者 / 已损坏”，在「终端」执行下面一行命令即可放行：
  ```bash
  xattr -cr /Applications/XMU-Assistant.app
  ```
- **凭据加密**：macOS 版默认对接 **系统钥匙串（Keychain）** 加密保存账号密码与会话（与 Windows DPAPI 同级）；未签名版本首次读写或更新后系统可能提示授权访问钥匙串，按需允许即可。若钥匙串不可用，会自动降级为仅当前用户可读写的 `0600` 私有文件。

### 安装 MCP 和 Skill（支持豆包 Work / Kimi / dsh / Codex 等主流客户端）

1. 先在桌面助手（Windows 或 macOS Beta）登录。MCP 复用当前桌面会话，读取本机监控诊断无需校园登录。
2. 解压对应平台的 AI 扩展 ZIP，在解压目录运行一键配置脚本（也会自动安装 `xmu-study-assistant` 学习 Skill）：
   - **Windows（PowerShell）**：`.\配置AI客户端.ps1`（Codex 也可继续用 `.\安装到Codex.ps1`）
   - **macOS（Apple Silicon Beta）**：`xattr -cr . && chmod +x ./install-mcp.sh && ./install-mcp.sh`
3. 接入各类 AI 客户端：
   - **豆包 Work / Kimi 桌面端 / Cherry Studio / Trae / Windsurf / Cline / Antigravity 等**：在客户端的 MCP 设置中新增本地 **STDIO** 服务，直接粘贴脚本生成的 `MCP通用配置.json`（或填入可执行文件绝对路径，参数留空）。
   - **Kimi CLI / dsh / Codex / Claude Desktop / Cursor**：可用脚本 `-Client kimi|dsh|codex|claude|cursor|all`（macOS 用 `--client ...`）自动写入并备份原配置，或直接运行可执行文件 `xmu-study-mcp --print-config all` 复制配置片段。
   - **不支持 Skill 的客户端**也可直接使用内置 `study_assistant` Prompt 与 `xmu://guide` Resource。
4. 重载 MCP 或重启客户端后，用「列出我未过期的学习待办」验证。云端 AI 客户端会把选定的课程内容交给所用模型服务，按需指定课程和文件。

[详细配置与多客户端接入说明](ai-integration/README.md) · [查看学习 Skill](ai-integration/skills/xmu-study-assistant/SKILL.md)

## 技术栈与源码

| 模块 | 技术栈 | 代码 |
| --- | --- | --- |
| 桌面端（Windows / macOS Beta） | Python、PySide6 / Qt Widgets、Requests、Windows DPAPI / macOS Keychain、PyInstaller | [桌面界面](xmu-rollcall-cli/xmu_rollcall/desktop_qt) |
| Android | Kotlin、Jetpack Compose / Material 3、协程、OkHttp、Foreground Service、WorkManager、Gradle | [Android 源码](android/app) |
| AI 与文档 | MCP Python SDK（STDIO）、Agent Skills、pypdf、本地资料索引与按账号隔离的工作目录 | [MCP 服务](xmu-rollcall-cli/xmu_rollcall/mcp_bridge) · [AI 扩展](ai-integration) |
| 回归验证 | pytest、Compose UI 测试、Robolectric、Android Lint | [Python 测试](tests) · [Android 测试](android/app/src/test) |

```mermaid
flowchart LR
    A["AI 客户端 + 学习 Skill"] <-->|"MCP / STDIO"| B["本地 MCP 服务"]
    B --> C["桌面会话 → 课程、作业和课件"]
    B --> D["本地课件索引与课程补充资料"]
    B --> E["工作目录：方案、代码和报告"]
```

MCP 按需启动，桌面应用无需为 AI 接入增加常驻轮询。大课件目录按需更新，本地大文件可只关联路径。

### 从源码构建

- **Windows** · 建立 Python 虚拟环境，安装 `requirements-ci.txt` 和 PyInstaller，执行 `python -m PyInstaller --noconfirm xmu-assistant.spec`。
- **macOS（Apple Silicon Beta）** · 在 Apple Silicon Mac（或 GitHub Actions `macos-latest`）安装 `xmu-rollcall-cli/requirements.txt`、`ai-integration/requirements.txt` 与 PyInstaller，执行 `bash scripts/build_macos_arm64.sh`，将同时产出 `.dmg` 与 macOS MCP `.zip`。
- **Android** · 使用 JDK 17 与 Android SDK 35，在 `android` 目录执行 `gradlew.bat :app:testDebugUnitTest :app:lintDebug :app:assembleDebug`，或用 `bash gradlew` 执行相同任务。自行签名的 APK 只能覆盖同签名应用。
- **MCP** · 安装 `ai-integration/requirements.txt`，把 `xmu-rollcall-cli` 加入 Python 搜索路径后运行 `python -m xmu_rollcall.mcp_bridge`。独立运行包可用 `python -m PyInstaller --noconfirm scripts/xmu-mcp.spec` 构建。

## 隐私与来源

账号、会话、课程数据、个人资料、运行日志及签名密钥保存在使用者或构建者本机。界面截图使用合成资料。实验视频取自实际操作，公开片段已遮去本机路径和个人提交记录编号。MCP 可读选定的教学资料，符合权限条件时才写入草稿或提交。反馈监控问题时，可连点应用校徽五次导出日志，分享前请遮盖个人信息。

代码沿用 [Apache-2.0 许可](LICENSE)。感谢 [democard/xmu_assistant](https://github.com/democard/xmu_assistant) 与项目所用开源依赖的作者。校徽与素材来源见 [校徽说明](assets/XMU-EMBLEM-SOURCE.md) 及各素材目录的署名文件。本项目由个人独立维护。
