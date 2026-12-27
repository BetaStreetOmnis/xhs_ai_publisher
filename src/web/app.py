from fastapi import Request, FastAPI, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
from typing import List, Optional
import os
from pathlib import Path
import aiofiles

# 导入我们重构后的核心模块
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.content_manager import ContentManager
from core.logger import logger
from core.config import config
from src.version import DISPLAY_NAME, __version__
from src.core.services.web_access import check_web_access

app = FastAPI(
    title=DISPLAY_NAME,
    description="本机图文草稿",
    version=__version__
)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATE_DIR = BASE_DIR / "templates"
STATIC_DIR.mkdir(parents=True, exist_ok=True)

@app.middleware("http")
async def protect_api(request: Request, call_next):
    rejection = check_web_access(request)
    if rejection is not None:
        return rejection
    return await call_next(request)


# 全局管理器实例
content_manager: Optional[ContentManager] = None


def ensure_basic_managers() -> None:
    global content_manager
    if content_manager is None:
        content_manager = ContentManager()


class ContentCreateRequest(BaseModel):
    title: str
    content: str
    tags: Optional[List[str]] = []
    images: Optional[List[str]] = []

# 静态文件服务
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

@app.get("/", response_class=HTMLResponse)
async def read_root():
    """返回主页面"""
    html_file = TEMPLATE_DIR / "index.html"
    if html_file.exists():
        async with aiofiles.open(html_file, encoding='utf-8') as f:
            content = await f.read()
        return HTMLResponse(content=content)
    else:
        return HTMLResponse("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>小和尚 · AI 图文助手</title>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <style>
                body { font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }
                .container { max-width: 800px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
                .title { color: #333; text-align: center; margin-bottom: 30px; }
                .error { color: #e74c3c; text-align: center; margin: 20px 0; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1 class="title">小和尚 · AI 图文助手</h1>
                <div class="error">前端页面文件缺失，请检查 src/web/templates/index.html 文件</div>
                <p>API文档：<a href="/docs">/docs</a></p>
            </div>
        </body>
        </html>
        """)


@app.get("/healthz")
async def healthz():
    return {"success": True, "status": "ok"}


@app.get("/readyz")
async def readyz():
    return {
        "success": True,
        "status": "ready",
        "data": {
            "browser_runtime_initialized": False,
            "content_manager_initialized": bool(content_manager),
            "session_manager_initialized": False,
        },
    }


@app.get("/api/auth/status")
async def auth_status():
    return {"success": True, "data": {"logged_in": False, "user_info": None}}

@app.get("/api/status")
async def get_status():
    """获取系统状态"""
    try:
        ensure_basic_managers()

        # 获取各种统计信息
        content_stats = content_manager.get_content_stats() if content_manager else {}
        status = {
            'browser_ready': False,
            'logged_in': False,
            'current_session': None,
            'content_stats': content_stats,
            'session_stats': {},
            'user_info': None
        }
        
        return {
            'success': True,
            'data': status
        }
        
    except Exception as e:
        logger.error(f"获取状态失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/auth/login", deprecated=True)
@app.post("/api/auth/logout", deprecated=True)
@app.post("/api/publish", deprecated=True)
async def account_operation_retired():
    raise HTTPException(status_code=410, detail="账号操作已停用。可通过 /api/content 保存本机草稿，再自行到小红书发布。")


@app.post("/api/upload")
async def upload_files(files: List[UploadFile] = File(...)):
    """上传文件"""
    try:
        ensure_basic_managers()
        
        uploaded_files = []
        
        for file in files:
            if file.filename == '':
                continue
            
            if file and allowed_file(file.filename):
                # 读取文件数据
                file_data = await file.read()
                
                # 保存文件
                file_path = content_manager.save_image(file_data, file.filename)
                
                uploaded_files.append({
                    'filename': file.filename,
                    'path': file_path,
                    'size': len(file_data)
                })
        
        return {
            'success': True,
            'message': f'成功上传 {len(uploaded_files)} 个文件',
            'data': uploaded_files,
            'files': uploaded_files,
        }
        
    except Exception as e:
        logger.error(f"文件上传失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"文件上传失败: {str(e)}")

def allowed_file(filename):
    """检查文件类型是否允许"""
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.post("/api/content")
async def create_content(request: ContentCreateRequest):
    """创建内容"""
    try:
        ensure_basic_managers()
        
        if not request.title.strip():
            raise HTTPException(status_code=400, detail="请输入标题")
        
        if not request.content.strip():
            raise HTTPException(status_code=400, detail="请输入内容")
        
        # 创建内容
        content_id = content_manager.create_content(request.title, request.content, request.tags)
        
        # 添加图片
        if request.images:
            for image_path in request.images:
                content_manager.add_image_to_content(content_id, image_path)
        
        content_item = content_manager.get_content(content_id)
        
        return {
            'success': True,
            'message': '内容创建成功',
            'data': content_item.to_dict()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"创建内容失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"创建内容失败: {str(e)}")

@app.get("/api/content/{content_id}")
async def get_content(content_id: str):
    """获取内容"""
    try:
        ensure_basic_managers()
        
        content_item = content_manager.get_content(content_id)
        
        if not content_item:
            raise HTTPException(status_code=404, detail="内容不存在")
        
        return {
            'success': True,
            'data': content_item.to_dict()
        }
        
    except Exception as e:
        logger.error(f"获取内容失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取内容失败: {str(e)}")

@app.get("/api/content")
async def list_contents(status: Optional[str] = None, limit: Optional[int] = None):
    """列出内容"""
    try:
        ensure_basic_managers()
        
        contents = content_manager.list_contents(status, limit)
        
        return {
            'success': True,
            'data': [content.to_dict() for content in contents]
        }
        
    except Exception as e:
        logger.error(f"列出内容失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"列出内容失败: {str(e)}")

@app.get("/api/sessions", deprecated=True)
@app.delete("/api/sessions/{session_id}", deprecated=True)
async def retired_browser_sessions(session_id: Optional[str] = None):
    raise HTTPException(status_code=410, detail="已停用浏览器会话。旧版记录保留在本机。")


@app.on_event("startup")
async def startup_event():
    ensure_basic_managers()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=config.web.host,
        port=config.web.port,
        reload=config.web.debug
    ) 
