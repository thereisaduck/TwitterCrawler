# Twitter Crawler

Twitter/X 媒体抓取 → 审查标注 → 归档管理的完整工作流。

## 项目结构

```
├── config.py               统一配置（gitignore 排除，不提交）
├── config.example.py       配置模板（可提交，无敏感信息）
├── utils.py                共享工具函数
├── pipeline.py             一键流水线
├── transfer.py             自动搬迁
│
├── twitter_media_downloader.py  主抓取器（nodriver CDP 引擎）
├── xcancel_scraper.py          备用抓取器（Nitter 镜像）
├── download_from_url.py        单推文下载工具
│
├── generate_thumbnails.py  FFmpeg 视频缩略图
├── photo_renamer.py        图片重命名
├── video_renamer.py        视频重命名
│
├── html_table_generator.py 合并版 HTML 生成器
│   --mode review           交互审查（标签/AJAX）
│   --mode catalog          只读归档目录
│
├── copy_server.py          Flask 后端
├── requirements.txt        依赖清单
├── .gitignore
└── README.md
```

## 快速开始

### 1. 安装依赖

```powershell
python -m venv .venv
.venv\Scripts\activate      # Windows PowerShell
# 或: source .venv/bin/activate  # Linux/macOS

pip install -r requirements.txt
```

### 2. 配置

```powershell
cp config.example.py config.py
```

编辑 `config.py`，填入：
- `USERNAME` — 目标 Twitter 用户名
- `BASE_DIR` — 媒体文件存储根目录
- `CHROME_EXE` — Chrome 浏览器路径
- `FFMPEG_EXE` — FFmpeg 路径（用于缩略图）
- `TAGS` — 自定义标签列表

```powershell
python config.py   # 自检配置是否就绪
```

### 3. 抓取

```powershell
python twitter_media_downloader.py
```

首次运行需在浏览器中手动登录 Twitter。Cookie 持久化到 Chrome 用户数据目录，后续自动复用。

### 4. 一键处理

```powershell
python pipeline.py
```

自动依次执行：缩略图 → 重命名 → 搬迁到 unprocessed/ → 生成交互审查 HTML。

部分步骤可跳过：
```powershell
python pipeline.py --skip-rename   # 跳过重命名步骤
python pipeline.py --dry-run        # 仅预览，不实际操作
```

### 5. 审查归档

```powershell
# 终端 1：启动后端
python copy_server.py

# 终端 2：浏览器打开 unprocessed/media_table_part1.html
# 选择标签 → 填写物料信息 → 点击"复制本组"
```

### 6. 输出最终目录

```powershell
python html_table_generator.py --mode catalog
# 输出: {COPIED_DIR}/media_table.html
```

## 数据流

```
twitter_media_downloader.py
        │
        ▼
{CRAWL_DIR}/  {images, videos}/
        │  pipeline: rename → thumbnail → transfer
        ▼
{UNPROCESSED_DIR}/  {images, videos, thumbnails}/
        │  html_table_generator --mode review  +  copy_server
        ▼
{COPIED_DIR}/  (最终归档)
        │  html_table_generator --mode catalog
        ▼
media_table.html  (可发布/分享的只读目录)
```

## 备用方案

如果 Twitter 反爬升级导致主抓取器失效：

```powershell
python xcancel_scraper.py    # 通过 Nitter 镜像抓取
python download_from_url.py  # 逐条手动下载
```

## 技术栈

- **浏览器自动化**: [nodriver](https://github.com/ultrafunkamsterdam/nodriver) (CDP 直连, 无 chromedriver)
- **视频下载**: [yt-dlp](https://github.com/yt-dlp/yt-dlp)
- **缩略图**: FFmpeg
- **后端**: Flask + flask-cors
- **HTML 解析**: BeautifulSoup4

## 注意事项

- `config.py` 已被 `.gitignore` 排除，不会被提交到 Git
- 使用 `config.example.py` 作为团队共享的配置模板
- 所有抓取的媒体文件和 `.txt` 信息文件存储在 `BASE_DIR` 下，不纳入版本管理
