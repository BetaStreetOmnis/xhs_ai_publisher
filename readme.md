<p align="center">
  <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/sticker-hero-zh.jpg">
    <picture>
      <source media="(max-width: 600px)" srcset="docs/assets/sticker-hero-zh-mobile.jpg">
      <img src="docs/assets/sticker-hero-zh.jpg" alt="小和尚 · AI 图文助手。今天写点啥？猫、早餐，或者昨晚读完的书。" width="880">
    </picture>
  </a>
</p>

<p align="center">
  <a href="https://xhs.koudaimao.top/template"><strong>在线试排</strong></a> · <a href="#download">下载</a> · <a href="https://xhs.koudaimao.top/guide">使用手册</a> · <a href="readme_en.md">English</a>
</p>

**小和尚**是个开源的桌面排版工具。在电脑上写小红书笔记，配图、分页、导出都能离线完成。

## <img src="docs/assets/sticker-01.svg" width="32" alt=""> 桌面版 rc.3

<p align="center">
  <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/sticker-cards-zh.png">
    <picture>
      <source media="(max-width: 600px)" srcset="docs/assets/sticker-cards-zh-mobile.png">
      <img src="docs/assets/sticker-cards-zh.png" alt="摄影排版。5 款摄影封面，13 款模板，最多配 9 张照片。 草稿恢复。自动保存，随时找回最近 15 篇草稿。 一稿三发。小红书、知乎、X，各写一版，分别导出。 AI 改稿。用自己的模型改稿，中文润色可单独关闭。 定时提醒。设个提醒，或到点按热点生成本地草稿。 辅助填写。帮你上传图文，最后由你在网页确认发布。" width="880">
    </picture>
  </a>
</p>

## <img src="docs/assets/sticker-02.svg" width="32" alt=""> 枕边书单

> 枕边只留三本书。一本短篇，睡前读完一个故事。一本诗集，翻到哪页就读哪页。还有一本地图册，留给不想读字的晚上。

<p align="center">
  <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/books-cover-rc3.png"><img src="docs/assets/books-cover-rc3.png" alt="枕边书单封面" width="47%" /></a> &nbsp; <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/books-body-rc3.png"><img src="docs/assets/books-body-rc3.png" alt="枕边书单正文" width="47%" /></a>
</p>

<p align="center">
  <a href="docs/assets/books-note-rc3.txt">复制文案</a> · <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/books.jpg">下载原图</a> · <a href="assets/samples/README.md">照片来源</a>
</p>

### 换张照片 · 猫的周一

> 早上九点，它准时来上班。<br>
> 盯着我敲了三行字，打了个哈欠。<br>
> 今天的监工到此结束。

<p align="center">
  <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/cat-cover-rc3.png"><img src="docs/assets/cat-cover-rc3.png" alt="封面" width="47%" /></a> &nbsp; <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/cat-body-rc3.png"><img src="docs/assets/cat-body-rc3.png" alt="正文" width="47%" /></a>
</p>

<p align="center">
  <a href="docs/assets/cat-note-rc3.txt">复制文案</a> · <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/cat.jpg">下载原图</a> · <a href="assets/samples/README.md">照片来源</a>
</p>

## <img src="docs/assets/sticker-03.svg" width="32" alt=""> 3 分钟上手

1. 打开「写笔记」，填入上面的《猫的周一》，拖入猫的照片。
2. 在「全部模板」里选「橙色手账」，点「更新排版」，翻到第二页看正文。
3. 点「导出笔记」，同一个文件夹里就有两张 1080 × 1440 的图片和 `笔记.txt`。长文会自动分页。

[![小和尚桌面编辑器，左侧编辑《猫的周一》，右侧预览封面](docs/assets/editor-rc3.png)](https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/editor-rc3.png)

<p align="center"><sub>桌面版 rc.3 · 左边改稿，右边翻页看效果</sub></p>

### 一稿三发，分别确认

在「发布到 → 一稿三发」里，可以给小红书留两张图，给知乎补一段拍摄经过，给 X 只留一句“我写了三行，监工就下班了”。选「更多 → 导出三份」可分别保存。

