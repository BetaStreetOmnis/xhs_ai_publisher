<div align="center">

<img src="docs/assets/logo.svg" alt="小红书 AI 发布助手 Logo" width="76" height="76" />

<h1>小红书 AI 发布助手</h1>

<p><strong>一篇公众号文章，改成小红书图文、知乎长文和 X 短帖。每份都能单独改，单独导出。</strong></p>

<p>
  <a href="https://github.com/BetaStreetOmnis/xhs_ai_publisher/stargazers">
    <img src="https://img.shields.io/github/stars/BetaStreetOmnis/xhs_ai_publisher?style=for-the-badge&color=ff2442" alt="GitHub Stars" />
  </a>
  <a href="https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases">
    <img src="https://img.shields.io/badge/Release-v2.0.0--rc.2-ff6b35?style=for-the-badge" alt="Release" />
  </a>
  <img src="https://img.shields.io/badge/Python-3.10--3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-1f2937?style=for-the-badge" alt="Platform" />
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/License-Apache%202.0-16a34a?style=for-the-badge" alt="License" />
  </a>
</p>

<p>
  <a href="#-桌面版下载与免安装方式">桌面版下载</a> ·
  <a href="https://xhs.koudaimao.top/">在线排版试用</a> ·
  <a href="#-在线-mcp-接入">在线 MCP 接入</a> ·
  <a href="https://xhs.koudaimao.top/guide">使用手册</a> ·
  <a href="#-社区与定制支持">社区与定制</a> ·
  <a href="readme_en.md">English</a>
</p>

<br/>

<img src="docs/assets/editor-rc3.png" alt="rc.3 桌面编辑器：左侧改稿，右侧实时预览咖啡手记封面" width="900" />

<p><sub>上图对应 <strong>rc.3 候选版源码</strong>：左侧写稿选图，右侧实时预览并导出成品图文。</sub></p>

</div>

---

## ✨ 核心能力

<table>
<tr>
<td width="50%" valign="top">

### 🎨 离线图文与摄影排版
- **开箱即写**：无需先配模型或登录账号，本机离线即可写稿、排版与导出
- **5 款摄影封面 + 13 款精选模板**：支持摄影画报、奶油杂志、橙色手账、极简留白、午夜画刊等风格
- **多图与自动续页**：最多拖入 9 张配图并自由排序，长文自动分页，一键导出 `笔记.txt` 与编号成品图
- **历史草稿自动防丢**：实时落盘当前草稿，新建、导入、生成或切换样例前自动归档最近 15 篇历史记录，工具栏一键恢复

</td>
<td width="50%" valign="top">

### 🔀 公众号一稿三发
- **链接直出三份稿件**：粘贴公开公众号文章链接，本机按原文与图注拆分为 **小红书 / 知乎 / X** 三份独立草稿
- **数据对比竖卡**：识别同口径计数、延迟/续航等连续指标或对比表时，自动整理小红书竖版对比图
- **独立进度管理**：逐篇校对、选图、导出或辅助填入网页，不覆盖原有笔记

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🤖 可选 AI 写稿与中文润色
- **自由接入模型**：支持 OpenAI 兼容、Claude、Kimi、GLM、Ollama 等接口，密钥本地加密保存
- **去 AI 味二次润色**：内置中文改稿规则，可在设置中随时开关，[查看规则与示例](docs/chinese-writing.md)
- **热榜与定时提醒**：内置多平台热榜导入与一次性提醒 / 热点草稿生成

</td>
<td width="50%" valign="top">

### 🌐 辅助填入 & 远程 MCP
- **人工确认、本人发布**：桌面端在独立可见浏览器中辅助上传图文并填写标题正文，最终核对与发布由你完成
- **独立会话隔离**：不导入常用 Chrome 登录态，支持个人电脑按需记住或一键清除独立登录配置
- **在线 MCP 渲染**：支持 Claude Code / Codex / OpenClaw 等客户端直接调用排版出图

</td>
</tr>
</table>

---

## 🖼️ 成品与界面预览

