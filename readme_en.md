<div align="center">

<img src="docs/assets/logo.svg" alt="Xiaohongshu AI Publisher Logo" width="76" height="76" />

<h1>Xiaohongshu AI Publisher</h1>

<p><strong>One WeChat article, three editable drafts. Export Xiaohongshu cards, Zhihu Markdown and a short post for X.</strong></p>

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
  <a href="#-desktop-downloads">Desktop Downloads</a> ·
  <a href="https://xhs.koudaimao.top/">Online Cover Studio</a> ·
  <a href="#-hosted-mcp-server">Hosted MCP</a> ·
  <a href="https://xhs.koudaimao.top/guide">Website Guide</a> ·
  <a href="#-community--custom-support">Support</a> ·
  <a href="readme.md">简体中文</a>
</p>

<br/>

<img src="docs/assets/editor-rc3.png" alt="The rc.3 desktop editor with the coffee sample and live cover preview" width="900" />

<p><sub>Shown above: the <strong>rc.3 source candidate</strong> — edit copy and photos on the left, preview and export pages locally on the right.</sub></p>

</div>

---

## ✨ Key Capabilities

<table>
<tr>
<td width="50%" valign="top">

### 🎨 Offline Editorial & Photo Layouts
- **Works locally out of the box**: Write, lay out and export covers and numbered body pages with no model key or account sign-in
- **5 photo layouts + 13 curated templates**: Editorial, magazine, minimal and card layouts built for Xiaohongshu aspect ratios
- **Multi-image & auto-pagination**: Drop up to 9 photos, reorder freely and export text + numbered PNGs in one click
- **Auto-saved draft & 15-snapshot history**: Edits save locally in real time, and up to 15 recent drafts are auto-archived before creating a new note, importing, generating or loading the coffee sample — restorable in one click from the toolbar

</td>
<td width="50%" valign="top">

### 🔀 One Article, Three Platforms
- **Local WeChat adaptation**: Paste a public WeChat article link to prepare independent drafts for **Xiaohongshu, Zhihu and X** locally
- **Result cards & captions**: Extracts captions, tables, count/metric benchmarks and comparison charts without calling your writing model
- **Manual tracking**: Review images, export all three drafts or fill each site one by one while keeping your main draft intact

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🤖 Optional AI Writing & Editing
- **Bring your own model**: Works with OpenAI-compatible APIs, Claude, Kimi, GLM and Ollama; keys are encrypted locally
- **Chinese editing pass**: Optional second pass to clean up stiff phrasing; toggleable in settings ([details](docs/chinese-writing.md))
- **Trends & local reminders**: Browse cached trends and schedule one-time reminders or single local topic drafts

</td>
<td width="50%" valign="top">

### 🌐 Assisted Form Fill & Hosted MCP
- **Human-in-the-loop**: Desktop form assistance uploads images and fills fields in a visible browser; only you click Publish
- **Isolated browser profile**: Never imports your everyday Chrome session; saved login can be cleared anytime in Settings
- **Hosted MCP rendering**: Connect Claude Code, Codex or other HTTP MCP clients to render 1080 × 1440 PNG poster sets directly

</td>
</tr>
</table>

---

## 🖼️ Output & UI Showcase

<table>
<tr>
<td align="center" width="33%">
  <img src="docs/assets/coffee-cover-rc3.png" alt="Rendered photo cover example" width="260" /><br/>
  <sub><strong>Photo Cover</strong> (offline export)</sub>
</td>
<td align="center" width="33%">
  <img src="docs/assets/coffee-body-rc3.png" alt="Rendered body page example" width="260" /><br/>
  <sub><strong>Body Page</strong> (auto layout)</sub>
</td>
<td align="center" width="33%">
  <img src="docs/assets/desktop-coffee-export.gif" alt="Desktop editing and export workflow" width="260" /><br/>
  <sub><strong>Edit & Export Flow</strong></sub>
</td>
</tr>
</table>

