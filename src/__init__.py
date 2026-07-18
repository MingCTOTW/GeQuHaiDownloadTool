"""
音乐下载器
从歌曲海网站下载音乐，通过夸克网盘转存
"""

__version__ = "1.0.0"
__author__ = "Music Download Team"
__description__ = "从歌曲海网站下载音乐，通过夸克网盘转存"

from .config_manager import ConfigManager, ConfigException
from .logger import Logger, ConfiguredLogger
from .quark_client import QuarkClient, QuarkException
from .gequhai_scraper import GequhaiScraper, ScraperException
from .download_manager import DownloadManager, DownloadException
from .progress_tracker import ProgressTracker, SongProgress
from .utils import (
    FileNameCleaner,
    FileValidator,
    StringFormatter,
    NetworkUtils,
    TimeUtils,
    PathUtils,
    ProgressCalculator,
    URLBuilder
)

__all__ = [
    'ConfigManager',
    'ConfigException',
    'Logger',
    'ConfiguredLogger',
    'QuarkClient',
    'QuarkException',
    'GequhaiScraper',
    'ScraperException',
    'DownloadManager',
    'DownloadException',
    'ProgressTracker',
    'SongProgress',
    'FileNameCleaner',
    'FileValidator',
    'StringFormatter',
    'NetworkUtils',
    'TimeUtils',
    'PathUtils',
    'ProgressCalculator',
    'URLBuilder',
]