import time
import sys
from typing import Optional, List, Dict
from dataclasses import dataclass, field


@dataclass
class SongProgress:
    """单个歌曲的进度信息"""
    song_id: str
    song_name: str
    status: str = "pending"  # pending, downloading, uploading, completed, failed
    downloaded_bytes: int = 0
    total_bytes: int = 0
    speed: float = 0.0
    error_message: Optional[str] = None


class ProgressTracker:
    """进度跟踪和显示类"""

    def __init__(self, total_songs: int, show_progress_bar: bool = True):
        """
        初始化进度跟踪器

        Args:
            total_songs: 总歌曲数
            show_progress_bar: 是否显示进度条
        """
        self.total_songs = total_songs
        self.completed_songs = 0
        self.failed_songs = 0
        self.current_song: Optional[SongProgress] = None
        self.start_time = time.time()
        self.song_progresses: Dict[str, SongProgress] = {}
        self.show_progress_bar = show_progress_bar

        # 速度统计
        self.speed_history: List[float] = []
        self.max_history_size = 10

    def add_song(self, song_id: str, song_name: str, total_bytes: int = 0):
        """
        添加歌曲到进度跟踪

        Args:
            song_id: 歌曲ID
            song_name: 歌曲名称
            total_bytes: 歌曲总大小
        """
        self.song_progresses[song_id] = SongProgress(
            song_id=song_id,
            song_name=song_name,
            total_bytes=total_bytes
        )

    def set_current_song(self, song_id: str):
        """
        设置当前正在处理的歌曲

        Args:
            song_id: 歌曲ID
        """
        if song_id in self.song_progresses:
            self.current_song = self.song_progresses[song_id]

    def update_song_progress(self, song_id: str, downloaded_bytes: int,
                           status: Optional[str] = None,
                           speed: Optional[float] = None):
        """
        更新歌曲进度

        Args:
            song_id: 歌曲ID
            downloaded_bytes: 已下载字节数
            status: 状态
            speed: 速度（字节/秒）
        """
        if song_id not in self.song_progresses:
            return

        song = self.song_progresses[song_id]
        song.downloaded_bytes = downloaded_bytes

        if status:
            song.status = status

        if speed is not None:
            song.speed = speed
            self._update_speed_history(speed)

    def mark_song_completed(self, song_id: str):
        """
        标记歌曲下载完成

        Args:
            song_id: 歌曲ID
        """
        if song_id in self.song_progresses:
            song = self.song_progresses[song_id]
            song.status = "completed"
            song.downloaded_bytes = song.total_bytes
            self.completed_songs += 1

    def mark_song_failed(self, song_id: str, error_message: str):
        """
        标记歌曲下载失败

        Args:
            song_id: 歌曲ID
            error_message: 错误信息
        """
        if song_id in self.song_progresses:
            song = self.song_progresses[song_id]
            song.status = "failed"
            song.error_message = error_message
            self.failed_songs += 1

    def _update_speed_history(self, speed: float):
        """更新速度历史记录"""
        self.speed_history.append(speed)
        if len(self.speed_history) > self.max_history_size:
            self.speed_history.pop(0)

    def get_average_speed(self) -> float:
        """
        获取平均速度

        Returns:
            平均速度（字节/秒）
        """
        if not self.speed_history:
            return 0.0
        return sum(self.speed_history) / len(self.speed_history)

    def get_overall_progress(self) -> float:
        """
        获取总体进度百分比

        Returns:
            总体进度（0-100）
        """
        if self.total_songs == 0:
            return 0.0
        return (self.completed_songs / self.total_songs) * 100

    def get_elapsed_time(self) -> float:
        """
        获取已用时间

        Returns:
            已用时间（秒）
        """
        return time.time() - self.start_time

    def estimate_remaining_time(self) -> float:
        """
        估算剩余时间

        Returns:
            剩余时间（秒）
        """
        if self.completed_songs == 0 or self.total_songs <= self.completed_songs:
            return 0.0

        avg_speed = self.get_average_speed()
        if avg_speed <= 0:
            return 0.0

        remaining_songs = self.total_songs - self.completed_songs
        avg_time_per_song = self.get_elapsed_time() / self.completed_songs

        return remaining_songs * avg_time_per_song

    def get_status_emoji(self, status: str) -> str:
        """根据状态获取表情符号"""
        emoji_map = {
            "pending": "⏳",
            "downloading": "⬇️",
            "uploading": "⬆️",
            "completed": "✅",
            "failed": "❌"
        }
        return emoji_map.get(status, "❓")

    def format_size(self, size_bytes: int) -> str:
        """格式化文件大小"""
        from .utils import StringFormatter
        return StringFormatter.format_file_size(size_bytes)

    def format_speed(self, speed: float) -> str:
        """格式化速度"""
        from .utils import StringFormatter
        return StringFormatter.format_speed(speed)

    def format_time(self, seconds: float) -> str:
        """格式化时间"""
        from .utils import StringFormatter
        return StringFormatter.format_duration(int(seconds))

    def show_progress(self):
        """显示进度信息"""
        if not self.show_progress_bar:
            return

        # 清除当前行
        sys.stdout.write('\r' + ' ' * 100 + '\r')
        sys.stdout.flush()

        # 构建进度条
        progress = self.get_overall_progress()
        completed = int(progress / 2)  # 50个字符的进度条
        progress_bar = '█' * completed + '░' * (50 - completed)

        # 获取当前歌曲信息
        current_info = ""
        if self.current_song:
            song = self.current_song
            current_info = f" | 当前: {song.song_name[:20]} {self.get_status_emoji(song.status)}"

            # 如果正在下载，显示下载进度
            if song.status in ["downloading", "uploading"] and song.total_bytes > 0:
                song_progress = (song.downloaded_bytes / song.total_bytes) * 100
                current_info += f" ({song_progress:.1f}%)"

        # 获取速度信息
        avg_speed = self.get_average_speed()
        speed_info = f" | 速度: {self.format_speed(avg_speed)}"

        # 获取时间信息
        elapsed = self.get_elapsed_time()
        remaining = self.estimate_remaining_time()
        time_info = f" | 已用: {self.format_time(elapsed)} | 剩余: {self.format_time(remaining)}"

        # 显示进度
        status_line = (
            f"[{progress_bar}] {progress:.1f}% | "
            f"{self.completed_songs}/{self.total_songs}"
            f"{current_info}{speed_info}{time_info}"
        )

        sys.stdout.write(status_line)
        sys.stdout.flush()

    def show_summary(self):
        """显示完成总结"""
        if not self.show_progress_bar:
            return

        # 换行，清除进度条
        sys.stdout.write('\n')

        print("\n" + "=" * 60)
        print("📊 下载总结")
        print("=" * 60)

        elapsed_time = self.get_elapsed_time()
        avg_speed = self.get_average_speed()

        print(f"✅ 成功: {self.completed_songs} 首歌曲")
        print(f"❌ 失败: {self.failed_songs} 首歌曲")
        print(f"⏱️  总耗时: {self.format_time(elapsed_time)}")
        if avg_speed > 0:
            print(f"🚀 平均速度: {self.format_speed(avg_speed)}")

        # 显示失败的歌曲
        if self.failed_songs > 0:
            print("\n❌ 失败列表:")
            for song in self.song_progresses.values():
                if song.status == "failed":
                    print(f"  - {song.song_name}: {song.error_message}")

        print("=" * 60)

    def get_failed_songs(self) -> List[Dict]:
        """
        获取失败的歌曲列表

        Returns:
            失败歌曲的信息列表
        """
        failed = []
        for song in self.song_progresses.values():
            if song.status == "failed":
                failed.append({
                    'song_id': song.song_id,
                    'song_name': song.song_name,
                    'error': song.error_message
                })
        return failed

    def get_completed_songs(self) -> List[Dict]:
        """
        获取已完成的歌曲列表

        Returns:
            已完成歌曲的信息列表
        """
        completed = []
        for song in self.song_progresses.values():
            if song.status == "completed":
                completed.append({
                    'song_id': song.song_id,
                    'song_name': song.song_name,
                    'total_bytes': song.total_bytes
                })
        return completed

    def reset(self):
        """重置进度跟踪器"""
        self.completed_songs = 0
        self.failed_songs = 0
        self.current_song = None
        self.start_time = time.time()
        self.song_progresses.clear()
        self.speed_history.clear()


class SilentProgressTracker(ProgressTracker):
    """静音进度跟踪器（不显示进度条）"""

    def __init__(self, total_songs: int):
        super().__init__(total_songs, show_progress_bar=False)

    def show_progress(self):
        """不显示进度"""
        pass

    def show_summary(self):
        """显示简要总结"""
        print(f"\n下载完成: {self.completed_songs} 成功, {self.failed_songs} 失败")