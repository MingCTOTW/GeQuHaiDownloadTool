"""
Config Service
配置服务模块
"""

import json
import os
import sys
from pathlib import Path
from typing import Dict, Optional, Any

# 添加项目根目录到Python路径
project_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(project_root))

from src.logger import ConfiguredLogger


class ConfigService:
    """配置服务类"""

    def __init__(self, config_path: str = "config/config.json"):
        """
        初始化配置服务

        Args:
            config_path: 配置文件路径
        """
        self.logger = ConfiguredLogger.get_instance()
        self.config_path = Path(config_path)
        self.config_data = {}

        # 加载配置
        self.load_config()

    def load_config(self) -> bool:
        """
        加载配置文件

        Returns:
            是否加载成功
        """
        try:
            if not self.config_path.exists():
                self.logger.warning(f"配置文件不存在: {self.config_path}")
                return False

            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config_data = json.load(f)

            self.logger.info("配置文件加载成功")
            return True

        except Exception as e:
            self.logger.error(f"加载配置文件失败: {e}")
            return False

    def save_config(self) -> bool:
        """
        保存配置文件

        Returns:
            是否保存成功
        """
        try:
            # 确保配置目录存在
            self.config_path.parent.mkdir(parents=True, exist_ok=True)

            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config_data, f, ensure_ascii=False, indent=2)

            self.logger.info("配置文件保存成功")
            return True

        except Exception as e:
            self.logger.error(f"保存配置文件失败: {e}")
            return False

    def get_settings(self) -> Dict[str, Any]:
        """
        获取所有设置

        Returns:
            配置字典
        """
        return self.config_data.copy()

    def get_quark_credentials(self) -> Optional[Dict[str, str]]:
        """
        获取夸克网盘凭据

        Returns:
            凭据字典
        """
        quark_config = self.config_data.get('quark', {})

        return {
            'username': quark_config.get('username', ''),
            'password': quark_config.get('password', ''),
            'base_path': quark_config.get('base_path', '/MusicDownloads')
        }

    def update_settings(self, settings: Dict[str, Any]) -> bool:
        """
        更新设置

        Args:
            settings: 设置字典

        Returns:
            是否更新成功
        """
        try:
            # 更新配置
            for key, value in settings.items():
                if key in self.config_data:
                    # 如果是顶层配置项，直接更新
                    self.config_data[key] = value
                else:
                    # 否则，递归更新
                    self._update_nested_config(self.config_data, key, value)

            # 保存配置
            return self.save_config()

        except Exception as e:
            self.logger.error(f"更新设置失败: {e}")
            return False

    def _update_nested_config(self, config: Dict, key: str, value: Any):
        """
        递归更新嵌套配置

        Args:
            config: 配置字典
            key: 键（使用点号分隔，如 'quark.username'）
            value: 值
        """
        keys = key.split('.')

        if len(keys) == 1:
            config[key] = value
        else:
            first_key = keys[0]
            remaining_keys = '.'.join(keys[1:])

            if first_key not in config:
                config[first_key] = {}

            self._update_nested_config(config[first_key], remaining_keys, value)

    def update_quark_credentials(self, username: str, password: str,
                                 base_path: str = '/MusicDownloads') -> bool:
        """
        更新夸克网盘凭据

        Args:
            username: 用户名
            password: 密码
            base_path: 基础路径

        Returns:
            是否更新成功
        """
        try:
            if 'quark' not in self.config_data:
                self.config_data['quark'] = {}

            self.config_data['quark']['username'] = username
            self.config_data['quark']['password'] = password
            self.config_data['quark']['base_path'] = base_path

            # 保存配置
            return self.save_config()

        except Exception as e:
            self.logger.error(f"更新夸克网盘凭据失败: {e}")
            return False

    def get_download_settings(self) -> Dict[str, Any]:
        """
        获取下载设置

        Returns:
            下载设置字典
        """
        return self.config_data.get('download', {})

    def update_download_settings(self, settings: Dict[str, Any]) -> bool:
        """
        更新下载设置

        Args:
            settings: 下载设置字典

        Returns:
            是否更新成功
        """
        try:
            if 'download' not in self.config_data:
                self.config_data['download'] = {}

            self.config_data['download'].update(settings)

            # 保存配置
            return self.save_config()

        except Exception as e:
            self.logger.error(f"更新下载设置失败: {e}")
            return False

    def get_directory_settings(self) -> Dict[str, str]:
        """
        获取目录设置

        Returns:
            目录设置字典
        """
        return self.config_data.get('directories', {})

    def update_directory_settings(self, settings: Dict[str, str]) -> bool:
        """
        更新目录设置

        Args:
            settings: 目录设置字典

        Returns:
            是否更新成功
        """
        try:
            if 'directories' not in self.config_data:
                self.config_data['directories'] = {}

            self.config_data['directories'].update(settings)

            # 保存配置
            return self.save_config()

        except Exception as e:
            self.logger.error(f"更新目录设置失败: {e}")
            return False

    def get_logging_settings(self) -> Dict[str, Any]:
        """
        获取日志设置

        Returns:
            日志设置字典
        """
        return self.config_data.get('logging', {})

    def update_logging_settings(self, settings: Dict[str, Any]) -> bool:
        """
        更新日志设置

        Args:
            settings: 日志设置字典

        Returns:
            是否更新成功
        """
        try:
            if 'logging' not in self.config_data:
                self.config_data['logging'] = {}

            self.config_data['logging'].update(settings)

            # 保存配置
            return self.save_config()

        except Exception as e:
            self.logger.error(f"更新日志设置失败: {e}")
            return False

    def validate_config(self) -> Dict[str, bool]:
        """
        验证配置

        Returns:
            验证结果字典
        """
        validation_result = {}

        # 验证夸克网盘凭据
        quark_credentials = self.get_quark_credentials()
        validation_result['quark_credentials'] = bool(
            quark_credentials.get('username') and quark_credentials.get('password')
        )

        # 验证下载设置
        download_settings = self.get_download_settings()
        validation_result['download_settings'] = all([
            'concurrent_downloads' in download_settings,
            'max_retries' in download_settings,
            'retry_delay' in download_settings
        ])

        # 验证目录设置
        directory_settings = self.get_directory_settings()
        validation_result['directory_settings'] = all([
            'downloads' in directory_settings,
            'temp' in directory_settings,
            'logs' in directory_settings
        ])

        # 验证目录是否存在
        validation_result['directories_exist'] = all([
            Path(directory_settings.get('downloads', '')).exists(),
            Path(directory_settings.get('temp', '')).exists(),
            Path(directory_settings.get('logs', '')).exists()
        ])

        return validation_result

    def reset_to_default(self) -> bool:
        """
        重置为默认配置

        Returns:
            是否重置成功
        """
        try:
            default_config = {
                "quark": {
                    "username": "your_quark_username",
                    "password": "your_quark_password",
                    "base_path": "/MusicDownloads"
                },
                "download": {
                    "concurrent_downloads": 3,
                    "max_retries": 3,
                    "retry_delay": 5,
                    "timeout": 300,
                    "chunk_size": 8192
                },
                "directories": {
                    "downloads": "./downloads",
                    "temp": "./temp",
                    "logs": "./logs"
                },
                "logging": {
                    "level": "INFO",
                    "max_size_mb": 10,
                    "backup_count": 5
                },
                "scraper": {
                    "request_delay": 1,
                    "user_agents": [
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                    ]
                }
            }

            self.config_data = default_config

            # 保存配置
            return self.save_config()

        except Exception as e:
            self.logger.error(f"重置配置失败: {e}")
            return False


# 创建单例实例
config_service = ConfigService()