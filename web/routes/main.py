"""
Main Routes
主页面路由
"""

from flask import Blueprint, render_template, redirect, url_for

# 创建蓝图
main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """
    主页
    """
    from web.models.download_record import DownloadRecord
    from datetime import datetime, timedelta

    # 获取统计信息
    stats = DownloadRecord.get_statistics()

    # 获取最近的活动
    recent_activities = DownloadRecord.query.filter(
        DownloadRecord.status.in_(['downloading', 'uploading', 'completed', 'failed'])
    ).order_by(DownloadRecord.updated_at.desc()).limit(5).all()

    # 获取最近7天的下载量
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    recent_downloads = DownloadRecord.query.filter(
        DownloadRecord.created_at >= seven_days_ago,
        DownloadRecord.status == 'completed'
    ).count()

    return render_template('index.html',
                         stats=stats,
                         recent_activities=recent_activities,
                         recent_downloads=recent_downloads)


@main_bp.route('/search')
def search():
    """
    搜索页面
    """
    return render_template('search.html')


@main_bp.route('/queue')
def queue():
    """
    下载队列页面
    """
    from web.models.download_record import DownloadRecord

    # 获取下载队列
    queue_items = DownloadRecord.get_queue(limit=50)

    return render_template('queue.html', queue_items=queue_items)


@main_bp.route('/history')
def history():
    """
    历史记录页面
    """
    from web.models.download_record import DownloadRecord
    from flask import request

    status_filter = request.args.get('status', 'all')
    page = request.args.get('page', 1, type=int)

    # 获取历史记录
    history_data = DownloadRecord.get_history(
        status_filter=status_filter,
        page=page,
        per_page=20
    )

    # 获取统计信息
    stats = DownloadRecord.get_statistics()

    return render_template('history.html',
                         history_data=history_data,
                         current_status=status_filter,
                         stats=stats)


@main_bp.route('/settings')
def settings():
    """
    设置页面
    """
    return render_template('settings.html')