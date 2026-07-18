#!/usr/bin/env python3
"""
音乐下载器主程序
从歌曲海网站下载音乐，通过夸克网盘转存
"""

import asyncio
import sys
import argparse
from pathlib import Path
from datetime import datetime

# 添加src目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

from config_manager import ConfigManager, ConfigException
from logger import ConfiguredLogger
from quark_client import QuarkClient
from gequhai_scraper import GequhaiScraper
from download_manager import DownloadManager, DownloadException


class MusicDownloaderApp:
    """音乐下载器应用类"""

    def __init__(self, config_path: str = "config/config.json"):
        """
        初始化应用

        Args:
            config_path: 配置文件路径
        """
        self.config_path = config_path
        self.config_manager = None
        self.logger = None
        self.quark_client = None
        self.scraper = None
        self.download_manager = None
        self.initialized = False

    async def initialize(self) -> bool:
        """
        初始化所有组件

        Returns:
            是否初始化成功
        """
        try:
            # 打印欢迎信息
            self._print_welcome()

            # 加载配置
            self.logger.info(f"加载配置文件: {self.config_path}")
            self.config_manager = ConfigManager(self.config_path)
            config = self.config_manager.load_config()
            self.logger.info("配置加载成功")

            # 初始化日志系统
            self.logger.info("初始化日志系统...")
            ConfiguredLogger.get_instance(config)
            self.logger.info("日志系统初始化成功")

            # 获取夸克网盘凭据
            username, password, _ = self.config_manager.get_quark_credentials()
            self.logger.info("夸克网盘凭据加载成功")

            # 初始化夸克网盘客户端
            self.logger.info("初始化夸克网盘客户端...")
            self.quark_client = QuarkClient(username, password, self.logger)

            # 登录夸克网盘
            self.logger.info("正在登录夸克网盘...")
            if not await self.quark_client.login():
                raise ConfigException("夸克网盘登录失败")
            self.logger.info("夸克网盘登录成功")

            # 初始化爬虫
            self.logger.info("初始化网站爬虫...")
            self.scraper = GequhaiScraper(self.logger, config)
            await self.scraper.__aenter__()
            self.logger.info("网站爬虫初始化成功")

            # 初始化下载管理器
            self.logger.info("初始化下载管理器...")
            self.download_manager = DownloadManager(
                self.quark_client,
                self.scraper,
                self.config_manager,
                self.logger
            )
            self.logger.info("下载管理器初始化成功")

            self.initialized = True
            return True

        except ConfigException as e:
            self.logger.critical(f"配置错误: {e}")
            print(f"\n❌ 配置错误: {e}")
            return False

        except Exception as e:
            self.logger.critical(f"初始化失败: {e}", exc_info=True)
            print(f"\n❌ 初始化失败: {e}")
            return False

    async def run(self, artist_name: str, use_mock: bool = False) -> bool:
        """
        运行主流程

        Args:
            artist_name: 歌手名称
            use_mock: 是否使用模拟模式

        Returns:
            是否运行成功
        """
        try:
            if not self.initialized:
                print("应用未初始化，请先调用initialize()")
                return False

            print(f"\n{'=' * 60}")
            print(f"🎵 开始下载歌手: {artist_name}")
            print(f"{'=' * 60}\n")

            # 下载歌曲
            result = await self.download_manager.download_artist_songs(
                artist_name, use_mock=use_mock
            )

            # 打印结果
            self._print_final_result(result, artist_name)

            return result['failed'] == 0

        except DownloadException as e:
            self.logger.error(f"下载失败: {e}")
            print(f"\n❌ 下载失败: {e}")
            return False

        except Exception as e:
            self.logger.error(f"运行异常: {e}", exc_info=True)
            print(f"\n❌ 运行异常: {e}")
            return False

    def _print_welcome(self):
        """打印欢迎信息"""
        print("\n" + "=" * 60)
        print("🎵 音乐下载器 v1.0")
        print("=" * 60)
        print("从歌曲海网站下载音乐，通过夸克网盘转存")
        print("=" * 60)

    def _print_final_result(self, result: dict, artist_name: str):
        """
        打印最终结果

        Args:
            result: 下载结果
            artist_name: 歌手名称
        """
        print("\n" + "=" * 60)
        print("📊 下载总结")
        print("=" * 60)

        success = result['success']
        failed = result['failed']
        total = result['total']
        duration = result['duration']

        print(f"🎤 歌手: {artist_name}")
        print(f"📝 总歌曲数: {total}")
        print(f"✅ 成功: {success} 首")
        print(f"❌ 失败: {failed} 首")
        print(f"⏱️  总耗时: {duration:.2f} 秒")

        # 打印失败的歌曲
        if result.get('failed_songs'):
            print("\n❌ 失败的歌曲:")
            for i, song in enumerate(result['failed_songs'], 1):
                print(f"  {i}. {song['song_name']}")
                print(f"     错误: {song['error']}")

        # 打印成功率
        success_rate = (success / total * 100) if total > 0 else 0
        print(f"\n📈 成功率: {success_rate:.1f}%")

        if failed == 0:
            print("🎉 所有歌曲下载成功！")
        elif success == 0:
            print("⚠️  所有歌曲下载失败，请检查网络连接和配置")
        else:
            print(f"⚠️  部分歌曲下载失败，请检查日志文件")

        print("=" * 60)

    async def cleanup(self):
        """清理资源"""
        try:
            if self.download_manager:
                await self.download_manager.cleanup()

            if self.scraper:
                await self.scraper.close()

            if self.quark_client:
                await self.quark_client.close()

            self.logger.info("资源清理完成")

        except Exception as e:
            self.logger.error(f"资源清理失败: {e}")


