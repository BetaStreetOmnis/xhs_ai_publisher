from PyQt5.QtCore import QThread, pyqtSignal
import asyncio
import os
import random
import re
import time
from functools import partial

from src.core.services.publication_policy import PublicationNeedsReview


class BrowserThread(QThread):
    scheduled_task_draft_ready = pyqtSignal(str, object)
    scheduled_task_result = pyqtSignal(str, bool, str)  # (task_id, success, error_msg)

    def __init__(self):
        super().__init__()
        self.poster = None
        self.action_queue = []
        self.is_running = True
        self.loop = None
        self._scheduled_publish_paused = False

    def run(self):
        # 创建新的事件循环
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        
        # 在事件循环中运行主循环
        self.loop.run_until_complete(self.async_run())
        
        # 关闭事件循环
        self.loop.close()
        
    async def async_run(self):
        """异步主循环"""
        while self.is_running:
            if self.action_queue:
                action = self.action_queue.pop(0)
                if action['type'] == 'resume_draft_tasks':
                    self._scheduled_publish_paused = False
                elif action['type'] == 'scheduled_publish':
                    await self._run_scheduled_publish(action)
            # 使用异步sleep而不是QThread.msleep
            await asyncio.sleep(0.1)  # 避免CPU占用过高

    async def _run_scheduled_publish(self, action: dict):
        """Compatibility queue action: reminders or local drafts only; no browser I/O."""
        task_id = str(action.get("task_id") or "")
        try:
            if self._scheduled_publish_paused:
                raise PublicationNeedsReview("草稿任务已暂停，请先检查任务记录")
            if action.get("task_type", "fixed") == "fixed":
                self.scheduled_task_result.emit(task_id, True, "reminded")
                return
            if action.get("task_type") != "hotspot":
                raise ValueError("未知任务类型")
            loop = asyncio.get_running_loop()
            payload = await loop.run_in_executor(None, partial(self._build_hotspot_payload_sync, action))
            self.scheduled_task_draft_ready.emit(task_id, payload)
        except Exception as error:
            self._scheduled_publish_paused = True
            self.scheduled_task_result.emit(task_id, False, str(error))

    @classmethod
    def _generate_images_for_text(cls, *, title: str, content: str, cover_template_id: str = "", page_count: int = 3):
        """为固定内容任务生成图片（优先系统模板，失败则回退占位图）。"""
        title = str(title or "").strip()
        content = str(content or "").strip()
        cover_template_id = str(cover_template_id or "").strip()
        try:
            page_count = int(page_count or 3)
        except Exception:
            page_count = 3
        page_count = max(1, page_count)

        images = []
        try:
            from pathlib import Path
            from src.core.services.system_image_template_service import system_image_template_service

            cover_bg = ""
            try:
                if cover_template_id:
                    showcase_dir = system_image_template_service.resolve_showcase_dir()
                    if showcase_dir:
                        candidate = Path(showcase_dir) / f"{cover_template_id}.png"
                        if candidate.exists():
                            cover_bg = str(candidate)
            except Exception:
                cover_bg = ""

            generated = system_image_template_service.generate_post_images(
                title=title or content or "标题",
                content=content or title or "内容",
                page_count=page_count,
                bg_image_path=cover_bg,
                cover_bg_image_path=cover_bg,
            )
            if generated:
                cover_path, content_paths = generated
                images = [cover_path] + list(content_paths or [])
        except Exception:
            images = []

        if not images:
            try:
                cover_path, content_paths = cls._generate_local_placeholder_images(title or content or "内容", count=max(2, page_count))
                images = [cover_path] + list(content_paths or [])
            except Exception:
                images = []

        return images

    @staticmethod
    def _fallback_generate_xhs_content(topic: str) -> dict:
        topic = str(topic or "").strip() or "这个话题"
        base = re.sub(r"\s+", "", topic)[:10] or "这个话题"

        title_templates = [
            f"{base}真的有用吗 先看这3点",
            f"{base}别再踩坑 这份清单够用",
            f"{base}新手必看 3步就能上手",
            f"{base}想提升 先把这件事做对",
            f"{base}怎么做更稳 关键在这里",
        ]
        title = random.choice(title_templates)[:20]
        if len(title) < 15:
            title = (title + "实用版").strip()[:20]

        tips = [
            f"先把结论说清楚：你为什么要关注「{topic}」",
            "不要一上来堆信息，先抓住最关键的 1-2 个点",
            "把能坚持的动作做成日常，比一次性爆发更有效",
        ]
        actions = [
            "今天就开始：写下你的现状和一个可执行的小目标",
            "用 7 天做一次复盘：哪里有效，哪里需要调整",
            "只保留最有效的 2 个习惯，其它先放一放",
        ]

        tags = [topic, "热点", "干货", "实用", "方法"]
        seen = set()
        uniq = []
        for t in tags:
            t = re.sub(r"\s+", "", str(t))
            if not t or t in seen:
                continue
            seen.add(t)
            uniq.append(t)
        uniq = uniq[:10]

        content = "\n\n".join(
            [
                f"今天刷到「{topic}」，我快速整理了一个更好上手的思路：",
                "先看重点：\n" + "\n".join([f"{i+1}. {x}" for i, x in enumerate(tips)]),
                "你可以这样做：\n" + "\n".join([f"{i+1}. {x}" for i, x in enumerate(actions)]),
                "话题标签：" + " ".join(uniq),
            ]
        ).strip()

        return {"title": title, "content": content}

    @staticmethod
    def _generate_local_placeholder_images(title: str, count: int = 3):
        try:
            from PIL import Image, ImageDraw, ImageFont
        except Exception as e:
            raise RuntimeError(f"Pillow 不可用: {e}")

        base_dir = os.path.join(os.path.expanduser("~"), ".xhs_system", "generated_imgs")
        os.makedirs(base_dir, exist_ok=True)

        def _make(path: str, label: str):
            width, height = 1080, 1440
            img = Image.new("RGB", (width, height), (245, 245, 245))
            draw = ImageDraw.Draw(img)
            try:
                font = ImageFont.load_default()
            except Exception:
                font = None
            text = f"{label}\n{(title or '').strip()[:40]}"
            draw.multiline_text((60, 80), text, fill=(30, 30, 30), font=font, spacing=10)
            img.save(path, format="JPEG", quality=90)

        ts = int(time.time())
        unique = f"{ts}_{random.randint(1000, 9999)}"
        cover_path = os.path.join(base_dir, f"cover_{unique}.jpg")
        _make(cover_path, "封面")

        content_paths = []
        for i in range(max(1, int(count))):
            p = os.path.join(base_dir, f"content_{i+1}_{unique}.jpg")
            _make(p, f"内容图{i+1}")
            content_paths.append(p)

        return cover_path, content_paths

    @classmethod
    def _build_hotspot_payload_sync(cls, action: dict) -> dict:
        """生成热点定时任务的标题/内容/图片（同步，便于放入线程池执行）。"""
        source = str(action.get("hotspot_source") or "weibo").strip().lower() or "weibo"
        try:
            rank = int(action.get("hotspot_rank") or 1)
        except Exception:
            rank = 1
        rank = max(1, rank)

        use_ctx = bool(action.get("use_hotspot_context", True))
        cover_template_id = str(action.get("cover_template_id") or "").strip()
        try:
            page_count = int(action.get("page_count") or 3)
        except Exception:
            page_count = 3
        page_count = max(1, page_count)

        from src.config.config import Config
        from src.core.services.hotspot_service import hotspot_service

        items = hotspot_service.fetch(source, limit=max(50, rank))
        if not items:
            raise RuntimeError(f"热点抓取失败：{source} 无数据")
        item = items[rank - 1] if len(items) >= rank else items[0]
        topic = str(getattr(item, "title", "") or "").strip()
        if not topic:
            raise RuntimeError("热点抓取失败：标题为空")

        context_text = ""
        snippets = []
        if use_ctx:
            try:
                snippets = hotspot_service.fetch_baidu_search_snippets(topic, limit=3, timeout=10)
                parts = []
                for s in snippets:
                    snip = str((s or {}).get("snippet") or "").strip()
                    if snip:
                        parts.append(snip)
                context_text = "\n".join(parts).strip()
            except Exception:
                context_text = ""

        cfg = Config()
        title_cfg = cfg.get_title_config() if hasattr(cfg, "get_title_config") else {}
        header_title = str((title_cfg or {}).get("title") or "").strip()
        author = str((title_cfg or {}).get("author") or "").strip()

        llm_topic = topic
        if context_text:
            llm_topic = f"{topic}\n\n参考信息（百度搜索摘要）：\n{context_text}".strip()

        llm_topic += (
            "\n\n仅生成待核实草稿。热榜标题和搜索摘要不是已核实事实。"
            "不要编造亲身体验、采访、测评、数据或引语；不确定的信息明确写为待核实，"
            "不要把新闻传闻写成确定事实，不添加站外交易或联系方式。"
        )
        generated_title = ""
        generated_content = ""
        try:
            from src.core.services.llm_service import llm_service

            resp = llm_service.generate_xiaohongshu_content(
                topic=llm_topic,
                header_title=header_title,
                author=author,
            )
            generated_title = str(getattr(resp, "title", "") or "").strip()
            generated_content = str(getattr(resp, "content", "") or "").strip()
        except Exception as error:
            raise PublicationNeedsReview("热点文案生成失败，任务已暂停，请人工检查；不会自动发布模板稿") from error

        if not generated_content:
            raise RuntimeError("生成失败：标题/内容为空")

        # 生成图片：优先使用封面模板（含营销海报特殊逻辑），否则使用系统模板；最后回退本地占位图
        images = []
        # Render the reviewed-source draft directly; do not replace it with a second marketing generation.
        if not images:
            try:
                from pathlib import Path
                from src.core.services.system_image_template_service import system_image_template_service

                cover_bg = ""
                try:
                    if cover_template_id:
                        showcase_dir = system_image_template_service.resolve_showcase_dir()
                        if showcase_dir:
                            candidate = Path(showcase_dir) / f"{cover_template_id}.png"
                            if candidate.exists():
                                cover_bg = str(candidate)
                except Exception:
                    cover_bg = ""

                generated = system_image_template_service.generate_post_images(
                    title=generated_title or topic,
                    content=generated_content or topic,
                    page_count=page_count,
                    bg_image_path=cover_bg,
                    cover_bg_image_path=cover_bg,
                )
                if generated:
                    cover_path, content_paths = generated
                    images = [cover_path] + list(content_paths or [])
            except Exception:
                images = []

        if not images:
            cover_path, content_paths = cls._generate_local_placeholder_images(generated_title or topic, count=max(2, page_count))
            images = [cover_path] + list(content_paths or [])

        return {"title": generated_title, "content": generated_content, "images": images, "hotspot_title": topic, "hotspot_source": source, "hotspot_rank": rank, "source_url": str(getattr(item, "url", "") or ""), "reference_snippets": snippets}

    def stop(self):
        self.is_running = False
        # 确保浏览器资源被释放
        if self.poster and self.loop and self.loop.is_running():
            asyncio.run_coroutine_threadsafe(self.poster.close(force=True), self.loop)