<table>
<tr>
<td align="center" width="33%">
  <img src="docs/assets/coffee-cover-rc3.png" alt="咖啡手记摄影封面成品" width="260" /><br/>
  <sub><strong>摄影封面成品</strong>（离线导出）</sub>
</td>
<td align="center" width="33%">
  <img src="docs/assets/coffee-body-rc3.png" alt="咖啡手记正文图成品" width="260" /><br/>
  <sub><strong>配套正文页</strong>（自动排版）</sub>
</td>
<td align="center" width="33%">
  <img src="docs/assets/desktop-coffee-export.gif" alt="桌面端改稿与导出流程演示" width="260" /><br/>
  <sub><strong>改稿与一键导出</strong>（动态演示）</sub>
</td>
</tr>
</table>

<table>
<tr>
<td align="center" width="50%">
  <img src="docs/assets/quick-share-rc3.png" alt="粘贴公众号链接一键进入一稿三发" width="420" /><br/>
  <sub><strong>空白页贴入公众号链接</strong>，回车进入一稿三发</sub>
</td>
<td align="center" width="50%">
  <img src="docs/assets/three-drafts-rc3.png" alt="小红书、知乎、X 三份独立稿件" width="420" /><br/>
  <sub><strong>小红书 / 知乎 / X 独立改稿</strong>与逐篇核对</sub>
</td>
</tr>
</table>

<p align="center">
  <a href="docs/poster-layouts.md">查看全部 13 款精选模板说明</a> ·
  <a href="assets/samples/README.md">咖啡样例摄影与授权</a> ·
  <a href="docs/xhs_tutorial.md">辅助填写与异常处理</a>
</p>

---

## 📦 桌面版下载与免安装方式