def parse_arguments():
    """
    解析命令行参数

    Returns:
        解析后的参数
    """
    parser = argparse.ArgumentParser(
        description='音乐下载器 - 从歌曲海网站下载音乐',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  %(prog)s "周杰伦"                    # 下载周杰伦的所有歌曲
  %(prog)s "周杰伦" --config config.json  # 使用指定的配置文件
  %(prog)s "周杰伦" --mock             # 使用模拟模式（测试用）

注意:
  - 首次使用前请配置 config/config.json 文件
  - 需要填写夸克网盘的账号密码
  - 仅供个人学习和研究使用
        """
    )

    parser.add_argument(
        'artist',
        help='歌手名字'
    )

    parser.add_argument(
        '--config',
        default='config/config.json',
        help='配置文件路径 (默认: config/config.json)'
    )

    parser.add_argument(
        '--mock',
        action='store_true',
        help='使用模拟模式（仅用于测试）'
    )

    parser.add_argument(
        '--version',
        action='version',
        version='%(prog)s v1.0'
    )

    return parser.parse_args()


async def main():
    """主函数"""
    # 解析命令行参数
    args = parse_arguments()

    # 创建应用实例
    app = MusicDownloaderApp(args.config)
    app.logger = ConfiguredLogger.get_instance()

    try:
        # 初始化应用
        if not await app.initialize():
            print("\n❌ 应用初始化失败，请检查配置文件")
            return 1

        # 运行下载
        success = await app.run(args.artist, use_mock=args.mock)

        # 返回退出码
        return 0 if success else 1

    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断下载")
        app.logger.info("用户中断下载")
        return 130  # 标准的Ctrl+C退出码

    except Exception as e:
        print(f"\n❌ 发生未预期的错误: {e}")
        app.logger.critical(f"未预期的错误: {e}", exc_info=True)
        return 1

    finally:
        # 清理资源
        await app.cleanup()


def run_main():
    """运行主函数的入口点"""
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n⚠️  程序被中断")
        sys.exit(130)


if __name__ == "__main__":
    run_main()