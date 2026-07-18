"""
Flask Web Application
音乐下载器Web应用主文件
"""

import sys
import os
from pathlib import Path
from flask import Flask, render_template
from flask_socketio import SocketIO
from flask_sqlalchemy import SQLAlchemy

# 添加项目根目录到Python路径
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

# 导入配置
from config.web_config import get_config

# 导入数据模型
from web.models.download_record import db, DownloadRecord

# 创建扩展实例
socketio = SocketIO()


def create_app(config_name: str = None):
    """
    应用工厂函数

    Args:
        config_name: 配置名称

    Returns:
        Flask应用实例
    """
    app = Flask(__name__)

    # 加载配置
    config = get_config(config_name)
    app.config.from_object(config)

    # 确保必要的目录存在
    _ensure_directories(app)

    # 初始化数据库
    db.init_app(app)

    # 初始化SocketIO
    socketio.init_app(
        app,
        async_mode=app.config.get('SOCKETIO_ASYNC_MODE', 'eventlet'),
        cors_allowed_origins=app.config.get('SOCKETIO_CORS_ALLOWED_ORIGINS', '*')
    )

    # 注册蓝图
    _register_blueprints(app)

    # 注册上下文处理器
    _register_context_processors(app)

    # 注册错误处理器
    _register_error_handlers(app)

    # 创建数据库表
    with app.app_context():
        db.create_all()

    return app


def _ensure_directories(app):
    """
    确保必要的目录存在

    Args:
        app: Flask应用实例
    """
    directories = [
        app.config['DOWNLOADS_DIR'],
        app.config['TEMP_DIR'],
        app.config['LOGS_DIR'],
        app.config['UPLOAD_FOLDER']
    ]

    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)


def _register_blueprints(app):
    """
    注册蓝图

    Args:
        app: Flask应用实例
    """
    from web.routes.main import main_bp
    from web.routes.api import api_bp
    from web.routes.websocket import websocket_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(websocket_bp, url_prefix='/ws')


def _register_context_processors(app):
    """
    注册上下文处理器

    Args:
        app: Flask应用实例
    """
    @app.context_processor
    def inject_config():
        """注入配置变量到模板"""
        return {
            'app_name': 'Music Downloader',
            'app_version': '1.0.0',
            'debug': app.debug
        }

    @app.context_processor
    def inject_utility_functions():
        """注入工具函数到模板"""
        return {
            'format_file_size': format_file_size,
            'format_datetime': format_datetime,
            'get_status_class': get_status_class,
            'get_status_text': get_status_text
        }


def _register_error_handlers(app):
    """
    注册错误处理器

    Args:
        app: Flask应用实例
    """
    @app.errorhandler(404)
    def not_found(error):
        """404错误处理"""
        return render_template('error.html', error_code=404, error_message='页面未找到'), 404

    @app.errorhandler(500)
    def internal_error(error):
        """500错误处理"""
        return render_template('error.html', error_code=500, error_message='服务器内部错误'), 500

    @app.errorhandler(403)
    def forbidden(error):
        """403错误处理"""
        return render_template('error.html', error_code=403, error_message='访问被拒绝'), 403


def format_file_size(size_bytes: int) -> str:
    """
    格式化文件大小

    Args:
        size_bytes: 字节数

    Returns:
        格式化后的字符串
    """
    if size_bytes == 0:
        return '0 B'

    units = ['B', 'KB', 'MB', 'GB', 'TB']
    unit_index = 0
    size = float(size_bytes)

    while size >= 1024 and unit_index < len(units) - 1:
        size /= 1024
        unit_index += 1

    return f'{size:.2f} {units[unit_index]}'


def format_datetime(dt) -> str:
    """
    格式化日期时间

    Args:
        dt: datetime对象

    Returns:
        格式化后的字符串
    """
    if not dt:
        return '-'
    return dt.strftime('%Y-%m-%d %H:%M:%S')


def get_status_class(status: str) -> str:
    """
    获取状态对应的CSS类

    Args:
        status: 状态字符串

    Returns:
        CSS类名
    """
    status_classes = {
        'pending': 'status-pending',
        'downloading': 'status-downloading',
        'uploading': 'status-uploading',
        'completed': 'status-completed',
        'failed': 'status-failed',
        'cancelled': 'status-cancelled'
    }
    return status_classes.get(status, 'status-unknown')


def get_status_text(status: str) -> str:
    """
    获取状态的中文文本

    Args:
        status: 状态字符串

    Returns:
        中文文本
    """
    status_texts = {
        'pending': '等待中',
        'downloading': '下载中',
        'uploading': '上传中',
        'completed': '已完成',
        'failed': '失败',
        'cancelled': '已取消'
    }
    return status_texts.get(status, status)


# 导出应用实例
from web.run import app

if __name__ == '__main__':
    from web.run import main
    main()