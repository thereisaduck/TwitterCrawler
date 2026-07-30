"""
自动搬迁工具 — 将抓取目录的文件移动到审查工作区。
从 {USERNAME}/{images,videos}/ → unprocessed/{images,videos}/
支持去重：已存在则跳过。
"""

import shutil
from pathlib import Path
from config import (
    CRAWL_IMAGE_DIR, CRAWL_VIDEO_DIR,
    UNPROCESSED_IMAGE_DIR, UNPROCESSED_VIDEO_DIR,
)
from utils import info, success, warning, error


def transfer_images(dry_run=False):
    """搬迁图片和对应的 .txt 信息文件"""
    count = 0
    skipped = 0

    for src in sorted(CRAWL_IMAGE_DIR.glob("*")):
        dst = UNPROCESSED_IMAGE_DIR / src.name
        if dst.exists():
            skipped += 1
            continue
        if not dry_run:
            shutil.copy2(src, dst)
        count += 1

    if count:
        success(f"图片: 搬迁 {count} 个, 跳过 {skipped} 个 (已存在)")
    else:
        info(f"图片: 无新文件 ({skipped} 个已存在)")
    return count


def transfer_videos(dry_run=False):
    """搬迁视频和对应的 .txt 信息文件"""
    count = 0
    skipped = 0

    for src in sorted(CRAWL_VIDEO_DIR.glob("*")):
        dst = UNPROCESSED_VIDEO_DIR / src.name
        if dst.exists():
            skipped += 1
            continue
        if not dry_run:
            shutil.copy2(src, dst)
        count += 1

    if count:
        success(f"视频: 搬迁 {count} 个, 跳过 {skipped} 个 (已存在)")
    else:
        info(f"视频: 无新文件 ({skipped} 个已存在)")
    return count


def transfer_all(dry_run=False):
    """执行全部搬迁"""
    print("\n" + "=" * 50)
    print("自动搬迁: 抓取目录 → 审查工作区")
    print("=" * 50)
    print(f"源 (图片): {CRAWL_IMAGE_DIR}")
    print(f"源 (视频): {CRAWL_VIDEO_DIR}")
    print(f"目标:      {UNPROCESSED_IMAGE_DIR.parent}")
    print()

    if dry_run:
        warning("DRY RUN 模式 — 不会实际复制文件")

    img_count = transfer_images(dry_run=dry_run)
    vid_count = transfer_videos(dry_run=dry_run)
    total = img_count + vid_count

    print()
    if total == 0:
        info("没有新文件需要搬迁。")
    else:
        success(f"搬迁完成！共 {total} 个新文件。")

    return total


if __name__ == "__main__":
    import sys
    dry = "--dry-run" in sys.argv
    transfer_all(dry_run=dry)
