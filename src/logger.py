import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Optional
import json


class Logger:
    """日志系统管理类"""

    def __init__(self, log_dir: str = "./logs", log_level: str = "INFO",
                 max_size_mb: int = 10, backup_count: int = 5):
        """
        初始化日志系统

        Args:
            log_dir: 日志文件目录
            log_level: 日志级别
            max_size_mb: 单个日志文件最大大小（MB）
            backup_count: 保留的备份文件数量
        """
        self.log_dir = Path(log_dir)
        self.log_level = log_level
        self.max_size_mb = max_size_mb
        self.backup_count = backup_count

        # 确保日志目录存在
        self.log_dir.mkdir(parents=True, exist_ok=True)

        # 初始化logger
        self.logger = None

    def setup(self, name: str = "music_download") -> logging.Logger:
        """
        设置并返回logger实例

        Args:
            name: logger名称

        Returns:
            配置好的logger实例
        """
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, self.log_level))

        # 清除已有的handlers
        self.logger.handlers.clear()

        # 创建formatter
        formatter = logging.Formatter(
            '[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        # 控制台handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)

        # 普通日志文件handler
        log_file = self.log_dir / f"{name}.log"
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=self.max_size_mb * 1024 * 1024,
            backupCount=self.backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)

        # 错误日志文件handler
        error_log_file = self.log_dir / f"{name}_error.log"
        error_handler = RotatingFileHandler(
            error_log_file,
            maxBytes=self.max_size_mb * 1024 * 1024,
            backupCount=self.backup_count,
            encoding='utf-8'
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(formatter)
        self.logger.addHandler(error_handler)

        return self.logger

    def info(self, message: str):
        """记录INFO级别日志"""
        if self.logger:
            self.logger.info(message)

    def debug(self, message: str):
        """记录DEBUG级别日志"""
        if self.logger:
            self.logger.debug(message)

    def warning(self, message: str):
        """记录WARNING级别日志"""
        if self.logger:
            self.logger.warning(message)

    def error(self, message: str, exc_info: bool = False):
        """记录ERROR级别日志"""
        if self.logger:
            self.logger.error(message, exc_info=exc_info)

    def critical(self, message: str, exc_info: bool = False):
        """记录CRITICAL级别日志"""
        if self.logger:
            self.logger.critical(message, exc_info=exc_info)


class ConfiguredLogger:
    """配置化日志单例"""

    _instance = None
    _logger = None

    @classmethod
    def get_instance(cls, config: Optional[dict] = None) -> Logger:
        """
        获取日志实例

        Args:
            config: 配置字典，如果提供则使用配置创建新实例

        Returns:
            Logger实例
        """
        if cls._instance is None or config is not None:
            if config:
                log_config = config.get('logging', {})
                cls._instance = Logger(
                    log_dir=log_config.get('directories', {}).get('logs', './logs'),
                    log_level=log_config.get('level', 'INFO'),
                    max_size_mb=log_config.get('max_size_mb', 10),
                    backup_count=log_config.get('backup_count', 5)
                )
            else:
                cls._instance = Logger()

            cls._logger = cls._instance.setup()

        return cls._instance

    @classmethod
    def info(cls, message: str):
        """记录INFO级别日志"""
        cls._logger.info(message) if cls._logger else None

    @classmethod
    def debug(cls, message: str):
        """记录DEBUG级别日志"""
        cls._logger.debug(message) if cls._logger else None

    @classmethod
    def warning(cls, message: str):
        """记录WARNING级别日志"""
        cls._logger.warning(message) if cls._logger else None

    @classmethod
    def error(cls, message: str, exc_info: bool = False):
        """记录ERROR级别日志"""
        cls._logger.error(message, exc_info=exc_info) if cls._logger else None

    @classmethod
    def critical(cls, message: str, exc_info: bool = False):
        """记录CRITICAL级别日志"""
        cls._logger.critical(message, exc_info=exc_info) if cls._logger else None