<table>
<tr>
<td align="center" width="50%">
  <img src="docs/assets/quick-share-rc3.png" alt="Paste a WeChat article link to open three-platform adaptation" width="420" /><br/>
  <sub><strong>Paste a WeChat link</strong> on an empty draft to open 一稿三发</sub>
</td>
<td align="center" width="50%">
  <img src="docs/assets/three-drafts-rc3.png" alt="Independent drafts for Xiaohongshu, Zhihu and X" width="420" /><br/>
  <sub><strong>Independent drafts</strong> for Xiaohongshu, Zhihu and X</sub>
</td>
</tr>
</table>

<p align="center">
  <a href="docs/poster-layouts.md">Template guide (13 layouts)</a> ·
  <a href="assets/samples/README.md">Photo credit & license</a> ·
  <a href="docs/xhs_tutorial.md">Form assistance & troubleshooting</a>
</p>

---

## 📦 Desktop Downloads

- **Zero-install options (try first)**: Render `1080 × 1440` poster sets in your browser via the [Online Cover Studio](https://xhs.koudaimao.top/), or connect Claude Code / Codex to the [Hosted MCP Server](#-hosted-mcp-server) below.
- **Full rc.3 features / unsigned binary fallback**: To use the latest rc.3 workflows immediately — or if Windows Code Integrity / macOS Gatekeeper blocks unsigned binaries — [run directly from source](#️-run-from-source--local-web-service) in two commands without lowering OS security settings.
- **Release status**: The packages below are the published **v2.0.0-rc.2** preview builds (which still include older publishing features). The screenshots and rc.3 workflows on this page describe the **rc.3 source candidate**. See [Changes in rc.3](docs/releases/v2.0.0-rc.3.md) · [All releases](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases).

| OS | Architecture / Archive | Download (v2.0.0-rc.2) |
| --- | --- | --- |
| **Windows** | x64 · `.zip` | [Download Windows x64](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/v2.0.0-rc.2/XHS-AI-Publisher-windows-x64.zip) |
| **macOS** | Apple silicon · `.tar.gz` | [Download macOS arm64](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/v2.0.0-rc.2/XHS-AI-Publisher-macos-arm64.tar.gz) |
| **macOS** | Intel · `.tar.gz` | [Download macOS x64](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/v2.0.0-rc.2/XHS-AI-Publisher-macos-x64.tar.gz) |
| **Linux** | x64 · `.tar.gz` | [Download Linux x64](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/v2.0.0-rc.2/XHS-AI-Publisher-linux-x64.tar.gz) |

> Quit older builds and back up `~/.xhs_system/` (or `XHS_DATA_DIR`) before upgrading. If macOS blocks an older package, use the source or web editor. If Windows Smart App Control or code integrity blocks the unsigned executable, keep system protection enabled, run `install.bat`, then `启动程序.bat` from the source package. Do not download replacement files from unknown sources.

---

## ⚡ Hosted MCP Server

Connect an HTTP MCP client (such as Claude Code or Codex) to render your prepared text into `1080 × 1440` PNG poster sets without installing the desktop app or configuring a model key:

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

See the [MCP handbook](https://xhs.koudaimao.top/guide#web-mcp) for tool schemas and quota limits, or try manual layout without sign-in in the [Online cover studio](https://xhs.koudaimao.top/).

---

## 🚀 Quick Start

### 1. Write, lay out and export locally
1. Open **写笔记**, try **咖啡样例** or enter your own title and body text.
2. Drop up to 9 photos and pick one of the 5 photo covers (or open **全部模板** for the 13 curated templates).
3. Click **更新排版** to preview pages, switch to **笔记效果** for the local pre-publish checklist, then click **导出笔记** or **发布到 → 小红书**.

### 2. Share a WeChat article on three platforms
- Paste your public WeChat article link on an empty editor and press Enter (or open **发布到 → 一稿三发** from an existing note).
- **Xiaohongshu**: Favors result paragraphs and builds portrait cards when matching test data and charts are present.
- **Zhihu**: Preserves structure, tables and image captions; supports assisted web filling or Markdown export.
- **X**: Prepares a short post with the source link, plus manual copy, full-text split and image copy actions.
- After publishing manually on each site, mark progress in the dialog or export all three drafts with **更多 → 导出三份**.

### 3. Optional editing with Qwen

Layout and export work offline. For AI writing, use your existing provider or [open Alibaba Cloud Model Studio via the referral link](https://www.aliyun.com/product/bailian?source=5176.29345612&userCode=arsbu2yd). [Create a Beijing API key](https://help.aliyun.com/zh/model-studio/get-api-key). In **设置 → 模型配置**, choose **阿里云（通义千问）**, keep `qwen-plus`, enter the key locally and save. [View the settings screen](docs/assets/bailian-rc3.png).

The project may receive a referral commission. Alibaba Cloud sets prices and quotas. AI writing sends the material you use to your selected provider.

<details>
<summary><strong>Form assistance, AI configuration and safety boundaries</strong></summary>

- **Creator form filling (experimental, desktop only)**: Opens a dedicated browser window where you sign in, confirm the account and review the uploaded images, title, caption and topics before clicking Publish yourself. [Login options](docs/assets/desktop-login-rc3.png) · [Confirm upload](docs/assets/desktop-fill-confirm-rc3.png)
- **Optional writing models**: Configure in Settings or copy `.env.example` to `.env` with `XHS_LLM_BASE_URL`, `XHS_LLM_MODEL` and `XHS_LLM_API_KEY`. Keep secrets out of git.
- **Boundaries in rc.3**: Scheduled posting is replaced by local reminders, and trending topics save a single local draft. The app does not import Chrome login state, submit posts unattended or guarantee platform approval.

</details>

---

## 🛠️ Run from Source & Local Web Service

Use **64-bit Python 3.10–3.12** (3.11 or 3.12 recommended; Chromium is not required for writing and layout):

| OS | Install | Start |
| --- | --- | --- |
| **Windows** | `install.bat` | `启动程序.bat` |
| **macOS / Linux** | `bash install.sh` | `bash 启动程序.sh` |

Or run manually in a virtual environment:

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

<details>
<summary><strong>Local Docker web editor and data directory</strong></summary>

- **Data directory**: `~/.xhs_system` (override with `XHS_DATA_DIR`), storing `editor/`, `editor/history/`, `settings.json` and `schedule_tasks.json`. The editor saves your active working draft automatically and archives up to 15 recent snapshots in `editor/history/` before creating a new note, importing an article, generating copy or loading the coffee sample (restorable anytime from the toolbar history icon). Export finished notes you want to archive permanently.
- **Local Web service**: Run `docker compose up -d --build` and open `http://127.0.0.1:8000`. Remote access through a proxy or tunnel requires HTTPS, `XHS_WEB_API_TOKEN` and `Authorization: Bearer <token>`. Retired login, logout, browser session and publishing routes return HTTP 410 in rc.3.

</details>

---

## 🤝 Feedback & Contributions

- [Report an issue](https://github.com/BetaStreetOmnis/xhs_ai_publisher/issues) with your OS, build, reproduction steps and expected result. Redact credentials, account details and private drafts.
- Run offline tests and smoke checks before submitting changes:

```bash
python scripts/test_release.py
python main.py --smoke-test
```

[Build guide](docs/release-build.md) · [Generation quality checks](docs/generation-quality-audit-20261011.md) · [Apache 2.0 license](LICENSE)

---

## 💬 Community & Custom Support

For setup assistance, brand-specific templates or private content workflow integration, reach out via [Issues](https://github.com/BetaStreetOmnis/xhs_ai_publisher/issues) or the WeChat official account in the [Chinese README](readme.md#-社区与定制支持).

<div align="center">

<a href="https://star-history.com/#BetaStreetOmnis/xhs_ai_publisher&Date">
  <img src="https://api.star-history.com/svg?repos=BetaStreetOmnis/xhs_ai_publisher&type=Date" alt="Star History Chart" width="680" />
</a>

</div>
