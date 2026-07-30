"""
HTML 媒体表格生成器 (合并版)
用法:
    python html_table_generator.py                 # 默认: 交互审查模式
    python html_table_generator.py --mode review   # 交互审查 (标签/复制/AJAX)
    python html_table_generator.py --mode catalog  # 只读目录
"""

import sys
from pathlib import Path
from datetime import datetime
from math import ceil

# 项目根目录
sys.path.insert(0, str(Path(__file__).parent))

from config import (
    UNPROCESSED_DIR, UNPROCESSED_IMAGE_DIR, UNPROCESSED_VIDEO_DIR,
    UNPROCESSED_THUMB_DIR, COPIED_DIR, COPIED_THUMB_DIR,
    HTML_CATALOG_TABLE, TAGS,
)
from utils import parse_info_file as _parse_info_file_util


def parse_info_file(filepath):
    """解析信息文件（带物料字段）"""
    return _parse_info_file_util(filepath, parse_material=True)


# ===========================
# Review 模式 (交互式)
# ===========================
def is_group_copied(material_date, material_name, material_desc, tweet_id, media_count):
    """检查整组文件是否已被归档到 copied/"""
    if not all([material_date, material_name, material_desc]):
        return False
    base_name = f"{material_date}_{material_name}_{material_desc}_{tweet_id}"

    info_file = COPIED_DIR / f"{base_name}.txt"
    if not info_file.exists():
        return False

    for i in range(max(1, media_count)):
        stem = f"{base_name}_{i + 1}" if media_count > 1 else base_name
        if not any((COPIED_DIR / f"{stem}{ext}").exists() for ext in ['.jpg', '.mp4']):
            return False
        if (COPIED_DIR / f"{stem}.mp4").exists():
            if not (COPIED_THUMB_DIR / f"{stem}.jpg").exists():
                return False
    return True


