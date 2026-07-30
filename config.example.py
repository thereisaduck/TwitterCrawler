"""
配置模板 — 复制为 config.py 并填入你自己的信息。
config.py 已被 .gitignore 排除，不会提交到 Git。
"""

from pathlib import Path
from datetime import datetime

# ===========================
# 目标用户 & 抓取参数
# ===========================
USERNAME = "your_twitter_username"          # 要抓取的目标用户名（不带 @）
MAX_TWEETS = 1500                            # 最大抓取推文数
START_DATE = "2021-01-01"                    # 起始日期
END_DATE = "2026-12-31"                      # 结束日期

# ===========================
# 路径配置
# ===========================
# 所有媒体文件和输出的根目录
BASE_DIR = Path("D:/Your/Media/Path")

# 抓取输出
CRAWL_DIR = BASE_DIR / USERNAME
CRAWL_IMAGE_DIR = CRAWL_DIR / "images"
CRAWL_VIDEO_DIR = CRAWL_DIR / "videos"

# 审查工作区
UNPROCESSED_DIR = BASE_DIR / "unprocessed"
UNPROCESSED_IMAGE_DIR = UNPROCESSED_DIR / "images"
UNPROCESSED_VIDEO_DIR = UNPROCESSED_DIR / "videos"
UNPROCESSED_THUMB_DIR = UNPROCESSED_VIDEO_DIR / "thumbnails"

# 归档输出
COPIED_DIR = BASE_DIR / "copied"
COPIED_THUMB_DIR = COPIED_DIR / "thumbnails"

# HTML 输出文件
HTML_REVIEW_TABLE = UNPROCESSED_DIR / "media_table_selectable.html"
HTML_CATALOG_TABLE = COPIED_DIR / "media_table.html"

# ===========================
# 外部工具路径
# ===========================
CHROME_EXE = Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
CHROME_USER_DATA = BASE_DIR / "ChromeProfile"
YT_DLP_EXE = BASE_DIR / "yt-dlp.exe"        # 下载: https://github.com/yt-dlp/yt-dlp
ARIA2C_EXE = BASE_DIR / "aria2c.exe"          # 可选加速
COOKIE_FILE = BASE_DIR / "cookies_netscape.txt"  # Netscape 格式 Cookie

# ffmpeg (缩略图生成)：https://ffmpeg.org/download.html
FFMPEG_EXE = Path("C:/path/to/ffmpeg/bin/ffmpeg.exe")

# ===========================
# Flask 服务端口
# ===========================
FLASK_PORT = 5678

# ===========================
# 标签（HTML 审查页使用，改成你自己的）
# ===========================
TAGS = ["Tag1", "Tag2", "Tag3", "Tag4", "Tag5", "Tag6"]

# ===========================
# HTTP 请求头
# ===========================
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "image/webp,image/apng,image/*,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://twitter.com/",
}

# ===========================
# 预计算的 datetime 对象
# ===========================
START_DT = datetime.strptime(START_DATE, "%Y-%m-%d")
END_DT = datetime.strptime(END_DATE, "%Y-%m-%d")


# ===========================
# 自动创建必需目录
# ===========================
def ensure_dirs():
    dirs = [
        CRAWL_IMAGE_DIR, CRAWL_VIDEO_DIR,
        UNPROCESSED_IMAGE_DIR, UNPROCESSED_VIDEO_DIR, UNPROCESSED_THUMB_DIR,
        COPIED_DIR, COPIED_THUMB_DIR,
        CHROME_USER_DATA,
    ]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)


ensure_dirs()


def check_tools():
    import os
    tools = {
        "Chrome": CHROME_EXE,
        "yt-dlp": YT_DLP_EXE,
        "ffmpeg": FFMPEG_EXE,
        "aria2c (optional)": ARIA2C_EXE,
    }
    for name, path in tools.items():
        status = "✓" if os.path.exists(str(path)) else "✗"
        print(f"  [{status}] {name}: {path}")


if __name__ == "__main__":
    print("复制此文件为 config.py 并填入你自己的信息。")
    print(f"当前 BASE_DIR: {BASE_DIR}")
