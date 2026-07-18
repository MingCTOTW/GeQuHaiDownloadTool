"""
Download Record Model
下载记录数据模型
"""

from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func

# 创建SQLAlchemy实例（将在app.py中初始化）
db = SQLAlchemy()


class DownloadRecord(db.Model):
    """下载记录模型"""

    __tablename__ = 'download_records'

    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.String(64), unique=True, nullable=False, index=True)

    # 歌曲信息
    artist_name = db.Column(db.String(255), nullable=False)
    song_name = db.Column(db.String(255), nullable=False)
    song_id = db.Column(db.String(128), nullable=False)

    # 状态信息
    status = db.Column(db.String(32), nullable=False, default='pending',
                      index=True)  # pending, downloading, uploading, completed, failed, cancelled

    # 进度信息
    progress = db.Column(db.Float, default=0.0)  # 0.0 - 100.0
    download_speed = db.Column(db.Float, default=0.0)  # bytes/s
    file_size = db.Column(db.BigInteger, default=0)  # bytes
    downloaded_bytes = db.Column(db.BigInteger, default=0)  # bytes

    # 路径信息
    local_path = db.Column(db.String(512))
    quark_path = db.Column(db.String(512))

    # 错误信息
    error_message = db.Column(db.Text)

    # 时间信息
    start_time = db.Column(db.DateTime, default=datetime.utcnow)
    complete_time = db.Column(db.DateTime)
    retry_count = db.Column(db.Integer, default=0)

    # 创建和更新时间
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        """字符串表示"""
        return f'<DownloadRecord {self.task_id}: {self.artist_name} - {self.song_name}>'

    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'task_id': self.task_id,
            'artist_name': self.artist_name,
            'song_name': self.song_name,
            'song_id': self.song_id,
            'status': self.status,
            'progress': self.progress,
            'download_speed': self.download_speed,
            'file_size': self.file_size,
            'downloaded_bytes': self.downloaded_bytes,
            'local_path': self.local_path,
            'quark_path': self.quark_path,
            'error_message': self.error_message,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'complete_time': self.complete_time.isoformat() if self.complete_time else None,
            'retry_count': self.retry_count,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def update_progress(self, progress: float, downloaded_bytes: int = None,
                      download_speed: float = None):
        """
        更新进度

        Args:
            progress: 进度百分比 (0-100)
            downloaded_bytes: 已下载字节数
            download_speed: 下载速度
        """
        self.progress = min(max(progress, 0), 100)
        if downloaded_bytes is not None:
            self.downloaded_bytes = downloaded_bytes
        if download_speed is not None:
            self.download_speed = download_speed
        self.updated_at = datetime.utcnow()

    def mark_downloading(self):
        """标记为下载中"""
        self.status = 'downloading'
        if not self.start_time:
            self.start_time = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def mark_uploading(self):
        """标记为上传中"""
        self.status = 'uploading'
        self.updated_at = datetime.utcnow()

    def mark_completed(self, local_path: str = None, quark_path: str = None):
        """
        标记为完成

        Args:
            local_path: 本地路径
            quark_path: 夸克路径
        """
        self.status = 'completed'
        self.progress = 100.0
        self.complete_time = datetime.utcnow()
        if local_path:
            self.local_path = local_path
        if quark_path:
            self.quark_path = quark_path
        self.updated_at = datetime.utcnow()

    def mark_failed(self, error_message: str):
        """
        标记为失败

        Args:
            error_message: 错误信息
        """
        self.status = 'failed'
        self.error_message = error_message
        self.complete_time = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def mark_cancelled(self):
        """标记为取消"""
        self.status = 'cancelled'
        self.complete_time = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def increment_retry(self):
        """增加重试次数"""
        self.retry_count += 1
        self.status = 'pending'
        self.updated_at = datetime.utcnow()

    @classmethod
    def create(cls, task_id: str, artist_name: str, song_name: str, song_id: str):
        """
        创建下载记录

        Args:
            task_id: 任务ID
            artist_name: 歌手名称
            song_name: 歌曲名称
            song_id: 歌曲ID

        Returns:
            DownloadRecord实例
        """
        return cls(
            task_id=task_id,
            artist_name=artist_name,
            song_name=song_name,
            song_id=song_id,
            status='pending'
        )

    @classmethod
    def get_by_task_id(cls, task_id: str):
        """
        根据任务ID获取记录

        Args:
            task_id: 任务ID

        Returns:
            DownloadRecord实例或None
        """
        return cls.query.filter_by(task_id=task_id).first()

    @classmethod
    def get_by_status(cls, status: str, limit: int = None):
        """
        根据状态获取记录

        Args:
            status: 状态
            limit: 限制数量

        Returns:
            DownloadRecord列表
        """
        query = cls.query.filter_by(status=status).order_by(cls.created_at.desc())
        if limit:
            query = query.limit(limit)
        return query.all()

    @classmethod
    def get_queue(cls, limit: int = None):
        """
        获取下载队列（pending和downloading状态）

        Args:
            limit: 限制数量

        Returns:
            DownloadRecord列表
        """
        query = cls.query.filter(
            cls.status.in_(['pending', 'downloading', 'uploading'])
        ).order_by(cls.created_at.asc())
        if limit:
            query = query.limit(limit)
        return query.all()

    @classmethod
    def get_history(cls, status_filter: str = None, page: int = 1, per_page: int = 20):
        """
        获取历史记录

        Args:
            status_filter: 状态筛选
            page: 页码
            per_page: 每页数量

        Returns:
            分页结果
        """
        query = cls.query.order_by(cls.created_at.desc())

        if status_filter and status_filter != 'all':
            query = query.filter_by(status=status_filter)

        return query.paginate(page=page, per_page=per_page, error_out=False)

    @classmethod
    def get_statistics(cls):
        """
        获取统计信息

        Returns:
            统计字典
        """
        total = cls.query.count()
        pending = cls.query.filter_by(status='pending').count()
        downloading = cls.query.filter_by(status='downloading').count()
        uploading = cls.query.filter_by(status='uploading').count()
        completed = cls.query.filter_by(status='completed').count()
        failed = cls.query.filter_by(status='failed').count()
        cancelled = cls.query.filter_by(status='cancelled').count()

        return {
            'total': total,
            'pending': pending,
            'downloading': downloading,
            'uploading': uploading,
            'completed': completed,
            'failed': failed,
            'cancelled': cancelled
        }

    @classmethod
    def cleanup_old_records(cls, days: int = 30):
        """
        清理旧记录

        Args:
            days: 天数

        Returns:
            删除的记录数
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        deleted = cls.query.filter(
            cls.created_at < cutoff_date,
            cls.status.in_(['completed', 'failed', 'cancelled'])
        ).delete()
        db.session.commit()
        return deleted


from datetime import timedelta