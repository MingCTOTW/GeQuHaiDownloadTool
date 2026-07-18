"""
Flask Web Application Configuration
Web应用配置文件
"""

import os
from pathlib import Path

class Config:
    """基础配置类"""

    # Flask配置
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    DEBUG = False
    TESTING = False

    # 数据库配置
    BASE_DIR = Path(__file__).resolve().parent.parent
    SQLALCHEMY_DATABASE_URI = f'sqlite:///{BASE_DIR}/web/music_downloads.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False

    # 项目路径配置
    PROJECT_ROOT = BASE_DIR
    WEB_DIR = BASE_DIR / 'web'
    DOWNLOADS_DIR = BASE_DIR / 'downloads'
    TEMP_DIR = BASE_DIR / 'temp'
    LOGS_DIR = BASE_DIR / 'logs'

    # 主配置文件路径
    MAIN_CONFIG_FILE = BASE_DIR / 'config' / 'config.json'

    # WebSocket配置
    SOCKETIO_ASYNC_MODE = 'eventlet'
    SOCKETIO_CORS_ALLOWED_ORIGINS = '*'

    # 会话配置
    SESSION_COOKIE_SECURE = False  # 开发环境设为False，生产环境应设为True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = 86400  # 24小时

    # 文件上传配置
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB
    UPLOAD_FOLDER = DOWNLOADS_DIR

    # 分页配置
    ITEMS_PER_PAGE = 20

    # 日志配置
    LOG_LEVEL = 'INFO'
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

    # 性能配置
    MAX_CONCURRENT_DOWNLOADS = 3
    DOWNLOAD_TIMEOUT = 300  # 5分钟


class DevelopmentConfig(Config):
    """开发环境配置"""

    DEBUG = True
    TESTING = False
    SQLALCHEMY_ECHO = True  # 显示SQL查询
    LOG_LEVEL = 'DEBUG'


class ProductionConfig(Config):
    """生产环境配置"""

    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True  # 使用HTTPS
    LOG_LEVEL = 'WARNING'

    # 生产环境应从环境变量获取密钥
    SECRET_KEY = os.environ.get('SECRET_KEY')


class TestingConfig(Config):
    """测试环境配置"""

    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'  # 内存数据库
    WTF_CSRF_ENABLED = False


# 配置字典
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}


def get_config(config_name: str = None):
    """
    获取配置对象

    Args:
        config_name: 配置名称 (development/production/testing)

    Returns:
        配置类
    """
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    return config.get(config_name, DevelopmentConfig)