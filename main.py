import logging
import os
import signal
import sys
from src.version import DISPLAY_NAME, __version__
from src.core.services.runtime_paths import get_logs_dir, init_runtime_env

# A first-run check creates a window and a scheduler; keep existing drafts isolated.
if __name__ == "__main__" and "--smoke-test" in sys.argv:
    from pathlib import Path
    from tempfile import TemporaryDirectory

    check_dir = os.environ.get("XHS_DATA_DIR", "")
    if not check_dir or (Path(check_dir).is_dir() and any(Path(check_dir).iterdir())):
        _smoke_data = TemporaryDirectory(prefix="xhs-check-data-")
        os.environ["XHS_DATA_DIR"] = _smoke_data.name
    os.environ["XHS_APP_DATA_DIR"] = os.environ["XHS_DATA_DIR"]
    if sys.platform == "win32" and os.getenv("QT_QPA_PLATFORM") == "offscreen":
        # The Windows Qt offscreen backend has no native font database.
        os.environ.setdefault("QT_QPA_FONTDIR", str(Path(__file__).resolve().parent / "assets/fonts"))

init_runtime_env()

if "__compiled__" not in globals() and not getattr(sys, "frozen", False):
    import PyQt5

    # Qt 5 can replace non-Latin characters in a virtualenv path with question
    # marks. Give it the real plugin directory before it creates QApplication.
    plugin_dir = os.path.join(os.path.dirname(PyQt5.__file__), "Qt5", "plugins")
    if not plugin_dir.isascii() and os.path.isdir(plugin_dir):
        os.environ.setdefault("QT_PLUGIN_PATH", plugin_dir)

from PyQt5.QtCore import QTimer
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import (QApplication, QHBoxLayout, QMainWindow,
                             QPushButton, QStackedWidget, QVBoxLayout, QWidget, QScrollArea, QMessageBox)

from src.config.config import Config
from src.core.browser import BrowserThread
from src.core.pages.home import HomePage
from src.core.pages.tools import ToolsPage
from src.core.pages.simple_backend_config import BackendConfigPage
from src.core.pages.cover_center_page import CoverCenterPage
from src.core.pages.data_center_page import DataCenterPage
from src.core.alert import TipWindow
from src.logger.logger import Logger
from src.core.ui.qt_font import ui_font
from src.core.ui.studio_theme import sidebar, stylesheet

# 设置日志文件路径
log_path = str(get_logs_dir() / "xhsai_error.log")
logging.basicConfig(filename=log_path, level=logging.DEBUG, encoding="utf-8")

def load_env_file():
    """加载项目根目录的 .env（不覆盖已有环境变量）。"""
    try:
        from dotenv import load_dotenv
    except Exception:
        return

    try:
        project_root = os.path.dirname(os.path.abspath(__file__))
        env_path = os.path.join(project_root, ".env")
        if os.path.exists(env_path):
            load_dotenv(env_path, override=False)
    except Exception:
        pass


def init_playwright_env():
    """统一 Playwright 浏览器缓存目录，提升 Windows 稳定性。"""
    try:
        init_runtime_env()
        browsers_path = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "")
        if sys.platform == "win32":
            os.environ.setdefault("PLAYWRIGHT_DOWNLOAD_HOST", "https://npmmirror.com/mirrors/playwright")
        if browsers_path:
            os.makedirs(browsers_path, exist_ok=True)
    except Exception:
        pass

