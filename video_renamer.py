import re
from pathlib import Path


def rename_video_files(directory):
    # 获取目录下所有txt文件（info文件）
    info_files = list(directory.glob("*.txt"))

    for info_file in info_files:
        # 从文件名中提取基础部分（日期和序号）
        base_match = re.match(r"^(\d{8}_\d{3})", info_file.stem)
        if not base_match:
            print(f"跳过不符合命名规则的文件: {info_file.name}")
            continue

        base_name = base_match.group(1)

        # 从txt文件中提取信息
        author_id = "unknown"
        tweet_id = "unknown"

        with open(info_file, 'r', encoding='utf-8') as f:
            for line in f:
                if line.startswith("作者ID:"):
                    author_id = line.split(":")[1].strip()
                elif line.startswith("原推链接:"):
                    url_part = line.split(":", 1)[1].strip()
                    # 提取tweet_id
                    id_match = re.search(r'/status/(\d+)', url_part)
                    if id_match:
                        tweet_id = id_match.group(1)
                    else:
                        last_part = url_part.split('/')[-1]
                        if last_part.isdigit():
                            tweet_id = last_part

        # 重命名txt文件
        new_txt_name = f"{base_name}_{author_id}_{tweet_id}.txt"
        info_file.rename(directory / new_txt_name)

        # 查找同一组的视频文件（相同前缀）
        video_files = sorted(directory.glob(f"{base_name}*.mp4"))

        # 只有一个视频时不加序号，多个视频时加序号
        if len(video_files) == 1:
            new_video_name = f"{base_name}_{author_id}_{tweet_id}.mp4"
            video_files[0].rename(directory / new_video_name)
            print(f"重命名视频: {video_files[0].name} -> {new_video_name}")
        elif len(video_files) > 1:
            for idx, video_file in enumerate(video_files, start=1):
                new_video_name = f"{base_name}_{author_id}_{idx}_{tweet_id}.mp4"
                video_file.rename(directory / new_video_name)
                print(f"重命名视频: {video_file.name} -> {new_video_name}")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    from config import CRAWL_VIDEO_DIR

    video_dir = CRAWL_VIDEO_DIR

    print("开始按照新格式重命名视频文件...")
    print("单个视频格式: {日期序号}_{作者ID}_{推文ID}.mp4")
    print("多个视频格式: {日期序号}_{作者ID}_#{序号}_{推文ID}.mp4")
    rename_video_files(video_dir)
    print("视频重命名完成！")