def generate_review_table(groups_per_page=50):
    """生成交互式审查 HTML"""
    entries = {}
    for path in list(UNPROCESSED_IMAGE_DIR.glob("*.jpg")) + list(UNPROCESSED_VIDEO_DIR.glob("*.mp4")):
        parts = path.stem.split("_")
        if len(parts) >= 4:
            prefix = "_".join(parts[:2])
            tweet_id = parts[-1]
            entries.setdefault((prefix, tweet_id), []).append(path)

    all_groups = sorted(entries.items(), key=lambda x: x[0][0])
    total_pages = ceil(len(all_groups) / groups_per_page)

    for page_num in range(total_pages):
        rows = []
        index_offset = page_num * groups_per_page
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        page_groups = all_groups[index_offset:index_offset + groups_per_page]

        for group_index, ((prefix, tweet_id), media_list) in enumerate(page_groups, start=1):
            txt_pattern = f"{prefix}_*_{tweet_id}.txt"
            txt_file = next(
                (f for f in UNPROCESSED_IMAGE_DIR.glob(txt_pattern) if f.exists()),
                next((f for f in UNPROCESSED_VIDEO_DIR.glob(txt_pattern) if f.exists()), None)
            )
            if not txt_file:
                print(f"警告: 找不到 {txt_pattern} 的信息文件")
                continue

            info = parse_info_file(txt_file)
            dt, url, text = info["datetime"], info["url"], info["text"]
            md, mn, mdesc = info["date"], info["name"], info["desc"]
            info_rel = txt_file.relative_to(UNPROCESSED_DIR).as_posix()

            group_copied = is_group_copied(md, mn, mdesc, tweet_id, len(media_list))

            row_html = []
            for i, media in enumerate(sorted(media_list)):
                rel_path = media.relative_to(UNPROCESSED_DIR).as_posix()
                if media.suffix.lower() == ".mp4":
                    thumb = UNPROCESSED_THUMB_DIR / (media.stem + ".jpg")
                    if thumb.exists():
                        thumb_path = thumb.relative_to(UNPROCESSED_DIR).as_posix()
                        thumb_tag = f'<img src="{thumb_path}" class="thumbnail">'
                    else:
                        thumb_tag = '<div class="video-icon">🎬</div>'
                else:
                    thumb_tag = f'<img src="{rel_path}" class="thumbnail">'

                row_html.append(f"""
                <tr class="{'copied-row' if group_copied else ''}">
                    <td class='tweet-index'>{index_offset + group_index}</td>
                    <td>{thumb_tag}</td>
                    <td class='content' title="{text}">{text[:100]}{'...' if len(text) > 100 else ''}</td>
                    <td><a href="{url}" target="_blank">原推链接</a></td>
                    <td class='timestamp'>{dt}</td>
                    <td><a href="{rel_path}" target="_blank">{media.name}</a></td>
                </tr>""")

            tag_select_html = ''.join(
                f'<label><input type="checkbox" class="tag-check tag-{prefix}-{tweet_id}" value="{t}">{t}</label>'
                for t in TAGS
            )
            input_fields = f"""
                <label>物料时间: <input type='text' class='meta-input meta-{prefix}-{tweet_id}'
                       data-key='date' value="{md or ''}"></label>
                <label>物料名称: <input type='text' class='meta-input meta-{prefix}-{tweet_id}'
                       data-key='name' value="{mn or ''}"></label>
                <label>基本描述: <input type='text' class='meta-input meta-{prefix}-{tweet_id}'
                       data-key='desc' value="{mdesc or ''}"></label>
            """
            copy_button = (
                "✔ 已复制" if group_copied
                else f"<button onclick=\"copyGroup('{prefix}', '{tweet_id}', '{info_rel}')\">复制本组</button>"
            )

            rows.append(f"""
            <tr class="sep"><td colspan="6"></td></tr>
            <tr class="tag-row {'copied-row' if group_copied else ''}">
                <td colspan="6">
                    选择标签: {tag_select_html}
                    {input_fields}
                    {copy_button}
                </td>
            </tr>
            {''.join(row_html)}""")

        nav_html = ""
        if total_pages > 1:
            nav_html = "<p>页面跳转：" + " | ".join(
                f"<strong>[第 {p+1} 页]</strong>" if p == page_num
                else f'<a href="media_table_part{p+1}.html">[第 {p+1} 页]</a>'
                for p in range(total_pages)
            ) + "</p>"

        html = f"""<!DOCTYPE html>
<html><head>
<meta charset="utf-8">
<title>Twitter 媒体审查（第 {page_num + 1} 页）</title>
<style>
body {{ font-family: Arial, sans-serif; margin: 20px; }}
img.thumbnail {{ max-width: 150px; max-height: 150px; border-radius: 4px; }}
.video-icon {{ width: 150px; height: 150px; background: #e8f4fc; display: flex;
  align-items: center; justify-content: center; border-radius: 4px; color: #1da1f2; font-size: 24px; }}
.copied-row {{ background-color: #e8f5e9; }} .copied-row:hover {{ background-color: #c8e6c9; }}
table {{ width: 100%; border-collapse: collapse; }}
td, th {{ border: 1px solid #ddd; padding: 8px; }}
button {{ cursor: pointer; padding: 5px 10px; }}
label {{ margin-right: 10px; white-space: nowrap; }}
.meta-input {{ width: 100px; margin-right: 15px; }}
.tag-row td {{ padding: 12px 8px; }}
.sep td {{ border: none; height: 10px; }}
.content {{ max-width: 300px; overflow: hidden; text-overflow: ellipsis; }}
.timestamp {{ white-space: nowrap; }}
</style></head>
<body>
<h1>Twitter 媒体审查（第 {page_num + 1} 页 / 共 {total_pages} 页）</h1>
{nav_html}
<table><tbody>{''.join(rows)}</tbody></table>
<p>生成时间: {now}</p>
{nav_html}
<script>
function getSelectedTags(prefix, tweet_id) {{
    return Array.from(document.querySelectorAll('.tag-' + prefix + '-' + tweet_id + ':checked'))
        .map(cb => cb.value).join(';');
}}
function getMetaInfo(prefix, tweet_id) {{
    var inputs = document.querySelectorAll('.meta-' + prefix + '-' + tweet_id);
    var meta = {{}};
    inputs.forEach(function(i) {{ meta[i.dataset.key] = i.value.trim(); }});
    return meta;
}}
function copyGroup(prefix, tweet_id, info_path) {{
    var tags = getSelectedTags(prefix, tweet_id);
    var meta = getMetaInfo(prefix, tweet_id);
    if (!tags) return alert('请先选择至少一个标签');
    if (!meta.date || !meta.name || !meta.desc) return alert('请填写物料时间、名称和描述');
    if (!confirm('确认复制推文组 ' + tweet_id + ' 并添加标签: ' + tags + '？')) return;
    fetch('http://localhost:5678/copy-media-group', {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify({{ prefix: prefix, tweet_id: tweet_id, info_file: info_path, tags: tags, meta: meta }})
    }})
    .then(function(res) {{ return res.json(); }})
    .then(function(data) {{
        if (data.success) location.reload();
        else alert('复制失败: ' + (data.error || '未知错误'));
    }})
    .catch(function(error) {{ alert('请求失败: ' + error); }});
}}
</script>
</body></html>"""

        out_path = UNPROCESSED_DIR / f"media_table_part{page_num+1}.html"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"已生成: {out_path}")


