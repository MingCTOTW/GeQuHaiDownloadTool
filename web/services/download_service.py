"""
Download Service
下载服务模块
"""

import asyncio
import os
import sys
import uuid
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from collections import defaultdict

# 添加项目根目录到Python路径
project_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(project_root))

from src.logger import ConfiguredLogger
from src.config_manager import ConfigManager
from src.quark_client import QuarkClient
from src.gequhai_scraper import GequhaiScraper
from src.download_manager import DownloadManager
from web.models.download_record import db, DownloadRecord


class DownloadService:
    """下载服务类"""

    def __init__(self):
        """初始化下载服务"""
        self.logger = ConfiguredLogger.get_instance()
        self.config_manager = None
        self.quark_client = None
        self.scraper = None
        self.download_manager = None
        self.initialized = False

        # 任务管理
        self.active_tasks: Dict[str, dict] = {}
        self.task_locks: Dict[str, threading.Lock] = defaultdict(threading.Lock)

        # 事件循环管理（用于在线程中运行async代码）
        self.loop = None
        self.loop_thread = None

        # WebSocket发射器（在app.py中设置）
        self.socketio_emit = None

    async def initialize(self):
        """
        异步初始化下载服务

        Returns:
            是否初始化成功
        """
        try:
            if self.initialized:
                return True

            self.logger.info("初始化下载服务...")

            # 加载配置
            self.config_manager = ConfigManager("config/config.json")
            config = self.config_manager.load_config()

            # 获取夸克网盘凭据
            username, password, _ = self.config_manager.get_quark_credentials()

            # 初始化夸克网盘客户端
            self.quark_client = QuarkClient(username, password, self.logger)
            if not await self.quark_client.login():
                raise Exception("夸克网盘登录失败")

            # 初始化爬虫
            self.scraper = GequhaiScraper(self.logger, config)
            await self.scraper.__aenter__()

            # 初始化下载管理器
            self.download_manager = DownloadManager(
                self.quark_client,
                self.scraper,
                self.config_manager,
                self.logger
            )

            self.initialized = True
            self.logger.info("下载服务初始化成功")
            return True

        except Exception as e:
            self.logger.error(f"下载服务初始化失败: {e}")
            return False

    def _ensure_event_loop(self):
        """
        确保事件循环存在
        """
        if self.loop is None or self.loop.is_closed():
            self.loop = asyncio.new_event_loop()
            self.loop_thread = threading.Thread(target=self._run_event_loop, daemon=True)
            self.loop_thread.start()

    def _run_event_loop(self):
        """
        在后台线程中运行事件循环
        """
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def _run_async(self, coro):
        """
        在后台线程中运行异步代码

        Args:
            coro: 协程对象

        Returns:
            运行结果
        """
        self._ensure_event_loop()
        future = asyncio.run_coroutine_threadsafe(coro, self.loop)
        return future.result(timeout=300)  # 5分钟超时

    # ==================== 任务管理 ====================

    def _generate_task_id(self) -> str:
        """
        生成任务ID

        Returns:
            任务ID
        """
        return str(uuid.uuid4())

    def add_artist_download_task(self, artist_id: str, artist_name: str,
                                 song_ids: Optional[List[str]] = None) -> str:
        """
        添加歌手下载任务

        Args:
            artist_id: 歌手ID
            artist_name: 歌手名称
            song_ids: 要下载的歌曲ID列表（可选）

        Returns:
            任务ID
        """
        task_id = self._generate_task_id()

        # 在后台线程中执行下载
        def download_worker():
            try:
                self._run_async(self._download_artist_worker(
                    task_id, artist_id, artist_name, song_ids
                ))
            except Exception as e:
                self.logger.error(f"下载任务异常: {e}")
                self._handle_task_error(task_id, str(e))

        # 启动下载线程
        thread = threading.Thread(target=download_worker, daemon=True)
        thread.start()

        # 保存任务信息
        self.active_tasks[task_id] = {
            'type': 'artist',
            'artist_id': artist_id,
            'artist_name': artist_name,
            'song_ids': song_ids,
            'thread': thread,
            'start_time': datetime.utcnow()
        }

        self.logger.info(f"添加歌手下载任务: {task_id} - {artist_name}")

        return task_id

    async def _download_artist_worker(self, task_id: str, artist_id: str,
                                     artist_name: str, song_ids: Optional[List[str]]):
        """
        歌手下载工作协程

        Args:
            task_id: 任务ID
            artist_id: 歌手ID
            artist_name: 歌手名称
            song_ids: 歌曲ID列表
        """
        try:
            # 确保初始化
            if not self.initialized:
                await self.initialize()

            # 获取歌曲列表
            songs = await self.scraper.get_artist_songs(artist_id)

            if song_ids:
                # 过滤指定的歌曲
                songs = [song for song in songs if song['id'] in song_ids]

            if not songs:
                raise Exception(f"未找到歌手 {artist_name} 的歌曲")

            # 筛选MP3歌曲
            mp3_songs = await self.scraper.filter_mp3_songs(songs)

            if not mp3_songs:
                raise Exception(f"未找到歌手 {artist_name} 的MP3歌曲")

            self.logger.info(f"开始下载歌手 {artist_name} 的 {len(mp3_songs)} 首歌曲")

            # 下载每首歌曲
            for song in mp3_songs:
                song_task_id = self._generate_task_id()

                try:
                    # 创建下载记录
                    record = DownloadRecord.create(
                        task_id=song_task_id,
                        artist_name=artist_name,
                        song_name=song['title'],
                        song_id=song['id']
                    )
                    db.session.add(record)
                    db.session.commit()

                    # 下载歌曲
                    await self._download_single_song(
                        song_task_id, song, artist_name, record
                    )

                except Exception as e:
                    self.logger.error(f"下载歌曲失败: {song['title']} - {e}")
                    if record:
                        record.mark_failed(str(e))
                        db.session.commit()

            # 广播完成事件
            if self.socketio_emit:
                from web.routes.websocket import broadcast_task_completed
                broadcast_task_completed(task_id, {
                    'artist_name': artist_name,
                    'total_songs': len(mp3_songs),
                    'completed_time': datetime.utcnow().isoformat()
                })

            # 更新统计信息
            if self.socketio_emit:
                from web.routes.websocket import broadcast_statistics_update
                broadcast_statistics_update()

        except Exception as e:
            self.logger.error(f"歌手下载任务失败: {e}")
            if self.socketio_emit:
                from web.routes.websocket import broadcast_task_failed
                broadcast_task_failed(task_id, {
                    'error_message': str(e),
                    'failed_time': datetime.utcnow().isoformat()
                })

    async def _download_single_song(self, task_id: str, song: dict,
                                   artist_name: str, record: DownloadRecord):
        """
        下载单首歌曲

        Args:
            task_id: 任务ID
            song: 歌曲信息
            artist_name: 歌手名称
            record: 数据库记录
        """
        try:
            # 标记为下载中
            record.mark_downloading()
            db.session.commit()

            # 广播进度更新
            if self.socketio_emit:
                from web.routes.websocket import broadcast_progress_update
                broadcast_progress_update(task_id, {
                    'status': 'downloading',
                    'progress': 0,
                    'download_speed': 0
                })

            # 获取下载信息
            download_info = await self.scraper.get_song_download_info(song['id'])
            if not download_info:
                raise Exception("获取下载信息失败")

            download_url = download_info.get('url', '')
            if not download_url:
                raise Exception("未获取到下载链接")

            # 获取文件大小
            file_size = download_info.get('size', 0)
            if file_size:
                record.file_size = file_size

            # 创建临时文件
            temp_filename = f"temp_{song['id']}.mp3"
            temp_path = os.path.join(self.download_manager.temp_dir, temp_filename)

            # 下载到临时目录
            download_success = await self._download_with_progress(
                download_url, temp_path, record, task_id
            )

            if not download_success:
                raise Exception("下载到临时目录失败")

            # 上传到夸克网盘
            quark_path = f"{self.download_manager.quark_base_path}/{artist_name}/{song['title']}.mp3"
            record.mark_uploading()
            db.session.commit()

            if self.socketio_emit:
                from web.routes.websocket import broadcast_progress_update
                broadcast_progress_update(task_id, {
                    'status': 'uploading',
                    'progress': 0
                })

            upload_success = await self._upload_to_quark(temp_path, quark_path)

            if not upload_success:
                raise Exception("上传到夸克网盘失败")

            # 标记完成
            local_path = os.path.join(self.download_manager.download_dir,
                                      f"{artist_name} - {song['title']}.mp3")
            record.mark_completed(local_path=local_path, quark_path=quark_path)
            db.session.commit()

            # 广播完成事件
            if self.socketio_emit:
                from web.routes.websocket import broadcast_progress_update
                broadcast_progress_update(task_id, {
                    'status': 'completed',
                    'progress': 100
                })

                from web.routes.websocket import broadcast_task_completed
                broadcast_task_completed(task_id, record.to_dict())

            # 清理临时文件
            try:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            except Exception as e:
                self.logger.warning(f"清理临时文件失败: {e}")

            self.logger.info(f"下载完成: {song['title']}")

        except Exception as e:
            self.logger.error(f"下载歌曲失败: {song['title']} - {e}")
            record.mark_failed(str(e))
            db.session.commit()

            # 广播失败事件
            if self.socketio_emit:
                from web.routes.websocket import broadcast_task_failed
                broadcast_task_failed(task_id, {
                    'error_message': str(e),
                    'song_name': song['title']
                })

    async def _download_with_progress(self, download_url: str, temp_path: str,
                                     record: DownloadRecord, task_id: str) -> bool:
        """
        带进度的下载

        Args:
            download_url: 下载链接
            temp_path: 临时文件路径
            record: 数据库记录
            task_id: 任务ID

        Returns:
            是否下载成功
        """
        try:
            async def progress_callback(downloaded: int, total: int):
                """进度回调"""
                progress = (downloaded / total * 100) if total > 0 else 0
                speed = downloaded / (downloaded / total or 1) if total > 0 else 0

                record.update_progress(progress, downloaded, speed)
                db.session.commit()

                if self.socketio_emit:
                    from web.routes.websocket import broadcast_progress_update
                    broadcast_progress_update(task_id, {
                        'status': 'downloading',
                        'progress': progress,
                        'download_speed': speed,
                        'downloaded_bytes': downloaded,
                        'file_size': total
                    })

            # 下载文件
            success = await self.scraper.download_to_temp(
                download_url, temp_path, self.download_manager.chunk_size, progress_callback
            )

            return success

        except Exception as e:
            self.logger.error(f"下载失败: {e}")
            return False

    async def _upload_to_quark(self, temp_path: str, quark_path: str) -> bool:
        """
        上传到夸克网盘

        Args:
            temp_path: 临时文件路径
            quark_path: 夸克路径

        Returns:
            是否上传成功
        """
        try:
            async def progress_callback(uploaded: int, total: int):
                """进度回调"""
                pass  # 上传进度可以在这里实现

            success = await self.quark_client.upload_file(
                temp_path, quark_path, self.download_manager.chunk_size, progress_callback
            )

            return success

        except Exception as e:
            self.logger.error(f"上传到夸克网盘失败: {e}")
            return False

    def add_song_download_task(self, song_id: str, song_name: str,
                              artist_name: str) -> str:
        """
        添加单曲下载任务

        Args:
            song_id: 歌曲ID
            song_name: 歌曲名称
            artist_name: 歌手名称

        Returns:
            任务ID
        """
        task_id = self._generate_task_id()

        # 创建下载记录
        record = DownloadRecord.create(
            task_id=task_id,
            artist_name=artist_name,
            song_name=song_name,
            song_id=song_id
        )
        db.session.add(record)
        db.session.commit()

        # 在后台线程中执行下载
        def download_worker():
            try:
                self._run_async(self._download_single_song(
                    task_id,
                    {'id': song_id, 'title': song_name},
                    artist_name,
                    record
                ))
            except Exception as e:
                self.logger.error(f"下载任务异常: {e}")
                self._handle_task_error(task_id, str(e))

        # 启动下载线程
        thread = threading.Thread(target=download_worker, daemon=True)
        thread.start()

        # 保存任务信息
        self.active_tasks[task_id] = {
            'type': 'song',
            'song_id': song_id,
            'song_name': song_name,
            'artist_name': artist_name,
            'thread': thread,
            'start_time': datetime.utcnow()
        }

        self.logger.info(f"添加单曲下载任务: {task_id} - {song_name}")

        return task_id

    def _handle_task_error(self, task_id: str, error_message: str):
        """
        处理任务错误

        Args:
            task_id: 任务ID
            error_message: 错误信息
        """
        # 更新数据库记录
        record = DownloadRecord.get_by_task_id(task_id)
        if record:
            record.mark_failed(error_message)
            db.session.commit()

        # 广播失败事件
        if self.socketio_emit:
            from web.routes.websocket import broadcast_task_failed
            broadcast_task_failed(task_id, {
                'error_message': error_message,
                'failed_time': datetime.utcnow().isoformat()
            })

    # ==================== 任务控制 ====================

    def pause_task(self, task_id: str) -> bool:
        """
        暂停任务

        Args:
            task_id: 任务ID

        Returns:
            是否成功
        """
        try:
            record = DownloadRecord.get_by_task_id(task_id)
            if not record:
                return False

            if record.status not in ['downloading', 'uploading']:
                return False

            # 更新状态
            record.status = 'paused'
            db.session.commit()

            self.logger.info(f"任务已暂停: {task_id}")
            return True

        except Exception as e:
            self.logger.error(f"暂停任务失败: {e}")
            return False

    def resume_task(self, task_id: str) -> bool:
        """
        恢复任务

        Args:
            task_id: 任务ID

        Returns:
            是否成功
        """
        try:
            record = DownloadRecord.get_by_task_id(task_id)
            if not record:
                return False

            if record.status != 'paused':
                return False

            # 更新状态
            record.status = 'pending'
            db.session.commit()

            self.logger.info(f"任务已恢复: {task_id}")
            return True

        except Exception as e:
            self.logger.error(f"恢复任务失败: {e}")
            return False

    def cancel_task(self, task_id: str) -> bool:
        """
        取消任务

        Args:
            task_id: 任务ID

        Returns:
            是否成功
        """
        try:
            record = DownloadRecord.get_by_task_id(task_id)
            if not record:
                return False

            if record.status in ['completed', 'failed', 'cancelled']:
                return False

            # 更新状态
            record.mark_cancelled()
            db.session.commit()

            # 如果任务在active_tasks中，移除它
            if task_id in self.active_tasks:
                del self.active_tasks[task_id]

            self.logger.info(f"任务已取消: {task_id}")
            return True

        except Exception as e:
            self.logger.error(f"取消任务失败: {e}")
            return False

    async def cleanup(self):
        """清理资源"""
        try:
            if self.download_manager:
                await self.download_manager.cleanup()

            if self.scraper:
                await self.scraper.close()

            if self.quark_client:
                await self.quark_client.close()

            if self.loop and not self.loop.is_closed():
                self.loop.call_soon_threadsafe(self.loop.stop)

            self.logger.info("下载服务资源清理完成")

        except Exception as e:
            self.logger.error(f"资源清理失败: {e}")


# 创建单例实例
download_service = DownloadService()