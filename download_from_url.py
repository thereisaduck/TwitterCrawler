import os
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse


def download_media_from_tweet(url, save_path='downloaded_media'):
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }

        response = requests.get(url, headers=headers)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')
        media_urls = []

        # 方法1：通过视频容器特征识别
        video_containers = soup.find_all('div', {
            'class': re.compile(r'r-1p0dtai|r-1d2f490|r-u8s1d|r-zchlnj|r-ipm5af|r-1loqt21')
        })

        for container in video_containers:
            # 在容器内查找video标签
            video = container.find('video')
            if video:
                # 优先获取最高画质视频
                if 'src' in video.attrs:
                    media_urls.append(video['src'])
                else:
                    # 检查source标签
                    sources = video.find_all('source')
                    if sources:
                        # 获取最后一个source（通常是最高画质）
                        best_source = sources[-1]
                        if 'src' in best_source.attrs:
                            media_urls.append(best_source['src'])

        # 方法2：备用方案 - 直接查找video标签
        if not video_containers:
            video_tags = soup.find_all('video')
            for video in video_tags:
                if 'src' in video.attrs:
                    media_urls.append(video['src'])
                else:
                    sources = video.find_all('source')
                    if sources:
                        best_source = sources[-1]
                        if 'src' in best_source.attrs:
                            media_urls.append(best_source['src'])

        # 方法3：通过data-testid属性识别（如果存在）
        testid_videos = soup.find_all('div', {'data-testid': re.compile('video.*')})
        for container in testid_videos:
            video = container.find('video')
            if video:
                if 'src' in video.attrs:
                    media_urls.append(video['src'])
                else:
                    sources = video.find_all('source')
                    if sources:
                        best_source = sources[-1]
                        if 'src' in best_source.attrs:
                            media_urls.append(best_source['src'])

        # 图片识别
        img_tags = soup.find_all('img')
        for img in img_tags:
            if 'src' in img.attrs and 'media' in img['src']:
                img_url = img['src'].split('?')[0]
                if 'name=large' in img['src'] or 'format=jpg' in img['src']:
                    img_url = img_url.replace('name=large', 'name=orig')
                    img_url = img_url.replace('format=jpg', 'format=png')
                media_urls.append(img_url)

        # 去重
        media_urls = list(set(media_urls))

        if not media_urls:
            print("未找到任何媒体内容")
            return

        os.makedirs(save_path, exist_ok=True)

        for i, media_url in enumerate(media_urls):
            try:
                parsed_url = urlparse(media_url)
                filename = os.path.basename(parsed_url.path)
                if not filename:
                    filename = f"media_{i}"

                if '.' not in filename:
                    if 'video' in media_url:
                        filename += '.mp4'
                    else:
                        filename += '.jpg'

                print(f"正在下载: {media_url}")
                media_response = requests.get(media_url, headers=headers, stream=True)
                media_response.raise_for_status()

                filepath = os.path.join(save_path, filename)
                with open(filepath, 'wb') as f:
                    for chunk in media_response.iter_content(chunk_size=8192):
                        f.write(chunk)

                print(f"已保存为: {filepath}")

            except Exception as e:
                print(f"下载 {media_url} 失败: {str(e)}")

    except Exception as e:
        print(f"处理推文时出错: {str(e)}")


if __name__ == "__main__":
    tweet_url = input("请输入Twitter/X推文URL: ")
    custom_path = input("请输入保存路径（留空则使用默认'downloaded_media'）: ").strip()

    if custom_path:
        download_media_from_tweet(tweet_url, custom_path)
    else:
        download_media_from_tweet(tweet_url)