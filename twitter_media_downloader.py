# twitter_media_downloader_v3_nodriver.py
import os
import re
import json
import random
import asyncio
import requests
import subprocess
from pathlib import Path
from datetime import datetime
from time import sleep
from tqdm import tqdm
from bs4 import BeautifulSoup
import nodriver as uc

# ── 从统一配置和工具库导入 ──
from config import (
    USERNAME, MAX_TWEETS, START_DATE, END_DATE, START_DT, END_DT,
    CHROME_USER_DATA, CHROME_EXE,
    CRAWL_IMAGE_DIR as IMAGE_DIR, CRAWL_VIDEO_DIR as VIDEO_DIR,
    YT_DLP_EXE, ARIA2C_EXE, COOKIE_FILE, HEADERS,
)
from utils import (
    debug, info, success, error, warning,
    sanitize_filename, date_in_range, save_info, download_image,
)

# 确保目录存在
IMAGE_DIR.mkdir(parents=True, exist_ok=True)
VIDEO_DIR.mkdir(parents=True, exist_ok=True)

# 内部包装：使用 config 中的日期范围
_start = START_DT
_end = END_DT

def _date_in_range(iso_text):
    return date_in_range(iso_text, _start, _end)


def download_video(tweet_url, prefix, output_path):
    """使用yt-dlp下载视频（使用外部Cookie文件）"""
    yt_dlp = str(YT_DLP_EXE)

    safe_prefix = sanitize_filename(prefix)
    output_template = f"{safe_prefix}_%(title)s.%(ext)s"

    cookie_file_path = str(COOKIE_FILE)

    cmd = [
        yt_dlp,
        tweet_url,
        # 使用外部Cookie文件，指定路径
        "--cookies", cookie_file_path,
        # 视频格式选择：优先mp4
        "-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        # 合并输出为mp4
        "--merge-output-format", "mp4",
        # 网络设置
        "--no-check-certificates",
        "--retries", "10",
        "--fragment-retries", "10",
        "--socket-timeout", "15",
        # 输出模板
        "--output", str(output_path / output_template),
        # 不记录Cookie到文件（安全）
        "--no-cookies-from-browser",
    ]

    # 可选：如果存在aria2c，添加它以加速下载（保持你原来的设置）
    aria2c_path = str(ARIA2C_EXE)
    if os.path.exists(aria2c_path):
        cmd.extend(["--external-downloader", "aria2c", "--external-downloader-args", "-x 8 -s 8 -k 1M"])

    try:
        info(f"开始下载视频：{tweet_url}")
        result = subprocess.run(cmd, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)

        if result.returncode == 0:
            success(f"视频下载完成：{tweet_url}")
            return True
        else:
            error(f"视频下载失败：{result.stderr.strip()}")
            # 保存链接供手动下载
            links_file = output_path / "manual_download_links.txt"
            with open(links_file, "a", encoding="utf-8") as f:
                f.write(f"{tweet_url}\n")
            return False
    except Exception as e:
        error(f"下载过程异常：{e}")
        return False


async def human_scroll(tab):
    """模拟人类滚动行为（nodriver 异步版）"""
    try:
        scroll_by = random.randint(800, 2500)
        await tab.evaluate(f"window.scrollBy(0, {scroll_by})")
        wait_time = random.uniform(1.5, 3.5)
        await asyncio.sleep(wait_time)
        if random.random() < 0.1:
            await tab.evaluate("window.scrollBy(0, -200)")
            await asyncio.sleep(0.5)
    except Exception as e:
        debug(f"滚动时出错：{e}")
        await tab.evaluate("window.scrollBy(0, 1000)")
        await asyncio.sleep(2)


async def check_login_state(tab):
    """检查是否已登录 — nodriver 异步版"""
    try:
        await asyncio.sleep(3)

        # 1) URL 维度：是否被重定向到登录页
        current_url = tab.url.lower()
        if "login" in current_url or "i/flow/login" in current_url:
            debug("URL 包含 login → 未登录")
            return False

        # 2) 检查页面是否包含推文文章
        try:
            articles = await tab.select_all("article")
            if articles and len(articles) > 0:
                debug(f"找到 {len(articles)} 条推文 → 已登录")
                return True
        except Exception:
            pass

        # 3) 检查是否存在发文按钮（登录态特征）
        try:
            el = await tab.select('[data-testid="SideNav_NewTweet_Button"]')
            if el:
                debug("找到发推按钮 → 已登录")
                return True
        except Exception:
            pass

        warning("无法确定登录状态，默认当作已登录继续尝试")
        return True  # 宁可放过也不卡住

    except Exception as e:
        debug(f"检查登录状态时出错：{e}")
        return False