**发到 X（推特）** 时，点「填入 X」只会打开网页并预填当前这条文字。带图时用「更多 → 复制配图」复制首张选图，自己粘贴。长文发完一条再点「下一条」。每条都要你在 X 确认发布，不会自动连发或定时发布。

<details>
<summary>草稿恢复与发布前检查</summary>

### 模板与草稿恢复

手边没有照片，可以先试试「写笔记」里的「咖啡样例」。[查看模板示例](docs/poster-layouts.md)

关掉程序再打开，能接着写上次的草稿。新建笔记、用生成稿替换正文或切换样例时，程序会先留一份旧稿。工具栏的文件图标能找回最近 15 篇。要长期留着的稿子，请单独导出。

默认[数据目录](docs/runtime-config.md)是 `~/.xhs_system/`。当前草稿在 `editor/`，历史稿在 `editor/history/`。换电脑时记得一起备份设置 `settings.json` 和提醒任务 `schedule_tasks.json`。

### 发布前的核对

在[一稿三发](https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/three-drafts-rc3.png)里，小红书稿可以把对比表排成竖图，知乎稿可以导出带图表的 Markdown。

rc.3 可以[帮你上传图片、填写文案](docs/xhs_tutorial.md)。它会另开一个浏览器窗口，不读取你平常用的 Chrome 登录状态。自己登录、确认账号，核对内容、图片授权和 AI 声明后，再到网页上点发布。网站改版或平台验证可能打断填写，账号仍受平台规则约束。[登录选项](https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/desktop-login-rc3.png) · [确认上传](https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/desktop-fill-confirm-rc3.png)

工具栏的时钟可以设一次提醒，也可以到点按热点生成一份本地草稿。程序关掉或电脑休眠时收不到提醒。rc.3 不会定时发帖或自动互动。

[怎么核对和发布](docs/xhs_tutorial.md) · [看内置咖啡样例的导出过程](https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/desktop-coffee-export.gif)

</details>

<a name="download"></a>

## <img src="docs/assets/sticker-04.svg" width="32" alt=""> 下载与版本

