import re
import os
import time
import hashlib
import random
import string
from pathlib import Path
from typing import Optional, List, Tuple
from urllib.parse import urlparse, urljoin


class FileNameCleaner:
    """文件名清理工具"""

    # Windows系统不允许的字符
    INVALID_CHARS = r'[<>:"/\\|?*]'
    # 保留的空格替换字符
    SPACE_REPLACEMENT = '_'
    # 最大文件名长度
    MAX_FILENAME_LENGTH = 255

    @classmethod
    def clean(cls, filename: str, max_length: Optional[int] = None) -> str:
        """
        清理文件名，移除非法字符

        Args:
            filename: 原始文件名
            max_length: 最大长度限制

        Returns:
            清理后的文件名
        """
        if max_length is None:
            max_length = cls.MAX_FILENAME_LENGTH

        # 移除或替换非法字符
        cleaned = re.sub(cls.INVALID_CHARS, cls.SPACE_REPLACEMENT, filename)

        # 替换连续的空格
        cleaned = re.sub(r'\s+', cls.SPACE_REPLACEMENT, cleaned)

        # 移除首尾的空格和点
        cleaned = cleaned.strip('. ')

        # 确保文件不为空
        if not cleaned:
            cleaned = 'unnamed'

        # 截断过长的文件名（保留扩展名）
        if len(cleaned) > max_length:
            name, ext = os.path.splitext(cleaned)
            available_length = max_length - len(ext)
            if available_length > 0:
                cleaned = name[:available_length] + ext
            else:
                cleaned = 'unnamed' + ext

        return cleaned

    @classmethod
    def safe_path(cls, path: str) -> str:
        """
        创建安全的路径

        Args:
            path: 原始路径

        Returns:
            安全的路径
        """
        path_parts = Path(path).parts
        safe_parts = [cls.clean(part) for part in path_parts]
        return str(Path(*safe_parts))


class FileValidator:
    """文件验证工具"""

    @staticmethod
    def is_mp3_file(filename: str) -> bool:
        """
        检查是否为MP3文件

        Args:
            filename: 文件名

        Returns:
            是否为MP3文件
        """
        return filename.lower().endswith('.mp3')

    @staticmethod
    def get_file_hash(file_path: str, algorithm: str = 'sha256') -> Optional[str]:
        """
        计算文件的哈希值

        Args:
            file_path: 文件路径
            algorithm: 哈希算法（md5, sha1, sha256等）

        Returns:
            文件的哈希值
        """
        try:
            hash_obj = hashlib.new(algorithm)
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(8192), b''):
                    hash_obj.update(chunk)
            return hash_obj.hexdigest()
        except Exception:
            return None

    @staticmethod
    def verify_file_size(file_path: str, expected_size: int) -> bool:
        """
        验证文件大小

        Args:
            file_path: 文件路径
            expected_size: 期望的文件大小（字节）

        Returns:
            文件大小是否匹配
        """
        try:
            actual_size = Path(file_path).stat().st_size
            return actual_size == expected_size
        except Exception:
            return False

    @staticmethod
    def verify_file_hash(file_path: str, expected_hash: str,
                        algorithm: str = 'sha256') -> bool:
        """
        验证文件的哈希值

        Args:
            file_path: 文件路径
            expected_hash: 期望的哈希值
            algorithm: 哈希算法

        Returns:
            文件哈希值是否匹配
        """
        actual_hash = FileValidator.get_file_hash(file_path, algorithm)
        return actual_hash == expected_hash if actual_hash else False


class StringFormatter:
    """字符串格式化工具"""

    @staticmethod
    def format_file_size(size_bytes: int) -> str:
        """
        格式化文件大小

        Args:
            size_bytes: 文件大小（字节）

        Returns:
            格式化后的文件大小字符串
        """
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"

    @staticmethod
    def format_duration(seconds: int) -> str:
        """
        格式化时长

        Args:
            seconds: 秒数

        Returns:
            格式化后的时长字符串
        """
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60

        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        else:
            return f"{minutes:02d}:{secs:02d}"

    @staticmethod
    def format_speed(bytes_per_second: float) -> str:
        """
        格式化下载速度

        Args:
            bytes_per_second: 每秒字节数

        Returns:
            格式化后的速度字符串
        """
        return StringFormatter.format_file_size(int(bytes_per_second)) + '/s'