# ===========================
# Catalog 模式 (只读目录)
# ===========================
def generate_catalog_table():
    """生成只读 HTML 目录 (从 copied/ 读取)"""
    entries = {}
    for path in list(COPIED_DIR.glob("*.jpg")) + list(COPIED_DIR.glob("*.mp4")):
        parts = path.stem.split("_")
        if len(parts) >= 4:
            prefix = "_".join(parts[:2])
            tweet_id = parts[-1]
            entries.setdefault((prefix, tweet_id), []).append(path)

    rows = []
    index = 1
    for (prefix, tweet_id), media_list in sorted(entries.items(), key=lambda x: x[0][0]):
        txt_pattern = f"{prefix}_*_{tweet_id}.txt"
        txt_file = next((f for f in COPIED_DIR.glob(txt_pattern) if f.exists()), None)
        if not txt_file:
            print(f"警告: 找不到 {txt_pattern} 的信息文件")
            continue

        info = parse_info_file(txt_file)
        dt, url, text = info["datetime"], info["url"], info["text"]

        rows.append('<tr class="sep"><td colspan="6"></td></tr>')

        for media in sorted(media_list):
            rel_path = media.relative_to(COPIED_DIR).as_posix()
            if media.suffix.lower() == ".mp4":
                thumb_path = COPIED_THUMB_DIR / (media.stem + ".jpg")
                if thumb_path.exists():
                    thumb_rel = thumb_path.relative_to(COPIED_DIR).as_posix()
                    thumb = f'<img src="{thumb_rel}" class="thumbnail">'
                else:
                    thumb = '<div class="video-icon">🎬</div>'
            else:
                thumb = f'<img src="{rel_path}" class="thumbnail">'

            rows.append(f"""
            <tr>
                <td class="tweet-index">{index}</td>
                <td>{thumb}</td>
                <td class="content" title="{text}">{text[:100]}{'...' if len(text) > 100 else ''}</td>
                <td><a href="{url}" target="_blank">原推链接</a></td>
                <td class="timestamp">{dt}</td>
                <td><a href="{rel_path}" target="_blank">{media.name}</a></td>
            </tr>""")
        index += 1

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    html = f"""<!DOCTYPE html>
<html><head>
<meta charset="utf-8">
<title>Twitter 媒体归档目录</title>
<style>
body {{ font-family: Arial, sans-serif; margin: 20px; }}
img.thumbnail {{ max-width: 150px; max-height: 150px; border-radius: 4px; }}
.video-icon {{ width: 150px; height: 150px; background: #e8f4fc; display: flex;
  align-items: center; justify-content: center; border-radius: 4px; color: #1da1f2; font-size: 24px; }}
table {{ width: 100%; border-collapse: collapse; }}
td, th {{ border: 1px solid #ddd; padding: 8px; }}
th {{ background-color: #f8f9fa; }}
tr.sep {{ border-top: 3px solid #1da1f2; }}
.content {{ max-width: 300px; overflow: hidden; text-overflow: ellipsis; }}
.timestamp {{ white-space: nowrap; }}
.tweet-index {{ font-weight: bold; text-align: center; }}
</style></head>
<body>
<h1>Twitter 媒体归档目录</h1>
<table><thead>
<tr><th>#</th><th>媒体</th><th>内容预览</th><th>原推链接</th><th>发布时间</th><th>本地路径</th></tr>
</thead><tbody>
{''.join(rows)}
</tbody></table>
<p>生成时间: {now}</p>
</body></html>"""

    HTML_CATALOG_TABLE.parent.mkdir(parents=True, exist_ok=True)
    with open(HTML_CATALOG_TABLE, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"HTML 目录已生成: {HTML_CATALOG_TABLE}")


# ===========================
# 入口
# ===========================
if __name__ == "__main__":
    mode = "review"
    groups_per_page = 50

    args = sys.argv[1:]
    for i, arg in enumerate(args):
        if arg == "--mode" and i + 1 < len(args):
            mode = args[i + 1]
        elif arg == "--groups" and i + 1 < len(args):
            groups_per_page = int(args[i + 1])

    print("=" * 50)
    if mode == "catalog":
        print("模式: 只读目录 (copied/)")
        generate_catalog_table()
    else:
        print("模式: 交互审查 (unprocessed/)")
        print(f"每页 {groups_per_page} 组")
        generate_review_table(groups_per_page=groups_per_page)
    print("=" * 50)
