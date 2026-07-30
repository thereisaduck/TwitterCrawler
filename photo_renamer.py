import re
from pathlib import Path


def rename_files_to_new_format(directory):
    # 获取目录下所有txt文件（info文件）
    info_files = list(directory.glob("*.txt"))

    for info_file in info_files:
        # 从文件名中提取基础部分（日期和序号）
        base_match = re.match(r"^(\d{8}_\d{3})", info_file.stem)
        if not base_match:
            continue

        base_name = base_match.group(1)

        # 从txt文件中提取信息
        author_id = "unknown"
        tweet_id = "unknown"

        # 从txt文件中提取信息
        author_id = "unknown"
        tweet_id = "unknown"

        with open(info_file, 'r', encoding='utf-8') as f:
            for line in f:
                if line.startswith("作者ID:"):
                    author_id = line.split(":")[1].strip()
                elif line.startswith("原推链接:"):
                    # 处理可能的多余空格和特殊字符
                    url_part = line.split(":", 1)[1].strip()

                    # 打印调试信息
                    print(f"原始URL部分: '{url_part}'")

                    # 提取真正的URL（可能包含在<>中或其他格式）
                    if url_part.startswith(('http://', 'https://')):
                        tweet_url = url_part
                    else:
                        # 尝试从各种格式中提取URL
                        url_match = re.search(r'(https?://\S+)', url_part)
                        tweet_url = url_match.group(1) if url_match else url_part

                    # 再次打印调试信息
                    print(f"提取的URL: '{tweet_url}'")

                    # 提取tweet_id
                    if tweet_url:
                        # 方法1：使用正则表达式直接匹配数字ID
                        id_match = re.search(r'/status/(\d+)', tweet_url)
                        if id_match:
                            tweet_id = id_match.group(1)
                        else:
                            # 方法2：如果是纯数字
                            last_part = tweet_url.split('/')[-1]
                            if last_part.isdigit():
                                tweet_id = last_part

                    print(f"提取的tweet_id: '{tweet_id}'")


        # 重命名txt文件（保持原基础名+作者ID+推文ID）
        new_txt_name = f"{base_name}_{author_id}_{tweet_id}.txt"
        info_file.rename(directory / new_txt_name)

        # 重命名对应的图片文件（按新格式）
        for img_file in directory.glob(f"{base_name}_*.jpg"):
            # 提取图片序号（原文件名中的最后一个数字）
            img_index = re.search(r"_(\d+)\.jpg$", img_file.name)
            if img_index:
                img_num = img_index.group(1)
                new_img_name = f"{base_name}_{author_id}_{img_num}_{tweet_id}.jpg"
                img_file.rename(directory / new_img_name)
                print(f"重命名: {img_file.name} -> {new_img_name}")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    from config import CRAWL_IMAGE_DIR

    image_dir = CRAWL_IMAGE_DIR

    print("开始按照新格式重命名文件和图片...")
    print("新格式: {日期序号}_{作者ID}_{图片序号}_{推文ID}.jpg")
    rename_files_to_new_format(image_dir)
    print("重命名完成！")