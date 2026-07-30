import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import subprocess
from config import CRAWL_VIDEO_DIR, UNPROCESSED_THUMB_DIR, FFMPEG_EXE

VIDEO_DIR = CRAWL_VIDEO_DIR
THUMB_DIR = UNPROCESSED_THUMB_DIR
FFMPEG_PATH = str(FFMPEG_EXE)

# 创建缩略图目录
THUMB_DIR.mkdir(parents=True, exist_ok=True)

# 扫描视频文件
video_files = list(VIDEO_DIR.glob("*.mp4"))

# 缩略图生成函数
def generate_thumbnail(video_path: Path):
    thumb_path = THUMB_DIR / (video_path.stem + ".jpg")
    if thumb_path.exists():
        return False  # 已存在，跳过

    cmd = [
        FFMPEG_PATH,
        "-i", str(video_path),
        "-ss", "00:00:01",
        "-vframes", "1",
        "-q:v", "2",
        "-y",
        str(thumb_path)
    ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"✅ 生成缩略图：{thumb_path.name}")
        return True
    except Exception as e:
        print(f"[!] 生成失败: {video_path.name} -> {e}")
        return False

# 主执行流程
success_count = 0
for video in video_files:
    if generate_thumbnail(video):
        success_count += 1

print(f"\n📷 成功生成 {success_count} 个缩略图，目录：{THUMB_DIR}")