**[下载 rc.3 源码 ZIP](https://github.com/BetaStreetOmnis/xhs_ai_publisher/archive/refs/tags/source-v2.0.0-rc.3.zip)** · [版本说明](docs/releases/v2.0.0-rc.3.md)

上图展示的是 rc.3 源码版。下面的 [rc.2 安装包](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/tag/v2.0.0-rc.2)可排版和导出，不含摄影封面和「一稿三发」。

| 系统 | 下载 rc.2 |
| --- | --- |
| Windows | [x64](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/v2.0.0-rc.2/XHS-AI-Publisher-windows-x64.zip) |
| macOS | [Apple 芯片](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/v2.0.0-rc.2/XHS-AI-Publisher-macos-arm64.tar.gz) · [Intel](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/v2.0.0-rc.2/XHS-AI-Publisher-macos-x64.tar.gz) |
| Linux | [x64](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases/download/v2.0.0-rc.2/XHS-AI-Publisher-linux-x64.tar.gz) |

[全部版本](https://github.com/BetaStreetOmnis/xhs_ai_publisher/releases) · [在线试排](https://xhs.koudaimao.top/template) · [模板一览](docs/poster-layouts.md)

<details>
<summary>安装与升级</summary>

### 升级前

rc.2 还带着旧版的发布功能。升级前先停掉旧任务，退出程序，备份 `~/.xhs_system/` 或 `XHS_DATA_DIR` 指定的目录。

如果 Windows 的 Smart App Control 或代码完整性策略拦住了安装包，或 macOS 拒绝打开未公证的应用，请保留系统防护，改用源码或[在线排版](https://xhs.koudaimao.top/)。

### 从源码运行 rc.3

用 64 位 Python 3.10 到 3.12。写笔记、排版和导出都能离线完成，不用登录，也不用配模型。

- Windows 先双击 `install.bat`，装好后双击 `启动程序.bat`。
- macOS 和 Linux 在项目目录依次运行 `bash install.sh` 和 `bash 启动程序.sh`。

也可以自己建虚拟环境。Windows 下把第二行换成 `venv\Scripts\activate`。

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python main.py
```

</details>

## <img src="docs/assets/sticker-05.svg" width="32" alt=""> AI 改稿与在线排版

只做排版不用密钥。要改稿，在「设置 → 模型配置」里选模型。想在 Codex、Claude Code 或 OpenClaw 里直接出图，可以接入在线 MCP。正文会发给在线服务，请勿提交私人资料。

想用千问，可以从[阿里云百炼](https://www.aliyun.com/product/bailian?source=5176.29345612&userCode=arsbu2yd)开通。这是推广链接，项目可能获得返佣。费用和额度以阿里云为准。

<details>
<summary>AI 模型配置</summary>

在「设置 → 模型配置」里可以选 Claude、Kimi、GLM、Ollama 或兼容 OpenAI 的接口。下面以千问为例。

### 用阿里云百炼改稿

在百炼北京地域[创建 API Key](https://help.aliyun.com/zh/model-studio/get-api-key)，打开桌面版的「设置 → 模型配置」，选「阿里云（通义千问）」。模型默认是 `qwen-plus`，填入密钥后点「保存配置」。用其他地域时要换成对应的端点。[配置截图](https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/docs/assets/bailian-rc3.png)

写稿素材会发给你选的模型服务。默认开启的[中文润色](docs/chinese-writing.md)会多调用一次模型，校验没通过时可能再试一次。想省掉这次调用，可以在设置里关闭「生成后再润色一次」。

也可以把 `.env.example` 复制为 `.env`，填入 `XHS_LLM_BASE_URL`、`XHS_LLM_MODEL` 和 `XHS_LLM_API_KEY`。别把密钥提交到仓库。

</details>

<details>
<summary>在线排版（MCP）</summary>

在 Claude Code、Codex 或 OpenClaw 里接入下面的 MCP 服务，就能把文字排成 1080 × 1440 的 PNG。无需安装桌面版或配置模型密钥。文字会发到在线服务，请别提交私人资料。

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

可以先问助手有哪些模板。选好后发去正文，请它保留原文并给出图片下载链接。[参数和限制](https://xhs.koudaimao.top/guide#web-mcp)

</details>

<details>
<summary>本机 Web 服务与开发</summary>

只用桌面版不需要启动 Web 服务。

运行 `docker compose up -d --build` 后打开 `http://127.0.0.1:8000`。经代理或隧道访问时，必须设置 `XHS_WEB_API_TOKEN`、启用 HTTPS 并发送 `Authorization: Bearer <token>`。旧的登录、登出、发布和浏览器会话接口已停用，返回 HTTP 410。

### 参与贡献

提交改动前，请运行 `python scripts/test_release.py` 和 `python main.py --smoke-test`。反馈问题时写清操作系统、版本和复现步骤。截图请遮住账号、密钥和私人草稿。

[构建说明](docs/release-build.md) · [生成质量检查](docs/generation-quality-audit-20261011.md) · [样例照片来源](assets/samples/README.md) · [Star 历史](https://star-history.com/#BetaStreetOmnis/xhs_ai_publisher&Date)

</details>

## <img src="docs/assets/sticker-06.svg" width="32" alt=""> 交流与反馈

<p align="center">
  <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/images/wechat_qr.jpg"><img src="docs/assets/wechat-zh.png" width="47%" alt="微信交流 · 使用答疑 · 模板定制" /></a> &nbsp; <a href="https://raw.githubusercontent.com/BetaStreetOmnis/xhs_ai_publisher/main/images/mp_qr.jpg"><img src="docs/assets/official-zh.png" width="47%" alt="公众号 · 版本更新 · 使用技巧" /></a>
</p>

<p align="center">
  <a href="https://github.com/BetaStreetOmnis/xhs_ai_publisher/issues/new/choose">反馈问题</a> · <a href="https://github.com/BetaStreetOmnis/xhs_ai_publisher/issues/new?template=commercial_custom.yml">模板定制</a> · <a href="LICENSE">Apache 2.0</a>
</p>
