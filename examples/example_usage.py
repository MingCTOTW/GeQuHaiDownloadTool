#!/usr/bin/env python3
"""
音乐下载器使用示例
展示如何使用音乐下载器的各个组件
"""

import asyncio
import sys
from pathlib import Path

# 添加src目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from config_manager import ConfigManager
from logger import ConfiguredLogger
from quark_client import QuarkClient
from gequhai_scraper import GequhaiScraper
from download_manager import DownloadManager


async def example_basic_download():
    """示例1: 基本下载流程"""
    print("\n" + "=" * 60)
    print("示例1: 基本下载流程")
    print("=" * 60)

    # 1. 加载配置
    print("1. 加载配置...")
    config_manager = ConfigManager("config/config.json")
    config = config_manager.load_config()

    # 2. 初始化日志
    print("2. 初始化日志...")
    logger = ConfiguredLogger.get_instance(config)

    # 3. 获取夸克网盘凭据
    print("3. 获取夸克网盘凭据...")
    username, password = config_manager.get_quark_credentials()

    # 4. 登录夸克网盘
    print("4. 登录夸克网盘...")
    quark_client = QuarkClient(username, password, logger)
    await quark_client.login()

    # 5. 初始化爬虫
    print("5. 初始化爬虫...")
    scraper = GequhaiScraper(logger, config)
    await scraper.__aenter__()

    # 6. 搜索歌手
    print("6. 搜索歌手...")
    artists = await scraper.search_artist("周杰伦")

    if artists:
        print(f"找到歌手: {artists[0]['name']}")
    else:
        print("未找到歌手")

    # 清理资源
    await scraper.close()
    await quark_client.close()


async def example_download_songs():
    """示例2: 下载歌曲"""
    print("\n" + "=" * 60)
    print("示例2: 下载歌曲")
    print("=" * 60)

    # 初始化组件
    config_manager = ConfigManager("config/config.json")
    config = config_manager.load_config()
    logger = ConfiguredLogger.get_instance(config)

    username, password = config_manager.get_quark_credentials()

    quark_client = QuarkClient(username, password, logger)
    await quark_client.login()

    scraper = GequhaiScraper(logger, config)
    await scraper.__aenter__()

    download_manager = DownloadManager(
        quark_client, scraper, config_manager, logger
    )

    # 下载歌曲
    result = await download_manager.download_artist_songs("周杰伦")

    print(f"\n下载结果:")
    print(f"成功: {result['success']}")
    print(f"失败: {result['failed']}")
    print(f"总耗时: {result['duration']:.2f}秒")

    # 清理资源
    await download_manager.cleanup()


async def example_config_management():
    """示例3: 配置管理"""
    print("\n" + "=" * 60)
    print("示例3: 配置管理")
    print("=" * 60)

    # 创建配置管理器
    config_manager = ConfigManager("config/config.json")

    # 加载配置
    config = config_manager.load_config()

    # 获取特定配置值
    username, password = config_manager.get_quark_credentials()
    print(f"夸克用户名: {username}")

    download_settings = config_manager.get_download_settings()
    print(f"并发下载数: {download_settings['concurrent_downloads']}")
    print(f"最大重试次数: {download_settings['max_retries']}")

    # 获取配置值（使用点号路径）
    log_level = config_manager.get_config_value("logging.level")
    print(f"日志级别: {log_level}")


async def example_logger_usage():
    """示例4: 日志系统"""
    print("\n" + "=" * 60)
    print("示例4: 日志系统")
    print("=" * 60)

    # 获取日志实例
    config = {
        'logging': {
            'level': 'DEBUG',
            'max_size_mb': 10,
            'backup_count': 5
        },
        'directories': {
            'logs': './logs'
        }
    }

    logger = ConfiguredLogger.get_instance(config)

    # 记录不同级别的日志
    logger.debug("这是DEBUG级别的日志")
    logger.info("这是INFO级别的日志")
    logger.warning("这是WARNING级别的日志")
    logger.error("这是ERROR级别的日志")

    print("日志已记录到 logs/ 目录")


async def example_scraper_usage():
    """示例5: 爬虫使用"""
    print("\n" + "=" * 60)
    print("示例5: 爬虫使用")
    print("=" * 60)

    # 初始化爬虫
    config_manager = ConfigManager("config/config.json")
    config = config_manager.load_config()
    logger = ConfiguredLogger.get_instance(config)

    scraper = GequhaiScraper(logger, config)
    await scraper.__aenter__()

    try:
        # 搜索歌手
        print("搜索歌手...")
        artists = await scraper.search_artist("周杰伦")

        if artists:
            artist = artists[0]
            print(f"找到歌手: {artist['name']}")

            # 获取歌曲列表
            print("\n获取歌曲列表...")
            songs = await scraper.get_artist_songs(artist['id'])

            print(f"找到 {len(songs)} 首歌曲")

            # 显示前5首歌
            print("\n前5首歌曲:")
            for i, song in enumerate(songs[:5], 1):
                print(f"{i}. {song['title']} - {song['artist']}")
        else:
            print("未找到歌手")

    finally:
        await scraper.close()


async def example_progress_tracking():
    """示例6: 进度跟踪"""
    print("\n" + "=" * 60)
    print("示例6: 进度跟踪")
    print("=" * 60)

    from src.progress_tracker import ProgressTracker

    # 创建进度跟踪器
    tracker = ProgressTracker(total_songs=10)

    # 添加歌曲
    for i in range(10):
        tracker.add_song(f"song_{i}", f"歌曲{i}", 1024 * 1024 * i)

    print("模拟下载进度...")

    # 模拟下载进度
    for i in range(10):
        tracker.set_current_song(f"song_{i}")

        # 更新进度
        for progress in range(0, 101, 20):
            tracker.update_song_progress(
                f"song_{i}",
                progress * 1024,
                speed=1024 * 20
            )
            tracker.show_progress()
            await asyncio.sleep(0.1)

        # 标记完成
        tracker.mark_song_completed(f"song_{i}")

    # 显示总结
    tracker.show_summary()


async def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("音乐下载器使用示例")
    print("=" * 60)

    # 运行各个示例
    examples = [
        ("基本下载流程", example_basic_download),
        ("配置管理", example_config_management),
        ("日志系统", example_logger_usage),
        ("爬虫使用", example_scraper_usage),
        ("进度跟踪", example_progress_tracking),
    ]

    print("\n可用示例:")
    for i, (name, _) in enumerate(examples, 1):
        print(f"{i}. {name}")

    print("\n注意: 示例2(下载歌曲)需要有效的夸克网盘账号")
    print("运行完整下载: python src/main.py '歌手名'")

    # 运行前几个示例（不涉及实际下载）
    await examples[0][1]()  # 基本下载流程
    await examples[1][1]()  # 配置管理
    await examples[2][1]()  # 日志系统
    await examples[3][1]()  # 爬虫使用
    await examples[4][1]()  # 进度跟踪

    print("\n" + "=" * 60)
    print("示例运行完成")
    print("=" * 60)
    print("\n要实际下载音乐，请运行:")
    print("  python src/main.py '歌手名'")
    print("\n或查看更多选项:")
    print("  python src/main.py --help")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n示例运行被中断")
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()