class NetworkUtils:
    """网络工具类"""

    @staticmethod
    def get_random_user_agent(user_agents: List[str]) -> str:
        """
        随机选择一个User-Agent

        Args:
            user_agents: User-Agent列表

        Returns:
            随机选择的User-Agent
        """
        return random.choice(user_agents) if user_agents else "Mozilla/5.0"

    @staticmethod
    def generate_random_string(length: int = 10) -> str:
        """
        生成随机字符串

        Args:
            length: 字符串长度

        Returns:
            随机字符串
        """
        return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

    @staticmethod
    def is_valid_url(url: str) -> bool:
        """
        验证URL是否有效

        Args:
            url: URL字符串

        Returns:
            URL是否有效
        """
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except Exception:
            return False

    @staticmethod
    def get_file_extension_from_url(url: str) -> Optional[str]:
        """
        从URL获取文件扩展名

        Args:
            url: URL字符串

        Returns:
            文件扩展名（包括点），如 '.mp3'
        """
        try:
            path = urlparse(url).path
            return os.path.splitext(path)[1].lower()
        except Exception:
            return None


class TimeUtils:
    """时间工具类"""

    @staticmethod
    def get_current_timestamp() -> str:
        """
        获取当前时间戳字符串

        Returns:
            格式化的时间戳
        """
        return time.strftime("%Y%m%d_%H%M%S")

    @staticmethod
    def get_remaining_time(downloaded_bytes: int, total_bytes: int,
                          speed: float) -> str:
        """
        计算剩余时间

        Args:
            downloaded_bytes: 已下载字节数
            total_bytes: 总字节数
            speed: 下载速度（字节/秒）

        Returns:
            格式化的剩余时间字符串
        """
        if speed <= 0 or total_bytes <= downloaded_bytes:
            return "--:--:--"

        remaining_bytes = total_bytes - downloaded_bytes
        remaining_seconds = remaining_bytes / speed

        return StringFormatter.format_duration(int(remaining_seconds))


class PathUtils:
    """路径工具类"""

    @staticmethod
    def ensure_dir(path: str) -> Path:
        """
        确保目录存在，不存在则创建

        Args:
            path: 目录路径

        Returns:
            Path对象
        """
        dir_path = Path(path)
        dir_path.mkdir(parents=True, exist_ok=True)
        return dir_path

    @staticmethod
    def get_unique_filename(base_path: str, filename: str) -> str:
        """
        获取唯一的文件名（如果文件已存在则添加序号）

        Args:
            base_path: 基础路径
            filename: 文件名

        Returns:
            唯一的文件名
        """
        base_dir = Path(base_path)
        file_path = base_dir / filename

        if not file_path.exists():
            return str(file_path)

        name, ext = os.path.splitext(filename)
        counter = 1

        while True:
            new_filename = f"{name}_{counter}{ext}"
            new_path = base_dir / new_filename
            if not new_path.exists():
                return str(new_path)
            counter += 1

    @staticmethod
    def clean_temp_files(temp_dir: str) -> int:
        """
        清理临时目录中的文件

        Args:
            temp_dir: 临时目录路径

        Returns:
            清理的文件数量
        """
        try:
            temp_path = Path(temp_dir)
            if not temp_path.exists():
                return 0

            count = 0
            for file_path in temp_path.iterdir():
                if file_path.is_file():
                    file_path.unlink()
                    count += 1

            return count
        except Exception:
            return 0


class ProgressCalculator:
    """进度计算工具"""

    @staticmethod
    def calculate_percentage(downloaded: int, total: int) -> float:
        """
        计算进度百分比

        Args:
            downloaded: 已下载量
            total: 总量

        Returns:
            进度百分比（0-100）
        """
        if total <= 0:
            return 0.0
        return (downloaded / total) * 100

    @staticmethod
    def calculate_speed(downloaded_bytes: int, elapsed_time: float) -> float:
        """
        计算下载速度

        Args:
            downloaded_bytes: 已下载字节数
            elapsed_time: 经过的时间（秒）

        Returns:
            下载速度（字节/秒）
        """
        if elapsed_time <= 0:
            return 0.0
        return downloaded_bytes / elapsed_time


class URLBuilder:
    """URL构建工具"""

    @staticmethod
    def build_query_url(base_url: str, params: dict) -> str:
        """
        构建带查询参数的URL

        Args:
            base_url: 基础URL
            params: 查询参数字典

        Returns:
            完整的URL
        """
        from urllib.parse import urlencode

        if not params:
            return base_url

        query_string = urlencode(params)
        separator = '&' if '?' in base_url else '?'
        return f"{base_url}{separator}{query_string}"

    @staticmethod
    def resolve_url(base_url: str, relative_url: str) -> str:
        """
        解析相对URL为绝对URL

        Args:
            base_url: 基础URL
            relative_url: 相对URL

        Returns:
            绝对URL
        """
        return urljoin(base_url, relative_url)


def create_default_headers(user_agent: Optional[str] = None,
                          referer: Optional[str] = None) -> dict:
    """
    创建默认的HTTP请求头

    Args:
        user_agent: User-Agent字符串
        referer: Referer字符串

    Returns:
        请求头字典
    """
    headers = {
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate',
        'Connection': 'keep-alive',
    }

    if user_agent:
        headers['User-Agent'] = user_agent

    if referer:
        headers['Referer'] = referer

    return headers