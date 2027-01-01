<p align="center">
  <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/sticker-hero-en.jpg">
    <picture>
      <source media="(max-width: 600px)" srcset="docs/assets/sticker-hero-en-mobile.jpg">
      <img src="docs/assets/sticker-hero-en.jpg" alt="Little Monk · AI Post Studio. What will you write today? Your cat, breakfast, or last night’s read." width="880">
    </picture>
  </a>
</p>

<p align="center">
  <a href="https://xhs.koudaimao.top/template"><strong>Try online</strong></a> · <a href="#three">Three drafts</a> · <a href="https://xhs.koudaimao.top/guide">Guide</a> · <a href="readme.md">中文</a>
</p>

**Little Monk** is an open-source desktop editor. Write once, then tailor a Xiaohongshu photo post, a Zhihu article and a short post for X. Edit and export each draft separately, then review and publish it on the platform.

[Download for Windows or Mac](#download) · No Python setup needed. Layout and export work offline.

## <img src="docs/assets/sticker-01.svg" width="32" alt=""> Desktop rc.4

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

<p align="center"><sub>Edit on the left and preview each page on the right.</sub></p>

<a name="three"></a>

### One story, three drafts

Open 发布到 → 一稿三发. Keep both photos on Xiaohongshu, add the story behind the shot on Zhihu and save just the punchline for X. Choose 更多 → 导出三份 to save each version separately.

**Posting to X (Twitter)** — 填入 X opens the composer and prefills only the current post’s text. Use 更多 → 复制配图 to copy the first selected image and paste it yourself. Publish each part on X before clicking 下一条 for the next one. The app does not post threads automatically or schedule posts.

If you’d like to use Little Monk for your next post, click **Star** to keep it in your GitHub Stars.

<details>
<summary>Draft recovery and publishing checks</summary>

### Templates and draft history

If you don’t have a photo handy, try 写笔记 → 咖啡样例. [Browse the templates](docs/poster-layouts.md)

Reopen the app to pick up where you left off. The editor saves a copy before you start a note, replace the text with a generated draft or load a sample. The file icon opens the last 15 drafts. Export anything you want to keep longer.

The default [data folder](docs/runtime-config.md) is `~/.xhs_system/`. The current draft lives in `editor/` and older drafts in `editor/history/`. When moving computers, back up your settings (`settings.json`) and reminders (`schedule_tasks.json`) too.

### Before publishing

In the [three-draft editor](https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/three-drafts-rc3.png), turn comparison tables into portrait graphics for Xiaohongshu or export Markdown with charts for Zhihu.

The desktop app can [upload images and fill in the text](docs/xhs_tutorial.md) in a separate browser window. Your regular Chrome session stays separate. Sign in, check the account, and review facts, image rights and AI disclosures before you click Publish. Site changes or verification prompts can interrupt filling. Platform rules still apply. [Sign-in options](https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/desktop-login-rc3.png) · [Confirm upload](https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/desktop-fill-confirm-rc3.png)

The clock sets a one-time reminder or creates a local draft from a trending topic at the time you choose. Keep the app running and the computer awake. rc.4 leaves posting and interactions to you.

[Review and publish](docs/xhs_tutorial.md) · [Watch the built-in coffee sample export](https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/desktop-coffee-export.gif)

</details>

<a name="download"></a>

## <img src="docs/assets/sticker-04.svg" width="32" alt=""> Get started

The rc.4 preview includes Python. On a Mac, check **Apple menu → About This Mac** for your chip or processor.

| System | Download | Install |
| --- | --- | --- |
| Windows x64 | [EXE](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/preview-v2.0.0-rc.4/Little-Monk-2.0.0-rc.4-windows-x64-setup.exe) | Run the installer and open 小和尚 from Start. |
| Mac · Apple silicon | [DMG](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/preview-v2.0.0-rc.4/Little-Monk-2.0.0-rc.4-macos-arm64.dmg) | Drag 小和尚 to Applications. |
| Mac · Intel | [DMG](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/preview-v2.0.0-rc.4/Little-Monk-2.0.0-rc.4-macos-x64.dmg) | Drag 小和尚 to Applications. |
| Linux x64 | [tar.gz](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/preview-v2.0.0-rc.4/XHS-AI-Publisher-linux-x64.tar.gz) | Extract and run `./XHS-AI-Publisher`. |

The Windows installer is unsigned and the Mac apps are not notarized by Apple. If your system blocks the app, keep its protections enabled and try the [web editor](https://xhs.koudaimao.top/template).

[Checksums](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/preview-v2.0.0-rc.4/SHA256SUMS-rc.4.txt) · [Release notes](docs/releases/v2.0.0-rc.4.md) · [All releases](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases) · [Templates](docs/poster-layouts.md)

<details>
<summary>Install or upgrade</summary>

### Before upgrading

rc.2 still uses the older publishing workflow. Stop any old tasks, quit the app and back up `~/.xhs_system/` or the folder specified by `XHS_DATA_DIR` before upgrading.

### Optional source setup

For the [source ZIP](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/preview-v2.0.0-rc.4/Little-Monk-rc.4-source.zip), install [64-bit Python 3.10–3.12](https://www.python.org/downloads/) and extract the archive. Open `Start.bat` on Windows or `Start.command` on Mac. The first launch downloads dependencies.

If you have several Python versions, use your preferred supported interpreter to run `scripts/start_desktop.py`. On Linux you can also run `sh Start.command`.

If you prefer to set up a virtual environment yourself, run these commands. On Windows, replace the second line with `venv\Scripts\activate`.

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python main.py
```

</details>

## <img src="docs/assets/sticker-05.svg" width="32" alt=""> AI editing and online layout

Paste a draft under [导入素材](https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/source-rc4.png) or start with [one of five outlines](docs/outlines.md). Choose 排版原文 for local layout. AI 写稿 lets you choose a model if you have yet to set one up.

To try Qwen, open [Alibaba Cloud Model Studio](https://xhs.koudaimao.top/bailian#readme-en). Our site counts opens of this referral link. We may earn a commission on eligible purchases. Alibaba Cloud sets the rates and quotas.

<details>
<summary>AI model settings</summary>

Under 设置 → 模型配置, choose Claude, Kimi, GLM, Ollama or an OpenAI-compatible endpoint. The example below uses Qwen.

### Edit with Qwen

Choose AI 写稿 and select 阿里云（通义千问）. [Create a Beijing-region API key](https://help.aliyun.com/zh/model-studio/get-api-key) and enter it in the desktop app. The preset uses `qwen-plus`. Select 保存并返回 to return to your draft. Only the next click on AI 写稿 sends the text. [See the setup screen](https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/bailian-rc4.png)

AI writing sends your material to the provider you select. The default [Chinese editing pass](docs/chinese-writing.md) makes an extra request and may retry once if validation fails. To skip it, turn off 生成后再润色一次.

In the full repository, copy `.env.example` to `.env` and set `XHS_LLM_BASE_URL`, `XHS_LLM_MODEL` and `XHS_LLM_API_KEY`. Keep real keys out of Git.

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
  <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/images/wechat_qr.jpg"><img src="images/wechat_qr.jpg" width="30%" alt="WeChat" /></a> &nbsp; &nbsp; <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/images/mp_qr.jpg"><img src="images/mp_qr.jpg" width="30%" alt="Project updates" /></a>
  <br><sub>WeChat　·　Project updates</sub>
</p>

<p align="center">
  <a href="https://github.com/BetaStreetOmnis/xhs_ai_publisher/issues/new/choose">Report an issue</a> · <a href="https://xhs.koudaimao.top/outlines">Free outlines</a> · <a href="LICENSE">Apache 2.0</a>
</p>
