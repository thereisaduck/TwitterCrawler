import os
import re
import requests
from pathlib import Path
from datetime import datetime
from time import sleep
from tqdm import tqdm
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains

# -------- 配置 --------
USERNAME = "your_target_username"  # 修改为目标用户名
BASE_URL = f"https://xcancel.com/{USERNAME}"  # 或替换为其它 Nitter 实例
MAX_TWEETS = 20
START_DATE = "2019-04-05"
END_DATE = "2025-07-26"

SAVE_DIR = Path("./downloaded_media")  # 修改为你的保存路径
IMAGE_DIR = SAVE_DIR / "images"
VIDEO_DIR = SAVE_DIR / "videos"
TEXT_DIR = SAVE_DIR / "texts"

IMAGE_DIR.mkdir(parents=True, exist_ok=True)
VIDEO_DIR.mkdir(parents=True, exist_ok=True)
TEXT_DIR.mkdir(parents=True, exist_ok=True)

start_dt = datetime.strptime(START_DATE, "%Y-%m-%d")
end_dt = datetime.strptime(END_DATE, "%Y-%m-%d")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0 Safari/537.36"
}


def sanitize_filename(name: str) -> str:
    return re.sub(r'[^\w\s\-_.]', '_', name)


def parse_datetime(dt_str):
    try:
        return datetime.fromisoformat(dt_str.replace("Z", "+00:00")).replace(tzinfo=None)
    except Exception:
        return None


def in_date_range(dt):
    if dt is None:
        return False
    return start_dt <= dt <= end_dt


def download_file(url, filepath):
    try:
        r = requests.get(url, headers=HEADERS, stream=True, timeout=15)
        r.raise_for_status()
        with open(filepath, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        print(f"[✓] 下载成功: {filepath.name}")
        return True
    except Exception as e:
        print(f"[✗] 下载失败: {filepath.name}，原因: {e}")
        return False


def save_text(tweet_id, dt, content, tweet_url):
    filepath = TEXT_DIR / f"{tweet_id}.txt"
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"时间: {dt}\n")
        f.write(f"链接: {tweet_url}\n\n")
        f.write(content)
    print(f"[✓] 保存文本: {filepath.name}")


def scroll_down(driver):
    driver.execute_script("window.scrollBy(0, document.body.scrollHeight);")


def main():
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options

    options = Options()
    options.add_argument(r"--user-data-dir=C:\Path\To\Your\Chrome\UserData")
    options.add_argument(r'--profile-directory=Default')  # 默认配置文件，若你用其它配置文件改这里

    driver = webdriver.Chrome(options=options)
    driver.get(f"https://xcancel.com/{USERNAME}")

    sleep(3)  # 等待页面加载

    tweet_count = 0
    visited_tweets = set()
    pbar = tqdm(total=MAX_TWEETS, desc="抓取推文", ncols=80)

    last_height = driver.execute_script("return document.body.scrollHeight")
    same_height_count = 0

    while tweet_count < MAX_TWEETS and same_height_count < 5:
        # 找所有推文条目
        tweets = driver.find_elements(By.CSS_SELECTOR, "div.timeline-item")
        new_found = False

        for tweet in tweets:
            if tweet_count >= MAX_TWEETS:
                break

            try:
                link_el = tweet.find_element(By.CSS_SELECTOR, "a[href*='/i/status/']")
                tweet_url = link_el.get_attribute("href")
                tweet_id = tweet_url.split("/")[-1]
                if tweet_id in visited_tweets:
                    continue

                time_el = tweet.find_element(By.TAG_NAME, "time")
                dt_str = time_el.get_attribute("datetime")
                dt = parse_datetime(dt_str)
                if not in_date_range(dt):
                    continue

                content_el = tweet.find_element(By.CSS_SELECTOR, "div.tweet-content")
                tweet_text = content_el.text.strip()

                save_text(tweet_id, dt, tweet_text, tweet_url)

                # 下载图片
                imgs = tweet.find_elements(By.CSS_SELECTOR, "a.still-image")
                for i, img_el in enumerate(imgs):
                    img_url = img_el.get_attribute("href")
                    filename = IMAGE_DIR / f"{dt.strftime('%Y%m%d')}_{tweet_id}_img{i + 1}.jpg"
                    download_file(img_url, filename)

                # 下载视频
                try:
                    video_el = tweet.find_element(By.TAG_NAME, "video")
                    video_url = video_el.get_attribute("src")
                    if video_url:
                        filename = VIDEO_DIR / f"{dt.strftime('%Y%m%d')}_{tweet_id}.mp4"
                        download_file(video_url, filename)
                except:
                    pass

                visited_tweets.add(tweet_id)
                tweet_count += 1
                pbar.update(1)
                new_found = True

            except Exception as e:
                print(f"[!] 解析单条推文失败: {e}")

        # 滚动加载更多
        scroll_down(driver)
        sleep(2)
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            same_height_count += 1
            print(f"[ℹ] 页面高度未变，连续{same_height_count}次")
        else:
            same_height_count = 0
        last_height = new_height

    pbar.close()
    print(f"\n抓取完成，总推文数：{tweet_count}")
    input("浏览器保持打开，按回车退出...")
    driver.quit()


if __name__ == "__main__":
    main()