async def manual_login_assistant(tab):
    """手动登录助手 — nodriver 异步版"""
    print("\n" + "=" * 60)
    print("需要手动登录X/Twitter")
    print("请按照以下步骤操作：")
    print("1. 在弹出的浏览器窗口中手动登录X账号")
    print("2. 完成所有验证（包括人机验证、邮箱验证码等）")
    print("3. 登录成功后，浏览器会自动跳转到主页")
    print("4. 回到此命令行窗口，按回车键继续...")
    print("=" * 60)

    input("准备好后按回车键，浏览器将打开登录页面...")

    login_url = "https://twitter.com/i/flow/login"
    print(f"打开登录页面: {login_url}")
    await tab.get(login_url)
    await asyncio.sleep(5)

    print("\n请在浏览器中完成登录...")
    print("注意：完成登录后，X可能会跳转到主页或时间线")
    print("当你看到自己的时间线内容时，表示登录成功")
    print("然后回到这里按回车键继续程序...\n")

    input("登录成功后按回车键继续...")

    if await check_login_state(tab):
        print("[✓] 手动登录成功！")
        return True
    else:
        print("[✗] 登录状态验证失败，请检查是否真的登录成功")
        return False


# ==================== 主函数 ====================
async def main():
    print("\n" + "=" * 60)
    print("X/Twitter 媒体下载器 v3 (nodriver 引擎)")
    print("=" * 60)

    # 检查yt-dlp是否存在
    yt_dlp_path = r"D:\Editing\BuDang\yt-dlp.exe"
    if not os.path.exists(yt_dlp_path):
        warning(f"未找到 yt-dlp.exe 在 {yt_dlp_path}")
        warning("视频下载功能可能无法正常工作")

    print("\n[INFO] 正在初始化浏览器...")
    print(f"[INFO] 使用用户数据目录: {CHROME_USER_DATA}")

    browser = None
    tab = None

    try:
        # nodriver 通过 CDP 控制 Chrome，自带反检测
        browser = await uc.start(
            user_data_dir=CHROME_USER_DATA,
            browser_executable_path=str(CHROME_EXE),
            headless=False,
        )
        # nodriver 默认打开一个空白 tab
        tab = browser.main_tab
        success("浏览器启动成功")

        target_url = f"https://twitter.com/{USERNAME}"
        info(f"访问目标主页：{target_url}")
        await tab.get(target_url)

        # 检查登录状态
        print("\n[INFO] 检查登录状态...")
        if await check_login_state(tab):
            success("已检测到有效登录状态")
        else:
            warning("未检测到登录状态，需要登录")
            if not await manual_login_assistant(tab):
                error("登录失败，程序退出")
                browser.stop()
                return
            await tab.get(target_url)
            await asyncio.sleep(5)

        # 等待页面加载
        print("\n[INFO] 等待页面内容加载...")
        page_loaded = False

        for attempt in range(5):
            await asyncio.sleep(2)
            try:
                articles = await tab.select_all("article")
                if articles and len(articles) > 0:
                    success(f"页面推文已加载（第 {attempt+1} 次尝试，找到 {len(articles)} 条）")
                    page_loaded = True
                    break
            except Exception:
                pass
            warning(f"等待超时，尝试滚动触发加载...（{attempt+1}/5）")
            await tab.evaluate("window.scrollBy(0, 500)")
            await asyncio.sleep(1.5)

        if not page_loaded:
            error("无法加载页面推文内容！")
            error("请检查浏览器页面是否被拦截、是否需要手动完成验证")
            print("\n浏览器保持打开，你可以手动检查。")
            input("按回车键退出...")
            browser.stop()
            return

        processed = set()
        tweet_count = 0
        date_counter = {}
        same_scroll_count = 0
        max_same_scroll = 500

        print(f"\n[INFO] 开始抓取，最大推文数：{MAX_TWEETS}")
        print(f"[INFO] 时间范围：{START_DATE} 至 {END_DATE}")

        progress = tqdm(total=MAX_TWEETS, desc="抓取进度", ncols=80, unit="tweet")

        while tweet_count < MAX_TWEETS and same_scroll_count < max_same_scroll:
            # 获取页面 HTML
            html = await tab.get_content()
            soup = BeautifulSoup(html, "html.parser")
            articles = soup.find_all("article")

            new_tweet_found = False

            if not articles:
                warning("当前页面未找到任何推文，尝试滚动...")
                await human_scroll(tab)
                same_scroll_count += 1
                continue

            info(f"当前页面找到 {len(articles)} 篇推文")

            for article in articles:
                links = article.find_all("a", href=True)
                tweet_links = [a["href"] for a in links if "/status/" in a["href"]]

                if not tweet_links:
                    continue

                tweet_url = "https://twitter.com" + tweet_links[0]
                tweet_id = tweet_url.split("/")[-1]

                if tweet_id in processed:
                    continue

                date_tag = article.find("time")
                if not date_tag:
                    continue

                in_range, dt = _date_in_range(date_tag.get("datetime", ""))
                if not in_range:
                    continue

                tweet_text_div = article.find('div', {'data-testid': 'tweetText'})
                tweet_text = tweet_text_div.get_text(strip=True) if tweet_text_div else ""

                dt_str = dt.strftime("%Y%m%d")
                count = date_counter.get(dt_str, 0) + 1
                date_counter[dt_str] = count
                base = f"{dt_str}_{count:03d}"

                processed.add(tweet_id)
                tweet_count += 1
                new_tweet_found = True
                progress.update(1)

                author_id = "unknown"
                if len(tweet_url.split("/")) > 3:
                    author_id = tweet_url.split("/")[3]

                info(f"发现新推文 #{tweet_count}: {dt_str} - {author_id}/{tweet_id}")

                # 处理图片
                img_patterns = ["pbs.twimg.com/media"]
                img_tags = []
                for pattern in img_patterns:
                    found = article.find_all("img", src=re.compile(re.escape(pattern)))
                    img_tags.extend(found)

                if img_tags:
                    info(f"推文包含 {len(img_tags)} 张图片")
                    info_file = IMAGE_DIR / f"{base}_{author_id}_{tweet_id}.txt"
                    save_info(info_file, tweet_url, dt, tweet_text)
                    for i, tag in enumerate(img_tags):
                        img_url = tag.get("src")
                        if img_url:
                            if not img_url.startswith("http"):
                                img_url = "https://" + img_url
                            filename = IMAGE_DIR / f"{base}_{author_id}_{i + 1:02d}_{tweet_id}.jpg"
                            download_image(img_url, filename)

                # 处理视频
                video_indicators = [
                    article.find("div", {"data-testid": re.compile(r"video.*")}),
                    article.find("video"),
                    article.find("div", {"class": re.compile(r".*video.*")}),
                    article.find("a", href=re.compile(r".*video.*"))
                ]
                has_video = any(indicator for indicator in video_indicators if indicator)

                if has_video:
                    info(f"推文包含视频内容")
                    info_file = VIDEO_DIR / f"{base}_{author_id}_{tweet_id}.txt"
                    save_info(info_file, tweet_url, dt, tweet_text)
                    video_success = download_video(tweet_url, f"{base}_{author_id}", VIDEO_DIR)
                    if not video_success:
                        warning(f"视频下载失败，链接已保存供手动下载")

                if tweet_count >= MAX_TWEETS:
                    break

            if new_tweet_found:
                same_scroll_count = 0
            else:
                same_scroll_count += 1
                warning(f"连续 {same_scroll_count} 次滚动未发现新推文")

            if same_scroll_count < max_same_scroll and tweet_count < MAX_TWEETS:
                await human_scroll(tab)
                await asyncio.sleep(random.uniform(1.0, 2.0))

        progress.close()

        print("\n" + "=" * 60)
        print("抓取完成统计：")
        print(f"总共处理推文数：{tweet_count}")
        print(f"图片保存目录：{IMAGE_DIR}")
        print(f"视频保存目录：{VIDEO_DIR}")

        if same_scroll_count >= max_same_scroll:
            print("提示：达到连续滚动无新内容上限，可能已抓取完所有可见推文")

        print("\n浏览器窗口保持打开，按回车键退出...")
        input()
        browser.stop()
        success("程序正常退出")

    except KeyboardInterrupt:
        warning("\n用户中断程序")
        print("\n浏览器窗口保持打开，你可以手动检查页面状态。")
        input("按回车键关闭浏览器并退出...")
        try:
            if browser:
                browser.stop()
        except:
            pass
        print("[INFO] 程序已退出")
    except Exception as e:
        error(f"程序运行出错：{e}")
        import traceback
        traceback.print_exc()
        print("\n" + "=" * 60)
        print("⚠ 浏览器窗口保持打开，请检查页面状态！")
        print("   - 看看页面是否显示了推文内容")
        print("   - 看看 URL 是否被重定向到了登录页")
        print("   - 可以手动 F5 刷新试试")
        print("=" * 60)
        input("\n按回车键关闭浏览器并退出...")
        try:
            if browser:
                browser.stop()
        except:
            pass
        error("程序异常退出")


# ==================== 程序入口 ====================
if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("X/Twitter 媒体下载器 v3 (nodriver)")
    print("=" * 70)
    print("引擎：nodriver (CDP 直连, 无 chromedriver)")
    print("\n此程序将：")
    print("1. 使用独立的Chrome用户数据目录保持登录状态")
    print("2. 自动滚动抓取指定用户的所有推文")
    print("3. 下载推文中的图片和视频")
    print("4. 按日期整理保存文件")
    print("\n首次使用需要手动登录一次，后续自动保持登录")
    print("=" * 70 + "\n")

    print(f"目标用户：@{USERNAME}")
    print(f"保存路径：{IMAGE_DIR.parent}")
    print(f"Chrome用户数据目录：{CHROME_USER_DATA}")

    confirm = input("\n确认配置无误？(y/n): ").strip().lower()

    if confirm == 'y':
        asyncio.run(main())
    else:
        print("请在 config.py 中修改配置后重新运行")