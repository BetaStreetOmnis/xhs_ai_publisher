# Runtime Config

This project supports both source runs and packaged desktop builds. Runtime data is stored outside the application directory so packaged releases can be updated or replaced without losing user data.

## Data Directory

Default:

- Source and packaged builds: `~/.xhs_system`

Override:

- `XHS_DATA_DIR`
- `XHS_APP_DATA_DIR`

The desktop editor keeps its current draft in the `editor/` subdirectory. The draft contains the text, source material and copies of its images. Generated pages go to `generated_imgs/` and processed images to a separate folder per job under `imgs/`. Keep this directory private and back it up before upgrading.

The rc.3 build bundles the Playwright driver. Local editing and export work without an installed browser. The desktop form assistant needs Chrome, Edge or a compatible Playwright Chromium installation.

The optional “记住登录状态” setting creates a dedicated profile under `creator-browser/` for Xiaohongshu or `zhihu-browser/` for Zhihu in this data directory. Keep it private to the current OS user and exclude it from shared backups, sync and support bundles. The selected browser manages session data. The app records the browser channel, never imports your regular profile and does not expose a session API. To remove the dedicated profile, close the assistant browser and use 设置 → 浏览器 and select 清除小红书登录 or 清除知乎登录.

## Alibaba Cloud Model Studio

For the Beijing region, select 阿里云（通义千问） under 设置 → 模型配置, enter a Beijing API key and save. The desktop preset uses `qwen-plus`. Other regions require their corresponding endpoint and key. See [Alibaba Cloud endpoint guidance](https://help.aliyun.com/zh/model-studio/compatibility-of-openai-with-dashscope).

Source builds may instead use this local `.env` template. Set the last value on your own machine. Do not paste keys into a website, screenshot or issue. Existing custom model settings take precedence unless explicitly overridden.

```dotenv
XHS_LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions
XHS_LLM_MODEL=qwen-plus
DASHSCOPE_API_KEY=
```

## Model Runtime

Common environment variables:

- `XHS_LLM_BASE_URL`
- `XHS_LLM_MODEL`
- `XHS_LLM_API_KEY`
- `XHS_LLM_OVERRIDE`
- `XHS_LLM_TIMEOUT`
- `XHS_LLM_MAX_TOKENS`

Provider-specific keys are also supported, for example:

- `OPENAI_API_KEY`
- `ZHIPUAI_API_KEY`
- `DASHSCOPE_API_KEY`
- `MOONSHOT_API_KEY`
- `ARK_API_KEY`

## Web Runtime

The desktop application is the primary packaged target. If the FastAPI web runtime is used, configure:

- `XHS_WEB_HOST`
- `XHS_WEB_PORT`
- `XHS_WEB_DEBUG`
- `XHS_WEB_RELOAD`

Do not expose the web runtime to an untrusted network without adding authentication and restrictive CORS settings.

## Logs

Logs are written under:

```text
${XHS_DATA_DIR}/logs/
```

The desktop startup error log is:

```text
${XHS_DATA_DIR}/logs/xhsai_error.log
```
