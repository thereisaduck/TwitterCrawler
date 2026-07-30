"""
一键流水线 — 串联项目全部处理步骤。
用法:
    python pipeline.py              # 全流程
    python pipeline.py --skip-rename  # 跳过重命名
    python pipeline.py --dry-run     # 仅查看，不实际操作
"""

import sys
import subprocess
from pathlib import Path

# 确保项目根目录在 sys.path 中
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    CRAWL_VIDEO_DIR, FFMPEG_EXE,
)
from utils import info, success, error, warning


def run_script(script_name, description):
    """运行项目中的 Python 脚本"""
    script_path = PROJECT_ROOT / script_name
    if not script_path.exists():
        warning(f"跳过: {script_name} 不存在")
        return True

    print(f"\n{'─' * 50}")
    print(f"▶ {description}")
    print(f"  脚本: {script_name}")
    print(f"{'─' * 50}")

    result = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(PROJECT_ROOT),
    )
    if result.returncode != 0:
        error(f"步骤失败: {description} (退出码 {result.returncode})")
        return False
    success(f"完成: {description}")
    return True


def main():
    dry_run = "--dry-run" in sys.argv
    skip_rename = "--skip-rename" in sys.argv

    print("=" * 55)
    print("  Twitter Crawler — 一键流水线")
    print("=" * 55)
    print(f"  项目目录: {PROJECT_ROOT}")
    if dry_run:
        warning("  DRY RUN 模式")

    steps = [
        # Step 1: 缩略图
        ("generate_thumbnails.py", "生成视频缩略图 (FFmpeg)"),
        # Step 2: 重命名
        ("photo_renamer.py", "图片文件重命名"),
        ("video_renamer.py", "视频文件重命名"),
        # Step 3: 自动搬迁
        ("transfer.py", "自动搬迁 → unprocessed/"),
        # Step 4: 生成交互审查 HTML
        ("html_table_generator.py", "生成交互审查 HTML 页面"),
    ]

    if skip_rename:
        steps = [s for s in steps if "renamer" not in s[0]]

    failed = False
    for script, desc in steps:
        if dry_run:
            info(f"[DRY RUN] 将执行: {script} — {desc}")
        else:
            if not run_script(script, desc):
                failed = True
                break

    print("\n" + "=" * 55)
    if failed:
        error("流水线中断（有步骤失败）")
    else:
        success("流水线完成！")
        print()
        print("下一步:")
        print("  1. 启动后端:  python copy_server.py")
        print("  2. 打开 HTML: 浏览器打开审查页面")
        print("  3. 审查标注后, 点 Copy 按钮归档到 copied/")
        print("  4. 生成最终目录:")
        print("       python html_table_generator.py --mode catalog")
    print("=" * 55)


if __name__ == "__main__":
    main()
