import json
from pathlib import Path
from typing import Dict, Optional, Tuple


class ConfigException(Exception):
    """配置异常类"""
    pass


class ConfigManager:
    """配置管理器"""

    DEFAULT_CONFIG = {
        "quark": {
            "username": "",
            "password": "",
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

    def __init__(self, config_path: str = "config/config.json"):
        """
        初始化配置管理器

        Args:
            config_path: 配置文件路径
        """
        self.config_path = Path(config_path)
        self.config: Dict = {}

    def load_config(self) -> Dict:
        """
        加载配置文件

        Returns:
            配置字典

        Raises:
            ConfigException: 配置文件不存在或格式错误
        """
        if not self.config_path.exists():
            raise ConfigException(
                f"配置文件不存在: {self.config_path}\n"
                f"请创建配置文件并设置夸克网盘账号密码"
            )

        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config = json.load(f)

            # 验证配置
            self._validate_config()

            # 合并默认配置
            self.config = self._merge_defaults()

            return self.config

        except json.JSONDecodeError as e:
            raise ConfigException(
                f"配置文件格式错误: {e}\n"
                f"请检查JSON格式是否正确"
            )
        except Exception as e:
            raise ConfigException(f"加载配置文件失败: {e}")

    def _validate_config(self) -> bool:
        """
        验证配置有效性

        Returns:
            验证是否通过

        Raises:
            ConfigException: 配置验证失败
        """
        # 验证必需的配置项
        required_sections = ['quark', 'download', 'directories']
        for section in required_sections:
            if section not in self.config:
                raise ConfigException(f"配置文件缺少必需的节: {section}")

        # 验证夸克网盘配置
        quark_config = self.config.get('quark', {})
        if not quark_config.get('username') or not quark_config.get('password'):
            raise ConfigException(
                "夸克网盘账号密码未设置，请在配置文件中填写:\n"
                '  "quark": {\n'
                '    "username": "your_username",\n'
                '    "password": "your_password"\n'
                '  }'
            )

        # 验证数值类型
        download_config = self.config.get('download', {})
        numeric_fields = {
            'concurrent_downloads': (1, 10),
            'max_retries': (1, 10),
            'retry_delay': (1, 60),
            'timeout': (30, 3600),
            'chunk_size': (1024, 65536)
        }

        for field, (min_val, max_val) in numeric_fields.items():
            value = download_config.get(field)
            if value is not None:
                if not isinstance(value, int) or not (min_val <= value <= max_val):
                    raise ConfigException(
                        f"配置项 download.{field} 的值必须在 {min_val} 到 {max_val} 之间"
                    )

        # 验证日志级别
        logging_config = self.config.get('logging', {})
        log_level = logging_config.get('level', 'INFO')
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if log_level not in valid_levels:
            raise ConfigException(
                f"配置项 logging.level 必须是以下值之一: {', '.join(valid_levels)}"
            )

        return True

    def _merge_defaults(self) -> Dict:
        """
        合并默认配置

        Returns:
            合并后的配置
        """
        merged_config = self.DEFAULT_CONFIG.copy()

        def deep_merge(default: Dict, user: Dict) -> Dict:
            """深度合并字典"""
            result = default.copy()
            for key, value in user.items():
                if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                    result[key] = deep_merge(result[key], value)
                else:
                    result[key] = value
            return result

        return deep_merge(merged_config, self.config)

    def get_quark_credentials(self) -> Tuple[str, str]:
        """
        获取夸克网盘凭据

        Returns:
            (用户名, 密码) 元组

        Raises:
            ConfigException: 凭据未设置
        """
        quark_config = self.config.get('quark', {})
        username = quark_config.get('username', '')
        password = quark_config.get('password', '')

        if not username or not password:
            raise ConfigException("夸克网盘账号密码未设置")

        return username, password

    def get_download_settings(self) -> Dict:
        """
        获取下载设置

        Returns:
            下载设置字典
        """
        return self.config.get('download', {})

    def get_directory_settings(self) -> Dict:
        """
        获取目录设置

        Returns:
            目录设置字典
        """
        return self.config.get('directories', {})

    def get_logging_settings(self) -> Dict:
        """
        获取日志设置

        Returns:
            日志设置字典
        """
        return self.config.get('logging', {})

    def get_scraper_settings(self) -> Dict:
        """
        获取爬虫设置

        Returns:
            爬虫设置字典
        """
        return self.config.get('scraper', {})

    def get_config_value(self, key_path: str, default=None):
        """
        获取配置值（支持点号分隔的路径）

        Args:
            key_path: 配置路径，如 "quark.username"
            default: 默认值

        Returns:
            配置值
        """
        keys = key_path.split('.')
        value = self.config

        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default

    def set_config_value(self, key_path: str, value):
        """
        设置配置值（支持点号分隔的路径）

        Args:
            key_path: 配置路径，如 "quark.username"
            value: 要设置的值
        """
        keys = key_path.split('.')
        config = self.config

        # 导航到倒数第二层
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]

        # 设置值
        config[keys[-1]] = value

    def save_config(self, config_path: Optional[str] = None) -> bool:
        """
        保存配置到文件

        Args:
            config_path: 配置文件路径，默认使用初始化时的路径

        Returns:
            是否保存成功
        """
        save_path = Path(config_path) if config_path else self.config_path

        try:
            # 确保目录存在
            save_path.parent.mkdir(parents=True, exist_ok=True)

            # 写入配置文件
            with open(save_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)

            return True

        except Exception as e:
            raise ConfigException(f"保存配置文件失败: {e}")

    def create_default_config(self, output_path: Optional[str] = None) -> bool:
        """
        创建默认配置文件

        Args:
            output_path: 输出路径，默认使用初始化时的路径

        Returns:
            是否创建成功
        """
        output = Path(output_path) if output_path else self.config_path

        try:
            # 确保目录存在
            output.parent.mkdir(parents=True, exist_ok=True)

            # 写入默认配置
            with open(output, 'w', encoding='utf-8') as f:
                json.dump(self.DEFAULT_CONFIG, f, ensure_ascii=False, indent=2)

            self.config = self.DEFAULT_CONFIG.copy()
            return True

        except Exception as e:
            raise ConfigException(f"创建默认配置文件失败: {e}")

    def get_all_user_agents(self) -> list:
        """
        获取所有User-Agent

        Returns:
            User-Agent列表
        """
        scraper_config = self.get_scraper_settings()
        return scraper_config.get('user_agents', [])

    def get_random_user_agent(self) -> str:
        """
        获取随机User-Agent

        Returns:
            随机User-Agent字符串
        """
        import random
        user_agents = self.get_all_user_agents()
        return random.choice(user_agents) if user_agents else "Mozilla/5.0"