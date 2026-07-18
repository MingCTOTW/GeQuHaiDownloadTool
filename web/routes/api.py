"""
API Routes
API接口路由
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from flask import Blueprint, request, jsonify, current_app
from flask_socketio import emit

# 添加项目根目录到Python路径
project_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(project_root))

# 创建蓝图
api_bp = Blueprint('api', __name__)

# 导入下载服务
from web.services.download_service import download_service
from web.services.search_service import search_service
from web.services.config_service import config_service


# ==================== 搜索相关API ====================

@api_bp.route('/search/artist', methods=['GET'])
def search_artist():
    """
    搜索歌手

    Query Parameters:
        - keyword: 搜索关键词

    Returns:
        JSON响应，包含搜索结果
    """
    try:
        keyword = request.args.get('keyword', '').strip()

        if not keyword:
            return jsonify({
                'success': False,
                'error': '请输入搜索关键词'
            }), 400

        # 异步搜索歌手
        results = asyncio.run(search_service.search_artist(keyword))

        return jsonify({
            'success': True,
            'data': results
        })

    except Exception as e:
        current_app.logger.error(f"搜索歌手失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_bp.route('/search/artist/<artist_id>/songs', methods=['GET'])
def get_artist_songs(artist_id):
    """
    获取歌手的歌曲列表

    Args:
        artist_id: 歌手ID

    Returns:
        JSON响应，包含歌曲列表
    """
    try:
        # 异步获取歌曲列表
        songs = asyncio.run(search_service.get_artist_songs(artist_id))

        return jsonify({
            'success': True,
            'data': songs
        })

    except Exception as e:
        current_app.logger.error(f"获取歌手歌曲列表失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# ==================== 下载相关API ====================

@api_bp.route('/download/artist', methods=['POST'])
def download_artist():
    """
    添加歌手下载任务

    Request Body:
        - artist_id: 歌手ID
        - artist_name: 歌手名称
        - song_ids: 要下载的歌曲ID列表（可选，不传则下载全部）

    Returns:
        JSON响应，包含任务信息
    """
    try:
        data = request.get_json()

        artist_id = data.get('artist_id')
        artist_name = data.get('artist_name')
        song_ids = data.get('song_ids')

        if not artist_id or not artist_name:
            return jsonify({
                'success': False,
                'error': '缺少必要参数'
            }), 400

        # 添加下载任务
        task_id = download_service.add_artist_download_task(
            artist_id=artist_id,
            artist_name=artist_name,
            song_ids=song_ids
        )

        return jsonify({
            'success': True,
            'data': {
                'task_id': task_id,
                'artist_id': artist_id,
                'artist_name': artist_name
            }
        })

    except Exception as e:
        current_app.logger.error(f"添加下载任务失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_bp.route('/download/song', methods=['POST'])
def download_song():
    """
    添加单曲下载任务

    Request Body:
        - song_id: 歌曲ID
        - song_name: 歌曲名称
        - artist_name: 歌手名称

    Returns:
        JSON响应，包含任务信息
    """
    try:
        data = request.get_json()

        song_id = data.get('song_id')
        song_name = data.get('song_name')
        artist_name = data.get('artist_name')

        if not song_id or not song_name or not artist_name:
            return jsonify({
                'success': False,
                'error': '缺少必要参数'
            }), 400

        # 添加下载任务
        task_id = download_service.add_song_download_task(
            song_id=song_id,
            song_name=song_name,
            artist_name=artist_name
        )

        return jsonify({
            'success': True,
            'data': {
                'task_id': task_id,
                'song_id': song_id,
                'song_name': song_name,
                'artist_name': artist_name
            }
        })

    except Exception as e:
        current_app.logger.error(f"添加下载任务失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# ==================== 队列管理API ====================

@api_bp.route('/queue', methods=['GET'])
def get_queue():
    """
    获取下载队列

    Returns:
        JSON响应，包含队列信息
    """
    try:
        from web.models.download_record import DownloadRecord

        queue_items = DownloadRecord.get_queue(limit=50)

        return jsonify({
            'success': True,
            'data': [item.to_dict() for item in queue_items]
        })

    except Exception as e:
        current_app.logger.error(f"获取下载队列失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_bp.route('/queue/<task_id>/pause', methods=['POST'])
def pause_task(task_id):
    """
    暂停任务

    Args:
        task_id: 任务ID

    Returns:
        JSON响应
    """
    try:
        result = download_service.pause_task(task_id)

        if result:
            return jsonify({
                'success': True,
                'message': '任务已暂停'
            })
        else:
            return jsonify({
                'success': False,
                'error': '任务不存在或无法暂停'
            }), 404

    except Exception as e:
        current_app.logger.error(f"暂停任务失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_bp.route('/queue/<task_id>/resume', methods=['POST'])
def resume_task(task_id):
    """
    恢复任务

    Args:
        task_id: 任务ID

    Returns:
        JSON响应
    """
    try:
        result = download_service.resume_task(task_id)

        if result:
            return jsonify({
                'success': True,
                'message': '任务已恢复'
            })
        else:
            return jsonify({
                'success': False,
                'error': '任务不存在或无法恢复'
            }), 404

    except Exception as e:
        current_app.logger.error(f"恢复任务失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_bp.route('/queue/<task_id>/cancel', methods=['POST'])
def cancel_task(task_id):
    """
    取消任务

    Args:
        task_id: 任务ID

    Returns:
        JSON响应
    """
    try:
        result = download_service.cancel_task(task_id)

        if result:
            return jsonify({
                'success': True,
                'message': '任务已取消'
            })
        else:
            return jsonify({
                'success': False,
                'error': '任务不存在或无法取消'
            }), 404

    except Exception as e:
        current_app.logger.error(f"取消任务失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_bp.route('/queue/clear', methods=['POST'])
def clear_completed():
    """
    清除已完成的任务

    Returns:
        JSON响应
    """
    try:
        from web.models.download_record import DownloadRecord, db

        # 删除已完成的记录
        completed_records = DownloadRecord.query.filter(
            DownloadRecord.status.in_(['completed', 'failed', 'cancelled'])
        ).all()

        count = 0
        for record in completed_records:
            db.session.delete(record)
            count += 1

        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'已清除 {count} 个已完成任务'
        })

    except Exception as e:
        current_app.logger.error(f"清除已完成任务失败: {e}")
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# ==================== 历史记录API ====================

@api_bp.route('/history', methods=['GET'])
def get_history():
    """
    获取历史记录

    Query Parameters:
        - status: 状态筛选 (可选)
        - page: 页码 (默认1)
        - per_page: 每页数量 (默认20)

    Returns:
        JSON响应，包含历史记录
    """
    try:
        from web.models.download_record import DownloadRecord

        status_filter = request.args.get('status', 'all')
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)

        history_data = DownloadRecord.get_history(
            status_filter=status_filter,
            page=page,
            per_page=per_page
        )

        return jsonify({
            'success': True,
            'data': {
                'items': [item.to_dict() for item in history_data.items],
                'total': history_data.total,
                'pages': history_data.pages,
                'current_page': history_data.page,
                'has_next': history_data.has_next,
                'has_prev': history_data.has_prev
            }
        })

    except Exception as e:
        current_app.logger.error(f"获取历史记录失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_bp.route('/progress/<task_id>', methods=['GET'])
def get_progress(task_id):
    """
    获取任务进度

    Args:
        task_id: 任务ID

    Returns:
        JSON响应，包含进度信息
    """
    try:
        from web.models.download_record import DownloadRecord

        record = DownloadRecord.get_by_task_id(task_id)

        if record:
            return jsonify({
                'success': True,
                'data': record.to_dict()
            })
        else:
            return jsonify({
                'success': False,
                'error': '任务不存在'
            }), 404

    except Exception as e:
        current_app.logger.error(f"获取任务进度失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# ==================== 统计API ====================

@api_bp.route('/statistics', methods=['GET'])
def get_statistics():
    """
    获取统计信息

    Returns:
        JSON响应，包含统计信息
    """
    try:
        from web.models.download_record import DownloadRecord

        stats = DownloadRecord.get_statistics()

        return jsonify({
            'success': True,
            'data': stats
        })

    except Exception as e:
        current_app.logger.error(f"获取统计信息失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# ==================== 配置管理API ====================

@api_bp.route('/settings', methods=['GET'])
def get_settings():
    """
    获取配置

    Returns:
        JSON响应，包含配置信息
    """
    try:
        settings = config_service.get_settings()

        return jsonify({
            'success': True,
            'data': settings
        })

    except Exception as e:
        current_app.logger.error(f"获取配置失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_bp.route('/settings', methods=['PUT'])
def update_settings():
    """
    更新配置

    Request Body:
        - 配置键值对

    Returns:
        JSON响应
    """
    try:
        data = request.get_json()

        result = config_service.update_settings(data)

        if result:
            return jsonify({
                'success': True,
                'message': '配置更新成功'
            })
        else:
            return jsonify({
                'success': False,
                'error': '配置更新失败'
            }), 400

    except Exception as e:
        current_app.logger.error(f"更新配置失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_bp.route('/settings/quark', methods=['POST'])
def update_quark_credentials():
    """
    更新夸克网盘凭据

    Request Body:
        - username: 用户名
        - password: 密码
        - base_path: 基础路径

    Returns:
        JSON响应
    """
    try:
        data = request.get_json()

        username = data.get('username')
        password = data.get('password')
        base_path = data.get('base_path', '/MusicDownloads')

        if not username or not password:
            return jsonify({
                'success': False,
                'error': '缺少用户名或密码'
            }), 400

        result = config_service.update_quark_credentials(
            username=username,
            password=password,
            base_path=base_path
        )

        if result:
            return jsonify({
                'success': True,
                'message': '夸克网盘凭据更新成功'
            })
        else:
            return jsonify({
                'success': False,
                'error': '凭据更新失败'
            }), 400

    except Exception as e:
        current_app.logger.error(f"更新夸克网盘凭据失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# ==================== 系统API ====================

@api_bp.route('/system/health', methods=['GET'])
def health_check():
    """
    健康检查

    Returns:
        JSON响应
    """
    try:
        from web.models.download_record import db as db_instance

        # 检查数据库连接
        db_instance.session.execute('SELECT 1')

        return jsonify({
            'success': True,
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat()
        })

    except Exception as e:
        current_app.logger.error(f"健康检查失败: {e}")
        return jsonify({
            'success': False,
            'status': 'unhealthy',
            'error': str(e)
        }), 500


@api_bp.route('/system/info', methods=['GET'])
def system_info():
    """
    获取系统信息

    Returns:
        JSON响应
    """
    try:
        import psutil

        # 获取系统信息
        cpu_usage = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')

        return jsonify({
            'success': True,
            'data': {
                'cpu': {
                    'usage_percent': cpu_usage,
                    'core_count': psutil.cpu_count()
                },
                'memory': {
                    'total': memory.total,
                    'available': memory.available,
                    'usage_percent': memory.percent
                },
                'disk': {
                    'total': disk.total,
                    'used': disk.used,
                    'free': disk.free,
                    'usage_percent': disk.percent
                }
            }
        })

    except ImportError:
        # 如果没有psutil，返回基本信息
        return jsonify({
            'success': True,
            'data': {
                'message': '系统信息功能需要安装psutil包'
            }
        })

    except Exception as e:
        current_app.logger.error(f"获取系统信息失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500