- **免安装即刻体验（推荐先试）**：直接打开 [在线排版试用页](https://xhs.koudaimao.top/) 免登录生成 `1080 × 1440` 图文，或在 AI 客户端接入下方 [在线 MCP 渲染](#-在线-mcp-接入)。
- **体验最新 rc.3 完整功能 / 避免系统未签名拦截**：推荐直接 [从源码运行](#️-从源码运行--本机-web)（Windows / macOS 两步脚本即可启动，无需关闭系统安全策略）。
- **预编译桌面包说明**：下方公开安装包为已发布的 **v2.0.0-rc.2**（仍含旧版发布功能）；本文档截图与“一稿三发 / 摄影封面 / 历史草稿归档”对应 **rc.3 候选版源码**。详见 [rc.3 版本差异](docs/releases/v2.0.0-rc.3.md) · [全部版本](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases)。

| 操作系统 | 架构 / 格式 | 下载链接（v2.0.0-rc.2） |
| --- | --- | --- |
| **Windows** | x64 · `.zip` | [下载 Windows 版](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/v2.0.0-rc.2/XHS-AI-Publisher-windows-x64.zip) |
| **macOS** | Apple Silicon (M 系列) · `.tar.gz` | [下载 macOS ARM64 版](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/v2.0.0-rc.2/XHS-AI-Publisher-macos-arm64.tar.gz) |
| **macOS** | Intel · `.tar.gz` | [下载 macOS Intel 版](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/v2.0.0-rc.2/XHS-AI-Publisher-macos-x64.tar.gz) |
| **Linux** | x64 · `.tar.gz` | [下载 Linux 版](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/v2.0.0-rc.2/XHS-AI-Publisher-linux-x64.tar.gz) |

> 升级前请退出旧程序并备份 `~/.xhs_system/`（或 `XHS_DATA_DIR`）。若 macOS 拦截旧版未公证的安装包，请使用源码或在线试用。Windows 若被 Smart App Control 或代码完整性策略拦截，请保留系统防护，双击源码包里的 `install.bat`，再运行 `启动程序.bat`，不要下载来路不明的替代文件。

---

## ⚡ 在线 MCP 接入

不想装桌面端，或想让 **Claude Code / Codex / OpenClaw** 等 AI 客户端直接把核对好的文案排成 `1080 × 1440` 中文小红书图文 PNG，可以直接接入在线海报 MCP（无需配置模型密钥，直接匿名体验）：

```json
{
  "mcpServers": {
    "xhs-online": {
      "type": "http",
      "url": "https://api.xhs.otterview.ai/xhs/mcp"
    }
  }
}
```

接入后可直接对助手说：*“先查看可用的海报样式，再把这段文字排成一组图文，保留原文并给我图片下载链接。”*  
完整参数说明与限制见 [在线 MCP 使用手册](https://xhs.koudaimao.top/guide#web-mcp)，也可以直接打开 [在线排版试用页](https://xhs.koudaimao.top/) 免登录体验。

---

## 🚀 3 分钟开始使用

### 1. 写笔记、排版与导出（完全离线）

1. 打开「写笔记」，点「咖啡样例」试一试，或直接输入自己的标题与正文。
2. 拖入照片（最多 9 张），在下方挑选 5 款摄影封面之一，或点「全部模板」进入 13 款模板库。
3. 点「更新排版」在右侧翻页检查，切到「笔记效果」预览成稿并做发布前自查。
4. 点「导出笔记」保存到本地文件夹（含 `笔记.txt`、`01_封面.png` 与后续正文图），也可点右上角「发布到 → 小红书」进行桌面辅助填写。

### 2. 公众号一稿三发（小红书 / 知乎 / X）

- 在空白笔记页贴入自己的公众号公开文章链接，按回车或点「一稿三发」（已有笔记时可在「导入素材」或「发布到 → 一稿三发」中进入，不覆盖当前草稿）。
- **小红书**：优先摘取带结果的段落，识别到成对测试数据与图表时生成两张竖版卡；点「打开小红书」确认账号后上传图文，最后由你点击发布。
- **知乎**：整理段落并保留图表与署名，支持在独立浏览器辅助填写正文，或导出带表格和图片引用的 Markdown。
- **X**：默认准备带原文链接的短帖，支持网址预填、手动复制、改用全文以及复制配图。
- 在网页发布后回到助手点「我已发布，关闭网页并继续」，即可标记进度并切换到下一稿；关闭前可通过「更多 → 导出三份」保存全部改稿与配图。

### 3. 让千问帮你改一版（可选）

已经写好文案？直接离线排版就行。需要 AI 帮忙起稿或润色时，可以使用已有模型，也可以[开通阿里云百炼（推荐链接）](https://www.aliyun.com/product/bailian?source=5176.29345612&userCode=arsbu2yd)。

1. 在百炼控制台选择北京地域，[创建自己的 API Key](https://help.aliyun.com/zh/model-studio/get-api-key)。
2. 打开桌面版「设置 → 模型配置」，选择「阿里云（通义千问）」。默认模型是 `qwen-plus`。其他地域请使用匹配的端点。
3. 在本机填写密钥并点「保存配置」。用一小段素材试写，查看[配置截图](docs/assets/bailian-rc3.png)。

通过推荐链接开通服务，项目可能获得推广返佣。模型调用费用和额度以阿里云为准。密钥只在本机填写，写稿素材会发送给所选模型服务。

<details>
<summary><strong>查看桌面辅助填写、AI 模型配置与提醒说明</strong></summary>

#### 桌面辅助填写（实验功能）
- 点右上角「发布到 → 小红书 · 上传图文 → 打开创作中心」，在可见的独立浏览器里登录并打开空白的「上传图文」页；确认账号后回到助手点「已确认账号，上传并填写」，最后由你在网页核对并点击发布。[登录选项](docs/assets/desktop-login-rc3.png) · [确认上传](docs/assets/desktop-fill-confirm-rc3.png)
- 个人电脑可勾选「记住登录状态」复用独立浏览器配置，随时可在「设置 → 浏览器 → 清除小红书登录」删除；共用电脑请保持默认的临时窗口。
- 需本机已安装 Chrome、Edge 或匹配的 Playwright Chromium。网页改版或平台验证可能导致填写中断，辅助填写仍有账号风险。

#### 按需配置 AI 模型
- 入口：「设置 → 模型配置」，也可复制 `.env.example` 为 `.env` 填写 `XHS_LLM_BASE_URL`、`XHS_LLM_MODEL`、`XHS_LLM_API_KEY`（请勿将真实密钥提交到仓库）。
- 默认开启中文润色会多调用一次模型（校验未通过可能重试一次），赶时间可在设置中关闭「生成后再润色一次」。

#### 提醒与热点草稿（合规边界）
- 点编辑器上方时钟图标可设置一次性提醒，或到点按选定话题生成一份本地草稿（程序需保持运行，休眠期间不会提醒）。
- **rc.3 不代登录、不无人值守发帖、不自动互动**，也不导入常用 Chrome 登录态。请自行核对事实、图片授权与平台 AI 内容声明；工具无法保证审核通过或账号不受限制。[迁移与账号限制说明](docs/xhs_tutorial.md)

</details>

---

## 🛠️ 从源码运行 & 本机 Web

推荐使用 **64 位 Python 3.10–3.12**（推荐 3.11 或 3.12；纯写稿与排版无需先安装 Chromium）：

| 系统 | 安装依赖 | 启动程序 |
| --- | --- | --- |
| **Windows** | `install.bat` | `启动程序.bat` |
| **macOS / Linux** | `bash install.sh` | `bash 启动程序.sh` |

也可以在虚拟环境中手动运行：

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

<details>
<summary><strong>本机 Web 草稿服务（Docker）与数据目录说明</strong></summary>

- **默认数据目录**：`~/.xhs_system`（可通过 `XHS_DATA_DIR` 指定），含当前工作草稿 `editor/`、历史快照 `editor/history/`、设置 `settings.json` 与提醒任务 `schedule_tasks.json`。编辑器实时自动保存当前草稿，并在新建、导入文章、生成替换或切换咖啡样例前自动归档最近 15 篇历史草稿（点击工具栏文件图标即可一键恢复）；长期定稿仍建议点击「导出笔记」单独保存。
- **本机 Web 服务**：独立草稿服务，运行 `docker compose up -d --build` 后访问 `http://127.0.0.1:8000`。通过反向代理或隧道访问时，必须设置 `XHS_WEB_API_TOKEN` 并使用 HTTPS 与 `Authorization: Bearer <token>`。rc.3 中旧登录、登出、发布与浏览器会话接口均已停用并返回 HTTP 410。

</details>

---

## 🤝 反馈、贡献与验证

- 遇到问题请在 [Issues](https://github.com/BetaStreetOmnis/xhs_ai_publisher/issues) 写明操作系统、版本号、复现步骤和期望结果；截图请遮挡账号、密钥与私人草稿。
- 提交 PR 前请先运行离线测试与冒烟检查：

```bash
python scripts/test_release.py
python main.py --smoke-test
```

[构建与打包说明](docs/release-build.md) · [生成质量检查记录](docs/generation-quality-audit-20261011.md) · [Apache 2.0 许可证](LICENSE)

---

## 💬 社区与定制支持

<div align="center">

<p>欢迎交流使用经验与模板创意。<br/>如需 <strong>环境安装排障、品牌专属图文模板定制、或私有内容工作流部署</strong>，可通过下方表单或公众号留言联系。</p>

[反馈问题](https://github.com/BetaStreetOmnis/xhs_ai_publisher/issues/new/choose) · [咨询模板定制与部署](https://github.com/BetaStreetOmnis/xhs_ai_publisher/issues/new?template=commercial_custom.yml)

<table>
<tr>
<td align="center" width="200">
  <img src="images/mp_qr.jpg" width="150" alt="公众号二维码" /><br/>
  <strong>公众号</strong><br/>
  <sub>获取更新与定制联系</sub>
</td>
</tr>
</table>

<br/>

<a href="https://star-history.com/#BetaStreetOmnis/xhs_ai_publisher&Date">
  <img src="https://api.star-history.com/svg?repos=BetaStreetOmnis/xhs_ai_publisher&type=Date" alt="Star History Chart" width="680" />
</a>

<br/><br/>

<sub>如果这个项目帮到了你，欢迎点一颗 ⭐ Star 支持持续维护</sub>

</div>
