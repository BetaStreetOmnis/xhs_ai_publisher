<p align="center">
  <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/sticker-hero-en.jpg">
    <picture>
      <source media="(max-width: 600px)" srcset="docs/assets/sticker-hero-en-mobile.jpg">
      <img src="docs/assets/sticker-hero-en.jpg" alt="Little Monk · AI Post Studio. What will you write today? Your cat, breakfast, or last night’s read." width="880">
    </picture>
  </a>
</p>

<p align="center">
  <a href="https://xhs.koudaimao.top/template"><strong>Try online</strong></a> · <a href="#download">Desktop</a> · <a href="https://xhs.koudaimao.top/guide">Guide</a> · <a href="readme.md">中文</a>
</p>

**Little Monk** is an open-source desktop editor for Xiaohongshu. Write a post, add photos and export the finished pages offline.

## <img src="docs/assets/sticker-01.svg" width="32" alt=""> Desktop rc.3

<p align="center">
  <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/sticker-cards-en.png">
    <picture>
      <source media="(max-width: 600px)" srcset="docs/assets/sticker-cards-en-mobile.png">
      <img src="docs/assets/sticker-cards-en.png" alt="Photo layouts. 5 photo covers, 13 templates and up to 9 photos per post. Draft history. Auto-save as you type. Restore your last 15 drafts. Three drafts. Edit and export for Xiaohongshu, Zhihu and X. AI editing. Use your own model. Chinese polishing is optional. Reminders. Set a reminder or schedule a draft on a trending topic. Form filling. Upload photos and text, then review and publish on the site." width="880">
    </picture>
  </a>
</p>

## <img src="docs/assets/sticker-02.svg" width="32" alt=""> Bedside reading

> I keep three books by my bed. Short stories, so I can finish one before I fall asleep. Poems, so I can start on any page. And an atlas for nights when I don’t feel like reading.

<p align="center">
  <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/books-cover-rc3.png"><img src="docs/assets/books-cover-rc3.png" alt="Bedside reading cover" width="47%" /></a> &nbsp; <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/books-body-rc3.png"><img src="docs/assets/books-body-rc3.png" alt="Bedside reading text" width="47%" /></a>
</p>

<p align="center">
  <a href="docs/assets/books-note-rc3.txt">Original Chinese text</a> · <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/books.jpg">Download photo</a> · <a href="assets/samples/README.md">Photo credits</a>
</p>

### Another photo · Monday with the cat

> At nine sharp, he reports for work.<br>
> He watches me type three lines and yawns.<br>
> That’s it for today’s supervision.

<p align="center">
  <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/cat-cover-rc3.png"><img src="docs/assets/cat-cover-rc3.png" alt="Cover" width="47%" /></a> &nbsp; <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/cat-body-rc3.png"><img src="docs/assets/cat-body-rc3.png" alt="Page two" width="47%" /></a>
</p>

<p align="center">
  <a href="docs/assets/cat-note-rc3.txt">Original Chinese text</a> · <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/cat.jpg">Download photo</a> · <a href="assets/samples/README.md">Photo credits</a>
</p>

## <img src="docs/assets/sticker-03.svg" width="32" alt=""> Your first post in three minutes

1. Open 写笔记, paste the original Chinese cat story above and drag in the photo.
2. Choose Orange Journal (橙色手账) under 全部模板. Click 更新排版 and check page two.
3. Click 导出笔记. You’ll find two 1080 × 1440 images and `笔记.txt` in one folder. Longer posts flow onto extra pages automatically.

[![Little Monk desktop editor with the cat story on the left and its cover on the right](docs/assets/editor-rc3.png)](https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/editor-rc3.png)

<p align="center"><sub>Desktop rc.3 · Edit on the left and preview each page on the right.</sub></p>

### Three drafts, separate approvals

Open 发布到 → 一稿三发. Keep both photos on Xiaohongshu, add the story behind the shot on Zhihu and save just the punchline for X. Choose 更多 → 导出三份 to save each version separately.

**Posting to X (Twitter)** — 填入 X opens the composer and prefills only the current post’s text. Use 更多 → 复制配图 to copy the first selected image and paste it yourself. Publish each part on X before clicking 下一条 for the next one. The app does not post threads automatically or schedule posts.

<details>
<summary>Draft recovery and publishing checks</summary>

### Templates and draft history

If you don’t have a photo handy, try 写笔记 → 咖啡样例. [Browse the templates](docs/poster-layouts.md)

Reopen the app to pick up where you left off. The editor saves a copy before you start a note, replace the text with a generated draft or load a sample. The file icon opens the last 15 drafts. Export anything you want to keep longer.

The default [data folder](docs/runtime-config.md) is `~/.xhs_system/`. The current draft lives in `editor/` and older drafts in `editor/history/`. When moving computers, back up your settings (`settings.json`) and reminders (`schedule_tasks.json`) too.

### Before publishing

In the [three-draft editor](https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/three-drafts-rc3.png), turn comparison tables into portrait graphics for Xiaohongshu or export Markdown with charts for Zhihu.

The desktop app can [upload images and fill in the text](docs/xhs_tutorial.md) in a separate browser window. Your regular Chrome session stays separate. Sign in, check the account, and review facts, image rights and AI disclosures before you click Publish. Site changes or verification prompts can interrupt filling. Platform rules still apply. [Sign-in options](https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/desktop-login-rc3.png) · [Confirm upload](https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/desktop-fill-confirm-rc3.png)

The clock sets a one-time reminder or creates a local draft from a trending topic at the time you choose. Keep the app running and the computer awake. rc.3 leaves posting and interactions to you.

