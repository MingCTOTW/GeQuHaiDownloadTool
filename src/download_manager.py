import asyncio
import json
import os
from pathlib import Path
from typing import Optional, Dict, List
from datetime import datetime
from dataclasses import dataclass, asdict

from .quark_client import QuarkClient, QuarkException, MockQuarkClient
from .gequhai_scraper import GequhaiScraper, ScraperException
from .progress_tracker import ProgressTracker
from .utils import FileNameCleaner, FileValidator, PathUtils
from .config_manager import ConfigManager


@dataclass
class SongDownloadState:
    """歌曲下载状态"""
    song_id: str
    song_name: str
    artist_name: str
    status: str  # pending, downloading, uploading, completed, failed
    local_path: str = ""
    temp_path: str = ""
    quark_path: str = ""
    downloaded_bytes: int = 0
    total_bytes: int = 0
    error_message: str = ""
    download_time: Optional[str] = None


class DownloadException(Exception):
    """下载异常类"""
    pass


class DownloadManager:
    """下载管理器"""

    RESUME_STATE_FILE = ".resume_state.json"

    def __init__(self, quark_client: QuarkClient, scraper: GequhaiScraper,
                 config_manager: ConfigManager, logger, use_mock: bool = False):
        """
        初始化下载管理器

        Args:
            quark_client: 夸克网盘客户端
            scraper: 网站爬虫
            config_manager: 配置管理器
            logger: 日志记录器
            use_mock: 是否使用模拟客户端（测试用）
        """
        self.quark_client = quark_client if not use_mock else MockQuarkClient(
            quark_client.username, quark_client.password, logger
        )
        self.scraper = scraper
        self.config_manager = config_manager
        self.logger = logger

        # 获取配置
        download_config = config_manager.get_download_settings()
        self.concurrent_downloads = download_config.get('concurrent_downloads', 3)
        self.max_retries = download_config.get('max_retries', 3)
        self.retry_delay = download_config.get('retry_delay', 5)
        self.chunk_size = download_config.get('chunk_size', 8192)

        directories = config_manager.get_directory_settings()
        self.download_dir = directories.get('downloads', './downloads')
        self.temp_dir = directories.get('temp', './temp')

        quark_config = config_manager.get_quark_credentials()
        self.quark_base_path = quark_config[2] if len(quark_config) > 2 else "/MusicDownloads"

        # 确保目录存在
        PathUtils.ensure_dir(self.download_dir)
        PathUtils.ensure_dir(self.temp_dir)

        # 断点续传状态
        self.resume_state: Dict[str, Dict] = {}
        self.resume_state_file = Path(self.download_dir) / self.RESUME_STATE_FILE

    async def download_artist_songs(self, artist_name: str, use_mock: bool = False) -> Dict:
        """
        下载歌手的所有歌曲

        Args:
            artist_name: 歌手名称
            use_mock: 是否使用模拟模式

        Returns:
            下载结果字典，包含:
                - success: 成功数量
                - failed: 失败数量
                - total: 总数
                - failed_songs: 失败歌曲列表
                - duration: 总耗时
        """
        start_time = datetime.now()

        try:
            self.logger.info(f"开始下载歌手 {artist_name} 的歌曲")

            # 搜索歌手
            artists = await self.scraper.search_artist(artist_name)
            if not artists:
                raise DownloadException(f"未找到歌手: {artist_name}")

            # 选择第一个匹配的歌手
            artist = artists[0]
            artist_id = artist['id']
            self.logger.info(f"选择歌手: {artist['name']} (ID: {artist_id})")

            # 获取歌曲列表
            songs = await self.scraper.get_artist_songs(artist_id)
            if not songs:
                raise DownloadException(f"未找到歌曲: {artist_name}")

            # 筛选MP3歌曲
            mp3_songs = await self.scraper.filter_mp3_songs(songs)
            if not mp3_songs:
                raise DownloadException(f"未找到MP3歌曲: {artist_name}")

            self.logger.info(f"准备下载 {len(mp3_songs)} 首MP3歌曲")

            # 创建进度跟踪器
            progress_tracker = ProgressTracker(len(mp3_songs))

            # 添加歌曲到进度跟踪
            for song in mp3_songs:
                progress_tracker.add_song(song['id'], song['title'], song.get('size', 0))

            # 批量下载
            semaphore = asyncio.Semaphore(self.concurrent_downloads)
            tasks = []

            for song in mp3_songs:
                task = self._download_song_with_semaphore(
                    semaphore, song, artist_name, progress_tracker
                )
                tasks.append(task)

            # 等待所有任务完成
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # 统计结果
            success_count = 0
            failed_count = 0
            failed_songs = []

            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    song = mp3_songs[i]
                    failed_count += 1
                    failed_songs.append({
                        'song_id': song['id'],
                        'song_name': song['title'],
                        'error': str(result)
                    })
                    progress_tracker.mark_song_failed(song['id'], str(result))
                elif result:
                    success_count += 1
                else:
                    failed_count += 1
                    song = mp3_songs[i]
                    progress_tracker.mark_song_failed(song['id'], "未知错误")
                    failed_songs.append({
                        'song_id': song['id'],
                        'song_name': song['title'],
                        'error': "未知错误"
                    })

            # 显示进度总结
            progress_tracker.show_summary()

            # 计算总耗时
            duration = (datetime.now() - start_time).total_seconds()

            result = {
                'success': success_count,
                'failed': failed_count,
                'total': len(mp3_songs),
                'failed_songs': failed_songs,
                'duration': duration
            }

            self.logger.info(
                f"下载完成: 成功 {success_count} 首, 失败 {failed_count} 首, "
                f"耗时 {duration:.2f} 秒"
            )

            return result

        except DownloadException as e:
            self.logger.error(f"下载失败: {e}")
            raise
        except Exception as e:
            self.logger.error(f"下载异常: {e}", exc_info=True)
            raise DownloadException(f"下载异常: {e}")

    async def _download_song_with_semaphore(self, semaphore: asyncio.Semaphore,
                                           song: Dict, artist_name: str,
                                           progress_tracker: ProgressTracker) -> bool:
        """
        使用信号量控制并发下载歌曲

        Args:
            semaphore: 信号量
            song: 歌曲信息
            artist_name: 歌手名称
            progress_tracker: 进度跟踪器

        Returns:
            是否下载成功
        """
        async with semaphore:
            return await self._download_song(song, artist_name, progress_tracker)

    async def _download_song(self, song: Dict, artist_name: str,
                            progress_tracker: ProgressTracker) -> bool:
        """
        下载单个歌曲

        Args:
            song: 歌曲信息
            artist_name: 歌手名称
            progress_tracker: 进度跟踪器

        Returns:
            是否下载成功
        """
        song_id = song['id']
        song_name = song['title']

        progress_tracker.set_current_song(song_id)
        progress_tracker.update_song_progress(song_id, 0, "downloading")

        self.logger.info(f"开始下载: {song_name}")

        try:
            # 检查文件是否已存在
            local_filename = FileNameCleaner.clean(f"{artist_name} - {song_name}.mp3")
            local_path = os.path.join(self.download_dir, local_filename)

            if os.path.exists(local_path):
                self.logger.info(f"文件已存在，跳过: {local_path}")
                progress_tracker.mark_song_completed(song_id)
                return True

            # 获取下载信息
            download_info = await self.scraper.get_song_download_info(song_id)
            if not download_info:
                raise DownloadException("获取下载信息失败")

            download_url = download_info.get('url', '')
            if not download_url:
                raise DownloadException("未获取到下载链接")

            # 创建临时文件
            temp_filename = f"temp_{song_id}.mp3"
            temp_path = os.path.join(self.temp_dir, temp_filename)

            # 下载到临时目录（支持断点续传）
            download_success = await self._download_to_temp(
                download_url, temp_path, song_id, progress_tracker
            )

            if not download_success:
                raise DownloadException("下载到临时目录失败")

            # 上传到夸克网盘
            quark_path = f"{self.quark_base_path}/{artist_name}/{local_filename}"
            progress_tracker.update_song_progress(song_id, 0, "uploading")

            upload_success = await self._upload_to_quark(
                temp_path, quark_path, song_id, progress_tracker
            )

            if not upload_success:
                raise DownloadException("上传到夸克网盘失败")

            # 从夸克网盘下载到本地
            progress_tracker.update_song_progress(song_id, 0, "downloading")

            download_from_quark_success = await self._download_from_quark(
                quark_path, local_path, song_id, progress_tracker
            )

            if not download_from_quark_success:
                raise DownloadException("从夸克网盘下载失败")

            # 清理临时文件
            try:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            except Exception as e:
                self.logger.warning(f"清理临时文件失败: {e}")

            # 标记完成
            progress_tracker.mark_song_completed(song_id)
            self.logger.info(f"下载完成: {song_name}")

            return True

        except QuarkException as e:
            self.logger.error(f"夸克网盘操作失败: {song_name} - {e}")
            progress_tracker.mark_song_failed(song_id, str(e))
            return False

        except ScraperException as e:
            self.logger.error(f"爬虫操作失败: {song_name} - {e}")
            progress_tracker.mark_song_failed(song_id, str(e))
            return False

        except DownloadException as e:
            self.logger.error(f"下载失败: {song_name} - {e}")
            progress_tracker.mark_song_failed(song_id, str(e))
            return False

        except Exception as e:
            self.logger.error(f"下载异常: {song_name} - {e}", exc_info=True)
            progress_tracker.mark_song_failed(song_id, str(e))
            return False

    async def _download_to_temp(self, download_url: str, temp_path: str,
                               song_id: str, progress_tracker: ProgressTracker) -> bool:
        """
        下载到临时目录（支持重试和断点续传）

        Args:
            download_url: 下载链接
            temp_path: 临时文件路径
            song_id: 歌曲ID
            progress_tracker: 进度跟踪器

        Returns:
            是否下载成功
        """
        for attempt in range(self.max_retries):
            try:
                # 检查断点续传
                resume_pos = 0
                if os.path.exists(temp_path):
                    resume_pos = os.path.getsize(temp_path)
                    self.logger.info(f"从断点继续下载: {temp_path} ({resume_pos} bytes)")

                # 进度回调
                async def progress_callback(downloaded: int, total: int):
                    progress_tracker.update_song_progress(
                        song_id, downloaded + resume_pos, speed=(downloaded / (total or 1))
                    )
                    progress_tracker.show_progress()

                # 下载文件
                success = await self.scraper.download_to_temp(
                    download_url, temp_path, self.chunk_size, progress_callback
                )

                if success:
                    return True

            except Exception as e:
                self.logger.warning(f"下载到临时目录失败 (尝试 {attempt + 1}/{self.max_retries}): {e}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay)
                else:
                    raise

        return False

    async def _upload_to_quark(self, temp_path: str, quark_path: str,
                              song_id: str, progress_tracker: ProgressTracker) -> bool:
        """
        上传到夸克网盘

        Args:
            temp_path: 临时文件路径
            quark_path: 夸克网盘文件路径
            song_id: 歌曲ID
            progress_tracker: 进度跟踪器

        Returns:
            是否上传成功
        """
        for attempt in range(self.max_retries):
            try:
                # 进度回调
                async def progress_callback(uploaded: int, total: int):
                    progress_tracker.update_song_progress(
                        song_id, uploaded, speed=(uploaded / (total or 1))
                    )
                    progress_tracker.show_progress()

                # 上传文件
                success = await self.quark_client.upload_file(
                    temp_path, quark_path, self.chunk_size, progress_callback
                )

                if success:
                    return True

            except QuarkException as e:
                self.logger.warning(f"上传到夸克网盘失败 (尝试 {attempt + 1}/{self.max_retries}): {e}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay)
                else:
                    raise

        return False

    async def _download_from_quark(self, quark_path: str, local_path: str,
                                  song_id: str, progress_tracker: ProgressTracker) -> bool:
        """
        从夸克网盘下载

        Args:
            quark_path: 夸克网盘文件路径
            local_path: 本地文件路径
            song_id: 歌曲ID
            progress_tracker: 进度跟踪器

        Returns:
            是否下载成功
        """
        for attempt in range(self.max_retries):
            try:
                # 进度回调
                async def progress_callback(downloaded: int, total: int):
                    progress_tracker.update_song_progress(
                        song_id, downloaded, speed=(downloaded / (total or 1))
                    )
                    progress_tracker.show_progress()

                # 下载文件
                success = await self.quark_client.download_file(
                    quark_path, local_path, self.chunk_size, progress_callback
                )

                if success:
                    # 验证文件
                    if os.path.exists(local_path):
                        file_size = os.path.getsize(local_path)
                        if file_size > 0:
                            self.logger.info(f"文件验证通过: {local_path} ({file_size} bytes)")
                            return True
                        else:
                            self.logger.warning(f"文件为空: {local_path}")
                    else:
                        self.logger.warning(f"文件不存在: {local_path}")

            except QuarkException as e:
                self.logger.warning(f"从夸克网盘下载失败 (尝试 {attempt + 1}/{self.max_retries}): {e}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay)
                else:
                    raise

        return False

    def save_resume_state(self, session_id: str, state: Dict):
        """
        保存断点续传状态

        Args:
            session_id: 会话ID
            state: 状态字典
        """
        try:
            self.resume_state[session_id] = state

            with open(self.resume_state_file, 'w', encoding='utf-8') as f:
                json.dump(self.resume_state, f, ensure_ascii=False, indent=2)

            self.logger.debug(f"保存断点状态: {session_id}")

        except Exception as e:
            self.logger.error(f"保存断点状态失败: {e}")

    def load_resume_state(self, session_id: str) -> Optional[Dict]:
        """
        加载断点续传状态

        Args:
            session_id: 会话ID

        Returns:
            状态字典
        """
        try:
            if not self.resume_state_file.exists():
                return None

            with open(self.resume_state_file, 'r', encoding='utf-8') as f:
                self.resume_state = json.load(f)

            return self.resume_state.get(session_id)

        except Exception as e:
            self.logger.error(f"加载断点状态失败: {e}")
            return None

    def cleanup_resume_state(self, session_id: str):
        """
        清理断点续传状态

        Args:
            session_id: 会话ID
        """
        try:
            if session_id in self.resume_state:
                del self.resume_state[session_id]

            with open(self.resume_state_file, 'w', encoding='utf-8') as f:
                json.dump(self.resume_state, f, ensure_ascii=False, indent=2)

            self.logger.debug(f"清理断点状态: {session_id}")

        except Exception as e:
            self.logger.error(f"清理断点状态失败: {e}")

    async def cleanup(self):
        """清理资源"""
        try:
            # 清理临时文件
            cleaned_count = PathUtils.clean_temp_files(self.temp_dir)
            if cleaned_count > 0:
                self.logger.info(f"清理了 {cleaned_count} 个临时文件")

        except Exception as e:
            self.logger.error(f"清理资源失败: {e}")