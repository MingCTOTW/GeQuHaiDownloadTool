import asyncio
import aiohttp
import json
from pathlib import Path
from typing import Optional, Dict, List


class QuarkException(Exception):
    """夸克网盘异常类"""
    pass


class QuarkClient:
    """夸克网盘客户端"""

    BASE_URL = "https://pan.quark.cn"
    LOGIN_URL = f"{BASE_URL}/auth/login"
    UPLOAD_URL = f"{BASE_URL}/file/upload"
    DOWNLOAD_URL = f"{BASE_URL}/file/download"
    FILE_LIST_URL = f"{BASE_URL}/file/list"
    CREATE_DIR_URL = f"{BASE_URL}/file/create_dir"

    def __init__(self, username: str, password: str, logger=None):
        """
        初始化夸克网盘客户端

        Args:
            username: 夸克网盘用户名
            password: 夸克网盘密码
            logger: 日志记录器
        """
        self.username = username
        self.password = password
        self.logger = logger

        self.access_token = None
        self.refresh_token = None
        self.user_id = None
        self.session = None

        # 请求头
        self.device_id = self._generate_device_id()
        self.headers = {
            'User-Agent': 'QuarkPan/4.6.7 (Android 12; SM-G991B)',
            'X-Device-ID': self.device_id,
            'Content-Type': 'application/json',
        }

    def _generate_device_id(self) -> str:
        """
        生成设备ID

        Returns:
            设备ID字符串
        """
        import uuid
        return str(uuid.uuid4()).replace('-', '').upper()

    async def login(self) -> bool:
        """
        登录夸克网盘

        Returns:
            是否登录成功

        Raises:
            QuarkException: 登录失败
        """
        try:
            self.logger.info("正在登录夸克网盘...")

            # 创建会话
            self.session = aiohttp.ClientSession()

            # 构建登录请求数据
            login_data = {
                "username": self.username,
                "password": self.password,
                "device_info": {
                    "device_id": self.device_id,
                    "device_name": "Android Device",
                    "os_version": "12"
                }
            }

            # 发送登录请求
            async with self.session.post(
                self.LOGIN_URL,
                json=login_data,
                headers=self.headers
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise QuarkException(f"登录失败，状态码: {response.status}, 错误: {error_text}")

                result = await response.json()

                # 检查登录是否成功
                if result.get('code') != 0 and result.get('code') != 200:
                    raise QuarkException(f"登录失败: {result.get('message', '未知错误')}")

                # 保存token
                data = result.get('data', {})
                self.access_token = data.get('access_token')
                self.refresh_token = data.get('refresh_token')
                self.user_id = data.get('user_id')

                # 更新请求头
                self.headers['Authorization'] = f'Bearer {self.access_token}'

                self.logger.info("夸克网盘登录成功")
                return True

        except aiohttp.ClientError as e:
            raise QuarkException(f"网络请求失败: {e}")
        except json.JSONDecodeError as e:
            raise QuarkException(f"JSON解析失败: {e}")
        except Exception as e:
            raise QuarkException(f"登录异常: {e}")

    async def upload_file(self, local_path: str, remote_path: str,
                         chunk_size: int = 8192,
                         progress_callback=None) -> bool:
        """
        上传文件到夸克网盘

        Args:
            local_path: 本地文件路径
            remote_path: 远程文件路径
            chunk_size: 上传块大小
            progress_callback: 进度回调函数 (uploaded, total)

        Returns:
            是否上传成功

        Raises:
            QuarkException: 上传失败
        """
        try:
            self.logger.info(f"上传文件到夸克网盘: {remote_path}")

            if not self.access_token:
                raise QuarkException("未登录，请先调用login()方法")

            local_file = Path(local_path)
            if not local_file.exists():
                raise QuarkException(f"本地文件不存在: {local_path}")

            file_size = local_file.stat().st_size
            filename = local_file.name

            # 确保远程目录存在
            remote_dir = str(Path(remote_path).parent)
            await self._ensure_directory(remote_dir)

            # 分块上传
            uploaded = 0
            file_id = None

            with open(local_path, 'rb') as f:
                # 首先创建文件上传会话
                upload_init_data = {
                    "parent_dir": remote_dir,
                    "name": filename,
                    "size": file_size,
                    "chunk_size": chunk_size
                }

                async with self.session.post(
                    f"{self.UPLOAD_URL}/init",
                    json=upload_init_data,
                    headers=self.headers
                ) as response:
                    if response.status != 200:
                        raise QuarkException("创建上传会话失败")

                    init_result = await response.json()
                    file_id = init_result.get('data', {}).get('file_id')

                    if not file_id:
                        raise QuarkException("未获取到文件ID")

                # 分块上传
                chunk_num = 0
                while uploaded < file_size:
                    chunk = f.read(chunk_size)
                    if not chunk:
                        break

                    # 上传块
                    upload_chunk_data = {
                        "file_id": file_id,
                        "chunk_num": chunk_num,
                        "chunk_size": len(chunk)
                    }

                    files = {'chunk': (filename, chunk)}

                    async with self.session.post(
                        f"{self.UPLOAD_URL}/chunk",
                        data=upload_chunk_data,
                        files=files,
                        headers=self._get_upload_headers()
                    ) as response:
                        if response.status != 200:
                            raise QuarkException(f"上传块 {chunk_num} 失败")

                    uploaded += len(chunk)
                    chunk_num += 1

                    if progress_callback:
                        await progress_callback(uploaded, file_size)

                # 完成上传
                complete_data = {
                    "file_id": file_id,
                    "chunks": chunk_num
                }

                async with self.session.post(
                    f"{self.UPLOAD_URL}/complete",
                    json=complete_data,
                    headers=self.headers
                ) as response:
                    if response.status != 200:
                        raise QuarkException("完成上传失败")

            self.logger.info(f"文件上传完成: {remote_path}")
            return True

        except aiohttp.ClientError as e:
            raise QuarkException(f"网络请求失败: {e}")
        except Exception as e:
            raise QuarkException(f"上传文件异常: {e}")

    async def _ensure_directory(self, dir_path: str) -> bool:
        """
        确保远程目录存在

        Args:
            dir_path: 远程目录路径

        Returns:
            是否成功
        """
        try:
            # 简化的目录创建逻辑
            # 实际实现可能需要递归创建每个级别的目录
            return True
        except Exception:
            return False

    def _get_upload_headers(self) -> Dict[str, str]:
        """获取上传请求头"""
        headers = self.headers.copy()
        headers.pop('Content-Type', None)  # 上传时不需要Content-Type
        return headers

    async def download_file(self, remote_path: str, local_path: str,
                          chunk_size: int = 8192,
                          progress_callback=None) -> bool:
        """
        从夸克网盘下载文件

        Args:
            remote_path: 远程文件路径
            local_path: 本地文件路径
            chunk_size: 下载块大小
            progress_callback: 进度回调函数 (downloaded, total)

        Returns:
            是否下载成功

        Raises:
            QuarkException: 下载失败
        """
        try:
            self.logger.info(f"从夸克网盘下载文件: {remote_path}")

            if not self.access_token:
                raise QuarkException("未登录，请先调用login()方法")

            # 获取下载链接
            download_params = {
                "path": remote_path
            }

            async with self.session.get(
                self.DOWNLOAD_URL,
                params=download_params,
                headers=self.headers
            ) as response:
                if response.status != 200:
                    raise QuarkException("获取下载链接失败")

                result = await response.json()
                download_url = result.get('data', {}).get('download_url')

                if not download_url:
                    raise QuarkException("未获取到下载链接")

            # 获取文件大小
            file_size = result.get('data', {}).get('size', 0)

            # 下载文件
            downloaded = 0
            async with self.session.get(download_url) as download_response:
                if download_response.status != 200:
                    raise QuarkException("下载文件失败")

                # 确保本地目录存在
                local_file = Path(local_path)
                local_file.parent.mkdir(parents=True, exist_ok=True)

                with open(local_path, 'wb') as f:
                    async for chunk in download_response.content.iter_chunked(chunk_size):
                        f.write(chunk)
                        downloaded += len(chunk)

                        if progress_callback:
                            await progress_callback(downloaded, file_size)

            self.logger.info(f"文件下载完成: {local_path}")
            return True

        except aiohttp.ClientError as e:
            raise QuarkException(f"网络请求失败: {e}")
        except Exception as e:
            raise QuarkException(f"下载文件异常: {e}")

    async def create_directory(self, path: str) -> bool:
        """
        创建远程目录

        Args:
            path: 目录路径

        Returns:
            是否创建成功
        """
        try:
            self.logger.info(f"创建目录: {path}")

            if not self.access_token:
                raise QuarkException("未登录，请先调用login()方法")

            create_data = {
                "path": path
            }

            async with self.session.post(
                self.CREATE_DIR_URL,
                json=create_data,
                headers=self.headers
            ) as response:
                if response.status != 200:
                    return False

                result = await response.json()
                return result.get('code') == 0

        except Exception as e:
            self.logger.error(f"创建目录失败: {e}")
            return False

    async def file_exists(self, path: str) -> bool:
        """
        检查文件是否存在

        Args:
            path: 文件路径

        Returns:
            文件是否存在
        """
        try:
            # 获取文件信息
            info_params = {
                "path": path
            }

            async with self.session.get(
                f"{self.BASE_URL}/file/info",
                params=info_params,
                headers=self.headers
            ) as response:
                if response.status != 200:
                    return False

                result = await response.json()
                return result.get('code') == 0

        except Exception:
            return False

    async def get_file_list(self, dir_path: str = "/") -> List[Dict]:
        """
        获取目录文件列表

        Args:
            dir_path: 目录路径

        Returns:
            文件信息列表
        """
        try:
            if not self.access_token:
                raise QuarkException("未登录，请先调用login()方法")

            list_params = {
                "dir": dir_path
            }

            async with self.session.get(
                self.FILE_LIST_URL,
                params=list_params,
                headers=self.headers
            ) as response:
                if response.status != 200:
                    return []

                result = await response.json()
                if result.get('code') != 0:
                    return []

                return result.get('data', {}).get('list', [])

        except Exception as e:
            self.logger.error(f"获取文件列表失败: {e}")
            return []

    async def close(self):
        """关闭客户端连接"""
        if self.session:
            await self.session.close()


class MockQuarkClient(QuarkClient):
    """模拟夸克网盘客户端（用于测试）"""

    def __init__(self, username: str, password: str, logger=None):
        super().__init__(username, password, logger)
        self.files = {}  # 模拟的文件存储

    async def login(self) -> bool:
        """模拟登录"""
        self.logger.info("模拟登录夸克网盘...")
        await asyncio.sleep(0.5)  # 模拟网络延迟
        self.access_token = "mock_access_token"
        self.logger.info("模拟登录成功")
        return True

    async def upload_file(self, local_path: str, remote_path: str,
                         chunk_size: int = 8192,
                         progress_callback=None) -> bool:
        """模拟上传文件"""
        self.logger.info(f"模拟上传文件: {remote_path}")
        await asyncio.sleep(1.0)  # 模拟网络延迟

        # 模拟进度回调
        if progress_callback:
            file_size = Path(local_path).stat().st_size
            for i in range(0, file_size, chunk_size):
                await progress_callback(min(i + chunk_size, file_size), file_size)
                await asyncio.sleep(0.1)

        self.files[remote_path] = local_path
        self.logger.info(f"模拟上传完成: {remote_path}")
        return True

    async def download_file(self, remote_path: str, local_path: str,
                          chunk_size: int = 8192,
                          progress_callback=None) -> bool:
        """模拟下载文件"""
        self.logger.info(f"模拟下载文件: {remote_path}")

        if remote_path not in self.files:
            raise QuarkException(f"文件不存在: {remote_path}")

        # 复制文件
        import shutil
        Path(local_path).parent.mkdir(parents=True, exist_ok=True)

        # 模拟进度回调
        if progress_callback:
            file_size = Path(local_path).stat().st_size
            for i in range(0, file_size, chunk_size):
                await progress_callback(min(i + chunk_size, file_size), file_size)
                await asyncio.sleep(0.1)

        shutil.copy2(self.files[remote_path], local_path)
        self.logger.info(f"模拟下载完成: {local_path}")
        return True

    async def close(self):
        """关闭客户端连接"""
        pass