[Review and publish](docs/xhs_tutorial.md) · [Watch the built-in coffee sample export](https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/desktop-coffee-export.gif)

</details>

<a name="download"></a>

## <img src="docs/assets/sticker-04.svg" width="32" alt=""> Get started

**[Download rc.3 source ZIP](https://github.com/BetaStreetOmnis/xhs_ai_publisher/archive/refs/tags/source-v2.0.0-rc.3.zip)** · [Release notes](docs/releases/v2.0.0-rc.3.md)

The screenshots show rc.3. The [rc.2 packages](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/tag/v2.0.0-rc.2) below support layout and export but lack photo covers and the three-draft editor.

| System | Download rc.2 |
| --- | --- |
| Windows | [x64](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/v2.0.0-rc.2/XHS-AI-Publisher-windows-x64.zip) |
| macOS | [Apple silicon](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/v2.0.0-rc.2/XHS-AI-Publisher-macos-arm64.tar.gz) · [Intel](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/v2.0.0-rc.2/XHS-AI-Publisher-macos-x64.tar.gz) |
| Linux | [x64](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/v2.0.0-rc.2/XHS-AI-Publisher-linux-x64.tar.gz) |

[All releases](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases) · [Try online](https://xhs.koudaimao.top/template) · [Templates](docs/poster-layouts.md)

<details>
<summary>Install or upgrade</summary>

### Before upgrading

rc.2 still uses the older publishing workflow. Stop any old tasks, quit the app and back up `~/.xhs_system/` or the folder specified by `XHS_DATA_DIR` before upgrading.

If Windows Smart App Control or a code integrity policy blocks the package, or macOS blocks an unnotarized build, keep OS protections on. Run from source or [use the web editor](https://xhs.koudaimao.top/).

### Run rc.3 from source

Use 64-bit Python 3.10 to 3.12. You can write, lay out pages and export offline without signing in or setting up a model.

- On Windows, run `install.bat`, then `启动程序.bat`.
- On macOS or Linux, run `bash install.sh`, then `bash 启动程序.sh` from the project directory.

If you prefer to set up a virtual environment yourself, run these commands. On Windows, replace the second line with `venv\Scripts\activate`.

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python main.py
```

</details>

## <img src="docs/assets/sticker-05.svg" width="32" alt=""> AI editing and online layout

Offline layout needs no key. To edit with AI, choose a model under 设置 → 模型配置. To create images in Codex, Claude Code or OpenClaw, connect to the hosted MCP server. It receives your text, so keep private material out of requests.

To try Qwen, sign up for [Alibaba Cloud Model Studio](https://www.aliyun.com/product/bailian?source=5176.29345612&userCode=arsbu2yd). This is a referral link. The project may earn a commission. Alibaba Cloud sets rates and quotas.

<details>
<summary>AI model settings</summary>

Under 设置 → 模型配置, choose Claude, Kimi, GLM, Ollama or an OpenAI-compatible endpoint. The example below uses Qwen.

### Edit with Qwen

[Create an API key](https://help.aliyun.com/zh/model-studio/get-api-key) in the Beijing region. Under 设置 → 模型配置, select 阿里云（通义千问）. The default model is `qwen-plus`. Enter the key on your computer and click 保存配置. For other regions, use the matching endpoint. [Settings screenshot](https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/bailian-rc3.png)

AI writing sends your material to the provider you select. The default [Chinese editing pass](docs/chinese-writing.md) makes an extra request and may retry once if validation fails. To skip it, turn off 生成后再润色一次.

To configure a provider manually, copy `.env.example` to `.env` and set `XHS_LLM_BASE_URL`, `XHS_LLM_MODEL` and `XHS_LLM_API_KEY`. Keep real keys out of Git.

</details>

<details>
<summary>Hosted MCP server</summary>

Claude Code, Codex and OpenClaw can use this service to turn text into 1080 × 1440 PNGs without the desktop app or a model key. Keep private material out of requests to the hosted service.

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

Ask for the available templates first. Once you've chosen one, send your text and ask the client to keep the wording and return download links. [Parameters and limits](https://xhs.koudaimao.top/guide#web-mcp)

</details>

<details>
<summary>Local server and development</summary>

You can skip the web server if you only use the desktop app.

Run `docker compose up -d --build` and open `http://127.0.0.1:8000`. For proxy or tunnel access, set `XHS_WEB_API_TOKEN`, use HTTPS and send `Authorization: Bearer <token>`. Legacy login, logout, publishing and browser-session endpoints return HTTP 410.

### Contributing

Run `python scripts/test_release.py` and `python main.py --smoke-test` before submitting a change. If you report a bug, include your OS, version and reproduction steps. Redact accounts, keys and private drafts.

[Build guide](docs/release-build.md) · [Quality checks](docs/generation-quality-audit-20261011.md) · [Photo credit](assets/samples/README.md) · [Star history](https://star-history.com/#BetaStreetOmnis/xhs_ai_publisher&Date)

</details>

## <img src="docs/assets/sticker-06.svg" width="32" alt=""> Get in touch

<p align="center">
  <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/images/wechat_qr.jpg"><img src="docs/assets/wechat-en.png" width="47%" alt="WeChat · Help and templates" /></a> &nbsp; <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/images/mp_qr.jpg"><img src="docs/assets/official-en.png" width="47%" alt="Official account · Updates and tips" /></a>
</p>

<p align="center">
  <a href="https://github.com/BetaStreetOmnis/xhs_ai_publisher/issues/new/choose">Report an issue</a> · <a href="https://github.com/BetaStreetOmnis/xhs_ai_publisher/issues/new?template=commercial_custom.yml">Custom templates</a> · <a href="LICENSE">Apache 2.0</a>
</p>
