import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import shutil
from flask import Flask, request, jsonify
from flask_cors import CORS

from config import (
    UNPROCESSED_IMAGE_DIR, UNPROCESSED_VIDEO_DIR, UNPROCESSED_THUMB_DIR,
    COPIED_DIR, COPIED_THUMB_DIR, FLASK_PORT,
)

app = Flask(__name__)
CORS(app)

IMAGE_DIR = UNPROCESSED_IMAGE_DIR
VIDEO_DIR = UNPROCESSED_VIDEO_DIR
THUMB_DIR = UNPROCESSED_THUMB_DIR
COPY_TARGET_DIR = COPIED_DIR
THUMB_TARGET_DIR = COPIED_THUMB_DIR

@app.route('/copy-media-group', methods=['POST'])
def copy_media_group():
    data = request.get_json()
    prefix = data.get('prefix')
    tweet_id = data.get('tweet_id')
    info_file = data.get('info_file')
    tags = data.get('tags')
    meta = data.get('meta', {})

    material_date = meta.get("date", "").strip()
    material_name = meta.get("name", "").strip()
    material_desc = meta.get("desc", "").strip()

    if not (material_date and material_name and material_desc):
        return jsonify(success=False, error="物料信息不完整")

    try:
        # 查找源媒体文件
        media_files = list(IMAGE_DIR.glob(f"{prefix}_*_{tweet_id}.jpg")) + \
                     list(VIDEO_DIR.glob(f"{prefix}_*_{tweet_id}.mp4"))

        # 复制媒体文件
        for i, file in enumerate(sorted(media_files)):
            # 新文件名格式: 日期_名称_描述_tweetid[_序号].扩展名
            new_stem = f"{material_date}_{material_name}_{material_desc}_{tweet_id}"
            if len(media_files) > 1:
                new_stem = f"{material_date}_{material_name}_{material_desc}_{i+1}_{tweet_id}"
            new_name = new_stem + file.suffix.lower()
            shutil.copy(file, COPY_TARGET_DIR / new_name)

            # 处理视频缩略图
            if file.suffix.lower() in [".mp4", ".mov", ".avi"]:
                thumb_file = THUMB_DIR / (file.stem + ".jpg")
                if thumb_file.exists():
                    thumb_new_name = new_stem + ".jpg"
                    shutil.copy(thumb_file, THUMB_TARGET_DIR / thumb_new_name)

        # 复制并修改info文件
        info_path = BASE_DIR / info_file
        if not info_path.exists():
            return jsonify(success=False, error="info 文件不存在")

        with open(info_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 添加标签和物料信息到文件头部
        info_output = f"""标签: {tags}
物料时间: {material_date}
物料名称: {material_name}
基本描述: {material_desc}
来源推文ID: {tweet_id}

{content}"""

        # 保存新info文件
        new_info_name = f"{material_date}_{material_name}_{material_desc}_{tweet_id}.txt"
        new_info_path = COPY_TARGET_DIR / new_info_name
        with open(new_info_path, 'w', encoding='utf-8') as f:
            f.write(info_output)

        return jsonify(success=True)

    except Exception as e:
        return jsonify(success=False, error=str(e))

if __name__ == '__main__':
    app.run(port=FLASK_PORT, debug=True)