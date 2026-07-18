# 快速开始指南

## 5分钟快速上手

### 步骤1: 安装依赖

```bash
# 创建虚拟环境（推荐）
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 安装依赖
pip install -r config/requirements.txt
```

### 步骤2: 配置账号

编辑 `config/config.json` 文件：

```json
{
  "quark": {
    "username": "你的夸克网盘账号",
    "password": "你的夸克网盘密码",
    "base_path": "/MusicDownloads"
  }
}
```

**重要**: 请将 `your_quark_username` 和 `your_quark_password` 替换为你的真实夸克网盘账号密码。

### 步骤3: 运行下载

```bash
python src/main.py "歌手名字"
```

例如：
```bash
python src/main.py "周杰伦"
```

### 完成！

程序会自动：
1. 搜索指定的歌手
2. 获取所有MP3格式的歌曲
3. 通过夸克网盘下载到本地 `downloads/` 目录

## 常用命令

```bash
# 下载周杰伦的歌曲
python src/main.py "周杰伦"

# 下载邓紫棋的歌曲
python src/main.py "邓紫棋"

# 使用自定义配置文件
python src/main.py "周杰伦" --config /path/to/config.json

# 查看帮助
python src/main.py --help
```

## 文件说明

### 配置文件
- `config/config.json` - 主配置文件，包含账号密码和各种设置
- `config/requirements.txt` - Python依赖包列表

### 源代码
- `src/main.py` - 主程序入口
- `src/config_manager.py` - 配置管理
- `src/quark_client.py` - 夸克网盘客户端
- `src/gequhai_scraper.py` - 网站爬虫
- `src/download_manager.py` - 下载管理器
- `src/progress_tracker.py` - 进度跟踪
- `src/logger.py` - 日志系统
- `src/utils.py` - 工具函数

### 目录
- `downloads/` - 下载的音乐文件存储目录
- `temp/` - 临时文件目录
- `logs/` - 日志文件目录

## 示例

### 基本使用
```bash
python src/main.py "歌手名"
```

### 查看进度
程序会实时显示：
```
[████████████░░░░░░░░░░░░░░░░░░░] 45% | 9/20 | 当前: 七里香 ⬇️ | 速度: 2.5 MB/s | 已用: 00:05:30 | 剩余: 00:06:45
```

### 下载完成后的总结
```
============================================================
📊 下载总结
============================================================
🎤 歌手: 周杰伦
📝 总歌曲数: 20
✅ 成功: 18 首
❌ 失败: 2 首
⏱️  总耗时: 12.35 秒
============================================================
```

## 配置调整

### 调整下载速度
编辑 `config/config.json`：

```json
{
  "download": {
    "concurrent_downloads": 5,  // 增加并发数（1-10）
    "max_retries": 5,           // 增加重试次数
    "retry_delay": 3            // 减少重试延迟
  }
}
```

### 调整日志级别
```json
{
  "logging": {
    "level": "DEBUG"  // DEBUG, INFO, WARNING, ERROR, CRITICAL
  }
}
```

## 常见问题

### Q: 登录失败怎么办？
A:
1. 检查用户名和密码是否正确
2. 确认夸克网盘账号状态正常
3. 检查网络连接

### Q: 下载速度慢怎么办？
A:
1. 增加 `concurrent_downloads` 的值
2. 检查网络连接速度
3. 检查夸克网盘的流量限制

### Q: 如何重新下载已存在的文件？
A:
1. 删除 `downloads/` 目录中的对应文件
2. 重新运行下载命令

### Q: 查看详细日志？
A:
1. 打开 `logs/music_download.log` 文件
2. 或将日志级别设置为 `DEBUG`

## 获取帮助

```bash
# 查看完整帮助信息
python src/main.py --help

# 查看版本信息
python src/main.py --version
```

## 进阶使用

### 运行示例程序
```bash
python examples/example_usage.py
```

这将展示如何使用各个组件，但不会实际下载文件。

## 注意事项

1. **首次使用前请先配置账号密码**
2. **确保网络连接稳定**
3. **磁盘空间充足**
4. **仅供个人学习和研究使用**

## 获取支持

如有问题，请：
1. 查看日志文件 `logs/music_download.log`
2. 查看详细文档 `README.md`
3. 检查配置文件 `config/config.json`

---

**开始下载你的第一首歌曲吧！** 🎵