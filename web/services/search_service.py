"""
Search Service
搜索服务模块
"""

import asyncio
import sys
from pathlib import Path
from typing import Dict, List, Optional

# 添加项目根目录到Python路径
project_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(project_root))

from src.logger import ConfiguredLogger
from src.config_manager import ConfigManager
from src.gequhai_scraper import GequhaiScraper


class SearchService:
    """搜索服务类"""

    def __init__(self):
        """初始化搜索服务"""
        self.logger = ConfiguredLogger.get_instance()
        self.config_manager = None
        self.scraper = None
        self.initialized = False

        # 事件循环管理
        self.loop = None
        self.loop_thread = None

    async def initialize(self):
        """
        异步初始化搜索服务

        Returns:
            是否初始化成功
        """
        try:
            if self.initialized:
                return True

            self.logger.info("初始化搜索服务...")

            # 加载配置
            self.config_manager = ConfigManager("config/config.json")
            config = self.config_manager.load_config()

            # 初始化爬虫
            self.scraper = GequhaiScraper(self.logger, config)
            await self.scraper.__aenter__()

            self.initialized = True
            self.logger.info("搜索服务初始化成功")
            return True

        except Exception as e:
            self.logger.error(f"搜索服务初始化失败: {e}")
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
        return future.result(timeout=60)  # 1分钟超时

    # ==================== 搜索功能 ====================

    async def search_artist(self, keyword: str) -> List[Dict]:
        """
        搜索歌手

        Args:
            keyword: 搜索关键词

        Returns:
            歌手信息列表
        """
        try:
            # 确保初始化
            if not self.initialized:
                await self.initialize()

            # 搜索歌手
            artists = await self.scraper.search_artist(keyword)

            # 格式化结果
            formatted_results = []
            for artist in artists:
                formatted_results.append({
                    'id': artist.get('id', ''),
                    'name': artist.get('name', ''),
                    'song_count': artist.get('song_count', 0),
                    'avatar': artist.get('avatar', '')
                })

            self.logger.info(f"搜索歌手 '{keyword}' 找到 {len(formatted_results)} 个结果")

            return formatted_results

        except Exception as e:
            self.logger.error(f"搜索歌手失败: {e}")
            return []

    async def get_artist_songs(self, artist_id: str) -> List[Dict]:
        """
        获取歌手的歌曲列表

        Args:
            artist_id: 歌手ID

        Returns:
            歌曲信息列表
        """
        try:
            # 确保初始化
            if not self.initialized:
                await self.initialize()

            # 获取歌曲列表
            songs = await self.scraper.get_artist_songs(artist_id)

            # 格式化结果
            formatted_results = []
            for song in songs:
                formatted_results.append({
                    'id': song.get('id', ''),
                    'title': song.get('title', ''),
                    'artist': song.get('artist', ''),
                    'album': song.get('album', ''),
                    'duration': song.get('duration', ''),
                    'url': song.get('url', '')
                })

            self.logger.info(f"获取歌手 {artist_id} 的 {len(formatted_results)} 首歌曲")

            return formatted_results

        except Exception as e:
            self.logger.error(f"获取歌手歌曲列表失败: {e}")
            return []

    async def get_song_info(self, song_id: str) -> Optional[Dict]:
        """
        获取歌曲信息

        Args:
            song_id: 歌曲ID

        Returns:
            歌曲信息字典
        """
        try:
            # 确保初始化
            if not self.initialized:
                await self.initialize()

            # 获取下载信息
            download_info = await self.scraper.get_song_download_info(song_id)

            if download_info:
                return {
                    'id': song_id,
                    'download_url': download_info.get('url', ''),
                    'filename': download_info.get('filename', ''),
                    'size': download_info.get('size', 0),
                    'format': download_info.get('format', 'mp3')
                }

            return None

        except Exception as e:
            self.logger.error(f"获取歌曲信息失败: {e}")
            return None

    async def get_popular_artists(self, limit: int = 10) -> List[Dict]:
        """
        获取热门歌手（模拟数据）

        Args:
            limit: 数量限制

        Returns:
            歌手信息列表
        """
        # 这里可以返回一些热门歌手作为推荐
        # 实际实现可能需要根据网站API调整
        popular_artists = [
            {'id': '1', 'name': '周杰伦', 'song_count': 300, 'avatar': ''},
            {'id': '2', 'name': '林俊杰', 'song_count': 250, 'avatar': ''},
            {'id': '3', 'name': '陈奕迅', 'song_count': 280, 'avatar': ''},
            {'id': '4', 'name': '邓紫棋', 'song_count': 150, 'avatar': ''},
            {'id': '5', 'name': '薛之谦', 'song_count': 120, 'avatar': ''},
            {'id': '6', 'name': '张杰', 'song_count': 180, 'avatar': ''},
            {'id': '7', 'name': '李荣浩', 'song_count': 100, 'avatar': ''},
            {'id': '8', 'name': '毛不易', 'song_count': 90, 'avatar': ''},
            {'id': '9', 'name': '华晨宇', 'song_count': 80, 'avatar': ''},
            {'id': '10', 'name': '周深', 'song_count': 110, 'avatar': ''},
        ]

        return popular_artists[:limit]

    async def search_songs(self, keyword: str, artist_id: Optional[str] = None) -> List[Dict]:
        """
        搜索歌曲

        Args:
            keyword: 搜索关键词
            artist_id: 歌手ID（可选，限制搜索范围）

        Returns:
            歌曲信息列表
        """
        try:
            # 确保初始化
            if not self.initialized:
                await self.initialize()

            # 如果指定了歌手ID，获取该歌手的所有歌曲并筛选
            if artist_id:
                songs = await self.scraper.get_artist_songs(artist_id)

                # 根据关键词筛选
                keyword_lower = keyword.lower()
                filtered_songs = []
                for song in songs:
                    title = song.get('title', '').lower()
                    album = song.get('album', '').lower()

                    if keyword_lower in title or keyword_lower in album:
                        filtered_songs.append(song)

                songs = filtered_songs

            else:
                # 否则，先搜索歌手，然后获取他们的歌曲
                artists = await self.scraper.search_artist(keyword)

                songs = []
                for artist in artists[:3]:  # 限制前3个歌手
                    artist_songs = await self.scraper.get_artist_songs(artist['id'])
                    songs.extend(artist_songs)

            # 格式化结果
            formatted_results = []
            for song in songs[:50]:  # 限制最多50首
                formatted_results.append({
                    'id': song.get('id', ''),
                    'title': song.get('title', ''),
                    'artist': song.get('artist', ''),
                    'album': song.get('album', ''),
                    'duration': song.get('duration', ''),
                    'url': song.get('url', '')
                })

            self.logger.info(f"搜索歌曲 '{keyword}' 找到 {len(formatted_results)} 个结果")

            return formatted_results

        except Exception as e:
            self.logger.error(f"搜索歌曲失败: {e}")
            return []

    async def cleanup(self):
        """清理资源"""
        try:
            if self.scraper:
                await self.scraper.close()

            if self.loop and not self.loop.is_closed():
                self.loop.call_soon_threadsafe(self.loop.stop)

            self.logger.info("搜索服务资源清理完成")

        except Exception as e:
            self.logger.error(f"资源清理失败: {e}")


# 创建单例实例
search_service = SearchService()


import threading