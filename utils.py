"""
共享工具函数 — Twitter Crawler 项目
所有脚本从此模块导入公共函数，消除代码重复。
"""

import re
import requests
from datetime import datetime


# ===========================
# 日志函数
# ===========================
def debug(msg):
    print(f"[DEBUG] {msg}")


def info(msg):
    print(f"[INFO] {msg}")


def success(msg):
    print(f"[\u2713] {msg}")


def error(msg):
    print(f"[\u2717] {msg}")


def warning(msg):
    print(f"[!] {msg}")


# ===========================
# 文件名清理
# ===========================
def sanitize_filename(name: str) -> str:
    """清理文件名中的非法字符（Windows + 通用）"""
    return re.sub(r'[<>:"/\\|?*]', '_', name)


# ===========================
# 日期范围检查
# ===========================
def date_in_range(iso_text: str, start_dt: datetime, end_dt: datetime):
    """检查 ISO 时间字符串是否在指定范围内。

    Returns:
        (bool, datetime | None): (是否在范围内, 解析后的 datetime 对象)
    """
    try:
        dt = datetime.fromisoformat(iso_text.replace("Z", "+00:00")).replace(tzinfo=None)
        if dt < start_dt:
            debug(f"时间过早：{dt} < {start_dt}")
            return False, dt
        elif dt > end_dt:
            debug(f"时间过晚：{dt} > {end_dt}")
            return False, dt
        else:
            debug(f"时间符合范围：{dt}")
            return True, dt
    except Exception as e:
        error(f"时间解析失败：{e}")
        return False, None


# ===========================
# 信息文件读写
# ===========================
def save_info(filepath, tweet_url, dt, tweet_text):
    """保存推文元数据到 .txt 文件"""
    author_id = "?"
    parts = tweet_url.split("/")
    if len(parts) > 3:
        author_id = parts[3]
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"作者ID: {author_id}\n")
        f.write(f"原推链接: {tweet_url}\n")
        f.write(f"时间: {dt.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"\n=== 帖子内容 ===\n{tweet_text}\n")


def parse_info_file(filepath, parse_material=False):
    """解析 .txt 信息文件。

    Args:
        filepath: .txt 文件路径
        parse_material: 是否解析物料字段（物料时间/名称/描述）

    Returns:
        dict with keys: author, url, datetime, text, date, name, desc
    """
    info = {
        "author": "?",
        "url": "",
        "datetime": "",
        "text": "",
        "date": "",
        "name": "",
        "desc": "",
    }
    try:
        with open(filepath, encoding="utf-8") as f:
            lines = f.readlines()
        for line in lines:
            if line.startswith("作者ID:"):
                info["author"] = line.split(":", 1)[1].strip()
            elif line.startswith("原推链接:"):
                info["url"] = line.split(":", 1)[1].strip()
            elif line.startswith("时间:"):
                info["datetime"] = line.split(":", 1)[1].strip()
            elif parse_material and line.startswith("物料时间:"):
                info["date"] = line.split(":", 1)[1].strip()
            elif parse_material and line.startswith("物料名称:"):
                info["name"] = line.split(":", 1)[1].strip()
            elif parse_material and line.startswith("物料描述:"):
                info["desc"] = line.split(":", 1)[1].strip()
        # 提取推文正文
        marker = "=== 帖子内容 ===\n"
        if marker in lines:
            idx = lines.index(marker)
            info["text"] = "".join(lines[idx + 1:]).strip()
    except Exception:
        pass
    return info


# ===========================
# 图片下载
# ===========================
def download_image(url, filepath, headers=None):
    """通过 HTTP GET 下载图片，尝试获取高清版本。

    Args:
        url: 图片 URL
        filepath: 保存路径 (Path 对象)
        headers: 可选的请求头字典
    Returns:
        bool: 是否成功
    """
    try:
        # 尝试获取高清版本
        url_hd = re.sub(r"name=\w+", "name=large", url)
        url_hd = re.sub(r"format=\w+", "format=jpg", url_hd)

        if headers is None:
            headers = {
                'User-Agent': (
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                    'AppleWebKit/537.36 (KHTML, like Gecko) '
                    'Chrome/120.0.0.0 Safari/537.36'
                ),
                'Accept': 'image/webp,image/apng,image/*,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                'Referer': 'https://twitter.com/',
            }

        r = requests.get(url_hd, headers=headers, timeout=15)
        r.raise_for_status()

        with open(filepath, "wb") as f:
            f.write(r.content)

        success(f"图片已保存：{filepath.name}")
        return True
    except Exception as e:
        error(f"图片下载失败：{e}")
        return False
