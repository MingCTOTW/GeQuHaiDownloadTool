"""
WebSocket Routes
WebSocket路由和事件处理
"""

from flask import Blueprint, request
from flask_socketio import emit, join_room, leave_room, rooms

# 创建蓝图
websocket_bp = Blueprint('websocket', __name__)


# ==================== 连接事件 ====================

def handle_connect():
    """
    处理客户端连接
    """
    from flask import current_app

    current_app.logger.info(f"客户端连接: {request.sid}")

    # 发送欢迎消息
    emit('connected', {
        'message': '已连接到音乐下载器',
        'client_id': request.sid
    })

    # 发送当前队列状态
    from web.models.download_record import DownloadRecord
    queue_items = DownloadRecord.get_queue(limit=50)
    emit('queue_update', {
        'items': [item.to_dict() for item in queue_items]
    })


def handle_disconnect():
    """
    处理客户端断开连接
    """
    from flask import current_app

    current_app.logger.info(f"客户端断开: {request.sid}")


# ==================== 房间管理 ====================

def handle_join_room(room_name):
    """
    加入房间

    Args:
        room_name: 房间名称
    """
    from flask import current_app

    join_room(room_name)
    current_app.logger.info(f"客户端 {request.sid} 加入房间: {room_name}")

    emit('room_joined', {
        'room': room_name,
        'message': f'已加入房间: {room_name}'
    })


def handle_leave_room(room_name):
    """
    离开房间

    Args:
        room_name: 房间名称
    """
    from flask import current_app

    leave_room(room_name)
    current_app.logger.info(f"客户端 {request.sid} 离开房间: {room_name}")

    emit('room_left', {
        'room': room_name,
        'message': f'已离开房间: {room_name}'
    })


# ==================== 进度更新事件 ====================

def broadcast_progress_update(task_id, progress_data):
    """
    广播进度更新

    Args:
        task_id: 任务ID
        progress_data: 进度数据
    """
    from flask import current_app

    current_app.logger.debug(f"广播进度更新: {task_id}, 进度: {progress_data.get('progress', 0)}%")

    emit('progress_update', {
        'task_id': task_id,
        **progress_data
    }, broadcast=True)


def broadcast_queue_update():
    """
    广播队列更新
    """
    from flask import current_app
    from web.models.download_record import DownloadRecord

    queue_items = DownloadRecord.get_queue(limit=50)

    emit('queue_update', {
        'items': [item.to_dict() for item in queue_items],
        'timestamp': datetime.utcnow().isoformat()
    }, broadcast=True)


def broadcast_task_completed(task_id, task_data):
    """
    广播任务完成

    Args:
        task_id: 任务ID
        task_data: 任务数据
    """
    from flask import current_app

    current_app.logger.info(f"广播任务完成: {task_id}")

    emit('task_completed', {
        'task_id': task_id,
        **task_data
    }, broadcast=True)


def broadcast_task_failed(task_id, error_data):
    """
    广播任务失败

    Args:
        task_id: 任务ID
        error_data: 错误数据
    """
    from flask import current_app

    current_app.logger.error(f"广播任务失败: {task_id}, 错误: {error_data.get('error_message', '未知错误')}")

    emit('task_failed', {
        'task_id': task_id,
        **error_data
    }, broadcast=True)


def broadcast_statistics_update():
    """
    广播统计信息更新
    """
    from flask import current_app
    from web.models.download_record import DownloadRecord

    stats = DownloadRecord.get_statistics()

    emit('statistics_update', {
        'stats': stats,
        'timestamp': datetime.utcnow().isoformat()
    }, broadcast=True)


# ==================== 客户端消息处理 ====================

def handle_client_message(data):
    """
    处理客户端消息

    Args:
        data: 消息数据
    """
    from flask import current_app

    current_app.logger.info(f"收到客户端消息: {data}")

    # 根据消息类型处理
    message_type = data.get('type')

    if message_type == 'ping':
        emit('pong', {'timestamp': datetime.utcnow().isoformat()})

    elif message_type == 'subscribe':
        # 订阅特定任务
        task_id = data.get('task_id')
        if task_id:
            join_room(f'task_{task_id}')
            emit('subscribed', {'task_id': task_id})

    elif message_type == 'unsubscribe':
        # 取消订阅任务
        task_id = data.get('task_id')
        if task_id:
            leave_room(f'task_{task_id}')
            emit('unsubscribed', {'task_id': task_id})

    elif message_type == 'get_queue':
        # 请求当前队列
        from web.models.download_record import DownloadRecord
        queue_items = DownloadRecord.get_queue(limit=50)
        emit('queue_update', {
            'items': [item.to_dict() for item in queue_items]
        })

    elif message_type == 'get_statistics':
        # 请求统计信息
        from web.models.download_record import DownloadRecord
        stats = DownloadRecord.get_statistics()
        emit('statistics_update', {'stats': stats})


# ==================== 注册事件处理器 ====================

def register_socketio_events(socketio):
    """
    注册SocketIO事件处理器

    Args:
        socketio: SocketIO实例
    """
    from flask import request

    # 连接/断开事件
    socketio.on('connect', handle_connect)
    socketio.on('disconnect', handle_disconnect)

    # 房间管理
    socketio.on('join_room', handle_join_room)
    socketio.on('leave_room', handle_leave_room)

    # 客户端消息
    socketio.on('client_message', handle_client_message)


# 导出工具函数供其他模块使用
__all__ = [
    'handle_connect',
    'handle_disconnect',
    'handle_join_room',
    'handle_leave_room',
    'broadcast_progress_update',
    'broadcast_queue_update',
    'broadcast_task_completed',
    'broadcast_task_failed',
    'broadcast_statistics_update',
    'handle_client_message',
    'register_socketio_events'
]


from datetime import datetime