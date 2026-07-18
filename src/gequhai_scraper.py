import asyncio
import aiohttp
import random
import time
from typing import Optional, List, Dict
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse


class ScraperException(Exception):
    """爬虫异常类"""
    pass


class GequhaiScraper:
    """歌曲海网站爬虫"""

    BASE_URL = "https://www.gequhai.com"
    SEARCH_URL = f"{BASE_URL}/search"
    SEARCH_API_URL = f"{BASE_URL}/api/search"
    ARTIST_URL = f"{BASE_URL}/artist"
    DOWNLOAD_API_URL = f"{BASE_URL}/api/download"

    def __init__(self, logger, config: Optional[Dict] = None):
        """
        初始化爬虫

        Args:
            logger: 日志记录器
            config: 配置字典
        """
        self.logger = logger
        self.config = config or {}
        self.session = None

        # 从配置获取设置
        scraper_config = self.config.get('scraper', {})
        self.request_delay = scraper_config.get('request_delay', 1)
        self.user_agents = scraper_config.get('user_agents', [])
        self.timeout = self.config.get('download', {}).get('timeout', 30)

    async def __aenter__(self):
        """异步上下文管理器入口"""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=self.timeout),
            headers=self._get_default_headers()
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        if self.session:
            await self.session.close()

    def _get_default_headers(self) -> Dict[str, str]:
        """获取默认请求头"""
        user_agent = random.choice(self.user_agents) if self.user_agents else "Mozilla/5.0"

        return {
            'User-Agent': user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Referer': self.BASE_URL
        }

    def _get_random_delay(self) -> float:
        """获取随机延迟"""
        if self.request_delay > 0:
            return random.uniform(self.request_delay * 0.5, self.request_delay * 1.5)
        return 0

    async def _make_request(self, url: str, method: str = 'GET',
                           params: Optional[Dict] = None,
                           data: Optional[Dict] = None,
                           headers: Optional[Dict] = None) -> Optional[aiohttp.ClientResponse]:
        """
        发送HTTP请求

        Args:
            url: 请求URL
            method: 请求方法
            params: 查询参数
            data: 请求数据
            headers: 请求头

        Returns:
            响应对象

        Raises:
            ScraperException: 请求失败
        """
        # 添加随机延迟
        delay = self._get_random_delay()
        if delay > 0:
            await asyncio.sleep(delay)

        request_headers = headers or self._get_default_headers()

        try:
            if method.upper() == 'GET':
                async with self.session.get(url, params=params, headers=request_headers) as response:
                    return response
            elif method.upper() == 'POST':
                async with self.session.post(url, params=params, json=data, headers=request_headers) as response:
                    return response
            else:
                raise ScraperException(f"不支持的请求方法: {method}")

        except asyncio.TimeoutError:
            raise ScraperException(f"请求超时: {url}")
        except aiohttp.ClientError as e:
            raise ScraperException(f"网络请求失败: {e}")
        except Exception as e:
            raise ScraperException(f"请求异常: {e}")

    async def search_artist(self, artist_name: str) -> List[Dict]:
        """
        搜索歌手

        Args:
            artist_name: 歌手名称

        Returns:
            歌手信息列表，每个元素包含:
                - id: 歌手ID
                - name: 歌手名称
                - song_count: 歌曲数量
                - avatar: 头像链接
        """
        try:
            self.logger.info(f"搜索歌手: {artist_name}")

            # 尝试API搜索
            params = {
                'keyword': artist_name,
                'type': 'artist'
            }

            response = await self._make_request(self.SEARCH_API_URL, 'GET', params=params)

            if response and response.status == 200:
                try:
                    data = await response.json()
                    if data.get('code') == 200 and 'data' in data:
                        artists = data['data'].get('artists', [])
                        if artists:
                            self.logger.info(f"找到 {len(artists)} 个歌手")
                            return artists
                except Exception:
                    pass

            # 如果API失败，尝试页面解析
            html = await response.text() if response else ""
            soup = BeautifulSoup(html, 'html.parser')

            artists = []
            artist_elements = soup.find_all('div', class_='artist-item')

            for element in artist_elements[:10]:  # 限制结果数量
                try:
                    name_elem = element.find('a', class_='artist-name')
                    if name_elem:
                        artist_url = name_elem.get('href', '')
                        artist_id = self._extract_id_from_url(artist_url)

                        artists.append({
                            'id': artist_id,
                            'name': name_elem.text.strip(),
                            'song_count': 0,
                            'avatar': ''
                        })
                except Exception:
                    continue

            if artists:
                self.logger.info(f"通过页面解析找到 {len(artists)} 个歌手")
            else:
                self.logger.warning(f"未找到歌手: {artist_name}")

            return artists

        except ScraperException as e:
            self.logger.error(f"搜索歌手失败: {e}")
            return []
        except Exception as e:
            self.logger.error(f"搜索歌手异常: {e}")
            return []

    async def get_artist_songs(self, artist_id: str) -> List[Dict]:
        """
        获取歌手的所有歌曲

        Args:
            artist_id: 歌手ID

        Returns:
            歌曲信息列表，每个元素包含:
                - id: 歌曲ID
                - title: 歌曲名称
                - artist: 歌手名称
                - album: 专辑名称
                - duration: 时长
                - size: 文件大小
                - url: 下载链接
        """
        try:
            self.logger.info(f"获取歌手歌曲列表: {artist_id}")

            songs = []
            page = 1

            while True:
                # 构建歌手页面URL
                artist_page_url = f"{self.ARTIST_URL}/{artist_id}"
                if page > 1:
                    artist_page_url += f"?page={page}"

                response = await self._make_request(artist_page_url, 'GET')

                if not response or response.status != 200:
                    break

                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')

                # 解析歌曲列表
                song_elements = soup.find_all('div', class_='song-item')

                if not song_elements:
                    break

                for element in song_elements:
                    try:
                        song = self._parse_song_element(element)
                        if song and song.get('url'):
                            songs.append(song)
                    except Exception:
                        continue

                # 检查是否有下一页
                next_page = soup.find('a', class_='next-page')
                if not next_page or 'disabled' in next_page.get('class', []):
                    break

                page += 1

            self.logger.info(f"获取到 {len(songs)} 首歌曲")
            return songs

        except ScraperException as e:
            self.logger.error(f"获取歌手歌曲列表失败: {e}")
            return []
        except Exception as e:
            self.logger.error(f"获取歌手歌曲列表异常: {e}")
            return []

    def _parse_song_element(self, element) -> Optional[Dict]:
        """
        解析歌曲元素

        Args:
            element: BeautifulSoup元素

        Returns:
            歌曲信息字典
        """
        try:
            # 获取歌曲链接
            link_elem = element.find('a', class_='song-title')
            if not link_elem:
                return None

            song_url = link_elem.get('href', '')
            if not song_url:
                return None

            song_id = self._extract_id_from_url(song_url)
            song_title = link_elem.text.strip()

            # 获取歌手名称
            artist_elem = element.find('span', class_='artist-name')
            artist_name = artist_elem.text.strip() if artist_elem else ''

            # 获取专辑名称
            album_elem = element.find('span', class_='album-name')
            album_name = album_elem.text.strip() if album_elem else ''

            # 获取时长
            duration_elem = element.find('span', class_='duration')
            duration = duration_elem.text.strip() if duration_elem else ''

            # 构建下载链接
            download_url = self._build_download_url(song_id)

            return {
                'id': song_id,
                'title': song_title,
                'artist': artist_name,
                'album': album_name,
                'duration': duration,
                'url': download_url
            }

        except Exception:
            return None

    async def get_song_download_info(self, song_id: str) -> Optional[Dict]:
        """
        获取歌曲下载信息

        Args:
            song_id: 歌曲ID

        Returns:
            下载信息字典，包含:
                - url: 下载链接
                - filename: 文件名
                - size: 文件大小
                - format: 文件格式
        """
        try:
            self.logger.debug(f"获取歌曲下载信息: {song_id}")

            # 构建下载API URL
            download_url = self._build_download_url(song_id)

            response = await self._make_request(download_url, 'GET')

            if not response or response.status != 200:
                return None

            # 尝试解析JSON响应
            try:
                data = await response.json()
                if data.get('code') == 200 and 'data' in data:
                    download_data = data['data']

                    return {
                        'url': download_data.get('download_url', ''),
                        'filename': download_data.get('filename', ''),
                        'size': download_data.get('size', 0),
                        'format': download_data.get('format', 'mp3')
                    }
            except Exception:
                pass

            # 如果JSON解析失败，尝试解析页面
            html = await response.text()
            soup = BeautifulSoup(html, 'html.parser')

            # 查找下载链接
            download_link = soup.find('a', class_='download-link')
            if download_link:
                url = download_link.get('href', '')
                return {
                    'url': url,
                    'filename': download_link.text.strip(),
                    'size': 0,
                    'format': 'mp3'
                }

            return None

        except ScraperException as e:
            self.logger.error(f"获取歌曲下载信息失败: {e}")
            return None
        except Exception as e:
            self.logger.error(f"获取歌曲下载信息异常: {e}")
            return None

    async def download_to_temp(self, download_url: str, temp_path: str,
                              chunk_size: int = 8192,
                              progress_callback=None) -> bool:
        """
        下载文件到临时目录

        Args:
            download_url: 下载链接
            temp_path: 临时文件路径
            chunk_size: 下载块大小
            progress_callback: 进度回调函数 (downloaded, total)

        Returns:
            是否下载成功
        """
        try:
            self.logger.debug(f"下载到临时目录: {temp_path}")

            response = await self._make_request(download_url, 'GET')

            if not response or response.status != 200:
                self.logger.error(f"下载失败，状态码: {response.status if response else 'None'}")
                return False

            # 获取文件总大小
            total_size = int(response.headers.get('Content-Length', 0))

            # 写入临时文件
            downloaded = 0
            with open(temp_path, 'wb') as f:
                async for chunk in response.content.iter_chunked(chunk_size):
                    f.write(chunk)
                    downloaded += len(chunk)

                    if progress_callback:
                        await progress_callback(downloaded, total_size)

            self.logger.debug(f"下载完成: {temp_path} ({downloaded} bytes)")
            return True

        except ScraperException as e:
            self.logger.error(f"下载到临时目录失败: {e}")
            return False
        except Exception as e:
            self.logger.error(f"下载到临时目录异常: {e}")
            return False

    def _extract_id_from_url(self, url: str) -> str:
        """
        从URL中提取ID

        Args:
            url: URL字符串

        Returns:
            提取的ID
        """
        try:
            # 从URL路径中提取最后一段
            path = urlparse(url).path
            return path.rstrip('/').split('/')[-1]
        except Exception:
            return ""

    def _build_download_url(self, song_id: str) -> str:
        """
        构建下载URL

        Args:
            song_id: 歌曲ID

        Returns:
            下载URL
        """
        return f"{self.DOWNLOAD_API_URL}/{song_id}"

    def _is_mp3_url(self, url: str) -> bool:
        """
        检查URL是否为MP3文件

        Args:
            url: URL字符串

        Returns:
            是否为MP3文件
        """
        return url.lower().endswith('.mp3')

    async def filter_mp3_songs(self, songs: List[Dict]) -> List[Dict]:
        """
        筛选MP3格式的歌曲

        Args:
            songs: 歌曲列表

        Returns:
            MP3歌曲列表
        """
        mp3_songs = []

        for song in songs:
            song_url = song.get('url', '')
            if self._is_mp3_url(song_url) or song.get('format', '').lower() == 'mp3':
                mp3_songs.append(song)
            else:
                self.logger.debug(f"跳过非MP3歌曲: {song.get('title', '')}")

        self.logger.info(f"筛选后保留 {len(mp3_songs)} 首MP3歌曲")
        return mp3_songs

    async def close(self):
        """关闭会话"""
        if self.session:
            await self.session.close()