def init_database_on_startup():
    """应用启动时初始化数据库"""
    try:
        print("🚀 应用启动时检查和初始化数据库...")

        # 导入数据库管理器
        from src.core.database_manager import database_manager

        # 确保数据库已准备就绪（包含自动修复功能）
        success = database_manager.ensure_database_ready()

        if success:
            print("✅ 数据库已准备就绪")

            # 显示数据库信息
            db_info = database_manager.get_database_info()
            print(f"📁 数据库路径: {db_info['db_path']}")
            print(f"📊 数据库大小: {db_info['size']} 字节")
            print(f"📋 数据表数量: {len(db_info['tables'])}")

            # 显示健康状态
            health = db_info['health']
            if health['healthy']:
                print("💚 数据库健康状态: 良好")
            else:
                print("🟡 数据库健康状态: 存在问题")
                for issue in health['issues']:
                    print(f"  ⚠️ {issue}")
        else:
            print("❌ 数据库初始化失败")
            print("💡 请尝试手动运行数据库修复或联系技术支持")

        return success
    except Exception as e:
        print(f"❌ 数据库初始化出错: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

class XiaohongshuUI(QMainWindow):
    def __init__(self):
        super().__init__()

        # 在创建UI之前先初始化数据库
        init_database_on_startup()

        self.config = Config()

        # 设置应用图标
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "brand", "icon.png")
        if os.path.exists(icon_path):
            self.app_icon = QIcon(icon_path)
            QApplication.setWindowIcon(self.app_icon)
            self.setWindowIcon(self.app_icon)

        # 加载logger
        app_config = self.config.get_app_config()
        self.logger = Logger(is_console=app_config)

        self.logger.success(f"{DISPLAY_NAME}启动")

        self.setWindowTitle(f"{DISPLAY_NAME} {__version__}")

        self.setStyleSheet(stylesheet())

        screen = QApplication.primaryScreen().availableGeometry()
        self.setMinimumSize(820, 540)
        self.resize(min(1240, screen.width() - 40), min(820, screen.height() - 70))
        self.center()

        # 创建主窗口部件
        main_widget = QWidget()
        self.setCentralWidget(main_widget)

        outer = QVBoxLayout(main_widget)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        main_layout = QHBoxLayout()
        main_layout.setSpacing(0)
        main_layout.addWidget(sidebar(self))
        self.stack = QStackedWidget()
        main_layout.addWidget(self.stack, 1)

        self.home_page = HomePage(self)
        outer.addWidget(self.home_page.bar)
        outer.addLayout(main_layout, 1)
        self.backend_config_page = BackendConfigPage(self)
        self.backend_config_page.config_saved.connect(self.resume_writing)
        self.cover_page = CoverCenterPage(self)
        self.data_center_page = DataCenterPage(self)
        self.tools_page = ToolsPage(self)

        self.stack.addWidget(self.home_page)
        for page in (self.backend_config_page, self.cover_page, self.data_center_page, self.tools_page):
            scroll = QScrollArea()
            scroll.setFrameShape(QScrollArea.NoFrame)
            scroll.setWidgetResizable(True)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)

        # 创建浏览器线程
        self.browser_thread = BrowserThread()
        self.browser_thread.start()

        # 启动提醒与草稿调度器
        from src.core.scheduler.schedule_manager import schedule_manager
        self.schedule_manager = schedule_manager
        try:
            # 任务到期：派发给浏览器线程执行
            self.schedule_manager.task_execute_requested.connect(self.enqueue_scheduled_task)
            # 浏览器线程回传执行结果：更新任务状态（跨线程安全）
            self.browser_thread.scheduled_task_result.connect(self.schedule_manager.handle_task_result)
            self.browser_thread.scheduled_task_draft_ready.connect(self.schedule_manager.handle_draft_result)
            self.schedule_manager.task_reminded.connect(self.on_scheduled_task_reminded)

            # 可选：提示执行状态
            self.schedule_manager.task_started.connect(self.on_scheduled_task_started)
            self.schedule_manager.task_completed.connect(self.on_scheduled_task_completed)
            self.schedule_manager.task_failed.connect(self.on_scheduled_task_failed)
        except Exception as e:
            print(f"⚠️ 定时发布信号连接失败: {e}")

    def center(self):
        """将窗口移动到屏幕中央"""
        # 获取屏幕几何信息
        screen = QApplication.primaryScreen().availableGeometry()
        # 获取窗口几何信息
        size = self.geometry()
        # 计算居中位置
        x = (screen.width() - size.width()) // 2
        y = (screen.height() - size.height()) // 2
        # 移动窗口
        self.move(screen.x() + max(0, x), screen.y() + max(0, y))

    def update_preview_button(self, text, enabled):
        """更新预览按钮状态"""
        preview_btn = self.findChild(QPushButton, "preview_btn")
        if preview_btn:
            preview_btn.setText(text)
            preview_btn.setEnabled(enabled)

    def enqueue_scheduled_task(self, task: object):
        """接收调度器的到期任务，并加入浏览器线程队列执行。"""
        try:
            data = task if isinstance(task, dict) else {}
            self.browser_thread.action_queue.append(
                {
                    "type": "scheduled_publish",
                    "task_id": data.get("task_id"),
                    "title": data.get("title"),
                    "content": data.get("content"),
                    "images": data.get("images"),
                    # 热点任务相关字段（用于到点重新生成内容/图片）
                    "task_type": data.get("task_type"),
                    "interval_hours": data.get("interval_hours"),
                    "hotspot_source": data.get("hotspot_source"),
                    "hotspot_rank": data.get("hotspot_rank"),
                    "use_hotspot_context": data.get("use_hotspot_context"),
                    "cover_template_id": data.get("cover_template_id"),
                    "page_count": data.get("page_count"),
                    "platform": data.get("platform"),
                    "engine": data.get("engine"),
                }
            )
        except Exception as e:
            task_id = ""
            try:
                task_id = str((task or {}).get("task_id") or "")
            except Exception:
                task_id = ""
            try:
                if getattr(self, "schedule_manager", None) and task_id:
                    self.schedule_manager.handle_task_result(task_id, False, str(e))
            except Exception:
                pass

    def refresh_task_list(self):
        self.backend_config_page.refresh_schedule_tasks()

    def on_scheduled_task_reminded(self, task_id: str):
        self.refresh_task_list()
        QApplication.alert(self)
        TipWindow(self, "提醒时间已到。请到提醒打开内容，核对后手动发布。").show()

    def on_scheduled_task_started(self, task_id: str):
        self.refresh_task_list()
        try:
            TipWindow(self, f"正在生成热点草稿：{task_id}").show()
        except Exception:
            pass

    def on_scheduled_task_completed(self, task_id: str):
        self.refresh_task_list()
        try:
            TipWindow(self, f"热点草稿已保存。请到提醒打开内容：{task_id}").show()
        except Exception:
            pass

    def on_scheduled_task_failed(self, task_id: str, reason: str):
        self.refresh_task_list()
        try:
            msg = f"⚠️ 定时任务已暂停，等待核验：{task_id}"
            if reason:
                msg += f"\n{reason}"
            TipWindow(self, msg).show()
        except Exception:
            pass

    def resume_writing(self):
        self.switch_page(0)
        self.home_page.input_text.setFocus()
        TipWindow(self, "配置已保存。确认素材后，点「AI 写稿」再发送。").show()

    def switch_page(self, index):
        """切换页面"""
        self.backend_config_page.end_writing_setup()
        self.home_page.bar.setVisible(index == 0)
        self.stack.setCurrentIndex(1 if index == 5 else index)
        if index in (1, 5):
            self.backend_config_page.tabs.setCurrentIndex(0 if index == 5 else 1)
            if index == 5:
                self.refresh_task_list()
        if index == 0:
            self.home_page.refresh_hotspot_options()

        # 更新按钮状态
        for i, btn in enumerate(self.sidebar_buttons):
            btn.setChecked(i == index)



    def closeEvent(self, event):
        if self.home_page.busy() or any(thread and thread.isRunning() for thread in
                                        (self.data_center_page._thread, self.data_center_page._context_thread)):
            TipWindow(self, "正在处理内容，请完成后再退出。").show()
            event.ignore()
            return
        if not self.home_page.flush_draft():
            if QMessageBox.question(self, "草稿未保存", "无法保存当前编辑。仍要退出吗？",
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                event.ignore()
                return
        if not self.tools_page.database_page.prepare_shutdown():
            TipWindow(self, "数据库操作尚未完成，请稍后再退出。").show()
            event.ignore()
            return
        print("关闭应用")
        try:
            # 停止提醒与草稿调度器
            from src.core.scheduler.schedule_manager import schedule_manager
            schedule_manager.stop_scheduler()

            # 停止所有线程
            if hasattr(self, 'browser_thread'):
                self.browser_thread.stop()
                self.browser_thread.wait(1000)  # 等待最多1秒
                if self.browser_thread.isRunning():
                    self.browser_thread.terminate()  # 强制终止
                    self.browser_thread.wait()  # 等待终止完成

            if hasattr(self, 'generator_thread') and self.generator_thread.isRunning():
                self.generator_thread.terminate()
                self.generator_thread.wait()

            if hasattr(self, 'image_processor') and self.image_processor.isRunning():
                self.image_processor.terminate()
                self.image_processor.wait()

            # 清理资源
            self.images = []
            self.image_list = []
            self.current_image_index = 0
            # 关闭本机8000端口
            # 调用父类的closeEvent
            super().closeEvent(event)

        except Exception as e:
            print(f"关闭应用程序时出错: {str(e)}")
            # 即使出错也强制关闭
            event.accept()

if __name__ == "__main__":
    if "--smoke-test" in sys.argv:
        from src.core.services.release_smoke import run_release_smoke
        from src.config.database import db_manager
        try:
            run_release_smoke(XiaohongshuUI)
        finally:
            # Release file handles before TemporaryDirectory cleans up on Windows.
            db_manager.engine.dispose()
            logging.shutdown()
        sys.exit(0)
    try:
        load_env_file()
        init_playwright_env()

        # 设置信号处理
        def signal_handler(signum, frame):
            print("\n正在退出程序...")
            QApplication.quit()
        # 注册信号处理器
        signal.signal(signal.SIGINT, signal_handler)

        app = QApplication(sys.argv)
        app.setApplicationDisplayName(DISPLAY_NAME)
        app.setApplicationVersion(__version__)
        # Prefer a UI font that supports CJK, and let monospace be opt-in per widget.
        app.setFont(ui_font(12))

        # 允许 CTRL+C 中断
        timer = QTimer()
        timer.timeout.connect(lambda: None)
        timer.start(100)

        window = XiaohongshuUI()
        window.show()
        sys.exit(app.exec())
    except Exception as e:
        logging.exception("程序运行出错：")
        raise
