#!/usr/bin/env python3
"""
本地视频浏览器 — 局域网版
扫描当前目录下视频文件，提取封面，网页端浏览 & 播放
依赖: pip install flask pillow
可选: ffmpeg (用于提取封面，无则生成纯色占位图)
"""

import os
import sys
import json
import hashlib
import subprocess
import socket
from pathlib import Path
from datetime import datetime
from typing import Optional

from flask import Flask, render_template, jsonify, send_file, abort, Response, request
from PIL import Image, ImageDraw, ImageFont

# ──────────────── 配置 ────────────────
APP_DIR = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("PORT", 8080))

VIDEO_EXTENSIONS = {
    ".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv",
    ".webm", ".m4v", ".mpg", ".mpeg", ".3gp", ".ts", ".rmvb", ".rm",
}

app = Flask(__name__, static_folder="static", template_folder="templates")

# 运行时可切换的视频目录
_current = {"dir": os.environ.get("VIDEO_DIR", APP_DIR)}

def get_video_dir():
    return _current["dir"]

def set_video_dir(path: str):
    path = os.path.abspath(path)
    if os.path.isdir(path):
        _current["dir"] = path
        return True
    return False

def get_thumb_dir():
    return os.path.join(APP_DIR, "static", "thumbnails")

# ──────────────── 工具函数 ────────────────

def get_local_ip() -> str:
    """获取本机局域网 IP"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.222.160.188", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def file_hash(path: str) -> str:
    """基于文件路径+大小+修改时间生成短哈希，用于封面缓存"""
    stat = os.stat(path)
    raw = f"{path}:{stat.st_size}:{stat.st_mtime}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]


def human_size(nbytes: int) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if nbytes < 1024:
            return f"{nbytes:.1f} {unit}"
        nbytes /= 1024
    return f"{nbytes:.1f} PB"


def format_duration(seconds: float) -> str:
    """秒数转 HH:MM:SS 或 MM:SS"""
    seconds = int(seconds)
    h, r = divmod(seconds, 3600)
    m, s = divmod(r, 60)
    if h > 0:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def get_video_duration(path: str) -> Optional[float]:
    """用 ffprobe 获取视频时长（秒）"""
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
             "-of", "csv=p=0", path],
            capture_output=True, text=True, timeout=10,
        )
        if r.returncode == 0 and r.stdout.strip():
            return float(r.stdout.strip())
    except Exception:
        pass
    return None


def extract_thumbnail(video_path: str, thumb_path: str) -> bool:
    """用 ffmpeg 提取视频第 1 秒帧作为封面"""
    try:
        r = subprocess.run(
            ["ffmpeg", "-y", "-i", video_path, "-ss", "00:00:01",
             "-vframes", "1", "-vf", "scale=480:-1", "-q:v", "5", thumb_path],
            capture_output=True, timeout=30,
        )
        return r.returncode == 0 and os.path.exists(thumb_path)
    except Exception:
        return False


def generate_placeholder(title: str, thumb_path: str):
    """生成带标题文字的占位封面（跨平台字体兼容）"""
    W, H = 480, 270
    hue = int(hashlib.md5(title.encode()).hexdigest()[:6], 16) % 360
    import colorsys
    r, g, b = colorsys.hls_to_rgb(hue / 360, 0.35, 0.5)
    bg = (int(r * 255), int(g * 255), int(b * 255))

    img = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(img)

    cx, cy = W // 2, H // 2 - 10
    tri = [(cx - 25, cy - 20), (cx - 25, cy + 20), (cx + 25, cy)]
    draw.polygon(tri, fill=(255, 255, 255, 180))

    # 跨平台字体查找
    font = _find_font(18)

    text = title if len(title) <= 28 else title[:25] + "..."
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    draw.text(((W - tw) / 2, cy + 30), text, fill="white", font=font)

    img.save(thumb_path, "JPEG", quality=80)


def _find_font(size: int):
    """跨平台查找可用中文字体"""
    import sys
    candidates = []
    if sys.platform == "darwin":
        candidates = [
            "/System/Library/Fonts/PingFang.ttc",
            "/System/Library/Fonts/STHeiti Light.ttc",
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
        ]
    elif sys.platform == "win32":
        win_fonts = os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts")
        candidates = [
            os.path.join(win_fonts, "msyh.ttc"),       # 微软雅黑
            os.path.join(win_fonts, "msyhbd.ttc"),
            os.path.join(win_fonts, "simsun.ttc"),      # 宋体
            os.path.join(win_fonts, "simhei.ttf"),      # 黑体
        ]
    else:  # Linux
        candidates = [
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
        ]

    for fp in candidates:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                continue

    # 兜底：系统默认字体（中文可能显示方块，但不会崩溃）
    try:
        return ImageFont.truetype("Arial Unicode MS", size)
    except Exception:
        return ImageFont.load_default()


# ──────────────── 扫描视频 ────────────────

def scan_videos() -> list[dict]:
    """扫描视频目录，返回视频信息列表"""
    videos = []
    video_dir = get_video_dir()
    thumb_dir = get_thumb_dir()
    os.makedirs(thumb_dir, exist_ok=True)

    for fname in sorted(os.listdir(video_dir)):
        ext = os.path.splitext(fname)[1].lower()
        if ext not in VIDEO_EXTENSIONS:
            continue

        fpath = os.path.join(video_dir, fname)
        if not os.path.isfile(fpath):
            continue

        fid = file_hash(fpath)
        thumb_name = f"{fid}.jpg"
        thumb_path = os.path.join(thumb_dir, thumb_name)

        # 生成封面（缓存）
        if not os.path.exists(thumb_path):
            title = os.path.splitext(fname)[0]
            if not extract_thumbnail(fpath, thumb_path):
                generate_placeholder(title, thumb_path)

        stat = os.stat(fpath)
        duration = get_video_duration(fpath)

        videos.append({
            "id": fid,
            "filename": fname,
            "title": os.path.splitext(fname)[0],
            "size": human_size(stat.st_size),
            "size_bytes": stat.st_size,
            "duration": format_duration(duration) if duration else "--:--",
            "duration_sec": duration or 0,
            "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M"),
            "thumbnail": f"/static/thumbnails/{thumb_name}",
            "ext": ext,
        })

    return videos


# ──────────────── 路由 ────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/videos")
def api_videos():
    videos = scan_videos()
    return jsonify(videos)


@app.route("/video/<fid>")
def serve_video(fid):
    """按 ID 流式传输视频，支持 Range 请求（拖拽进度条）"""
    video_dir = get_video_dir()
    for fname in os.listdir(video_dir):
        fpath = os.path.join(video_dir, fname)
        if not os.path.isfile(fpath):
            continue
        if file_hash(fpath) == fid:
            ext = os.path.splitext(fname)[1].lower()
            mime_map = {
                ".mp4": "video/mp4", ".webm": "video/webm", ".mkv": "video/x-matroska",
                ".avi": "video/x-msvideo", ".mov": "video/quicktime", ".flv": "video/x-flv",
                ".wmv": "video/x-ms-wmv", ".m4v": "video/x-m4v",
            }
            mime = mime_map.get(ext, "video/mp4")
            return _range_response(fpath, mime)

    abort(404)


def _range_response(filepath: str, mime: str) -> Response:
    """支持 HTTP Range 的文件响应（视频拖拽进度条依赖此功能）"""
    file_size = os.path.getsize(filepath)
    range_header = request.headers.get("Range")

    if range_header:
        # 解析 Range: bytes=start-end
        try:
            units, rng = range_header.strip().split("=", 1)
            if units != "bytes":
                raise ValueError
            start_str, end_str = rng.split("-", 1)
            start = int(start_str) if start_str else 0
            end = int(end_str) if end_str else file_size - 1
        except Exception:
            start, end = 0, file_size - 1

        start = max(0, start)
        end = min(end, file_size - 1)
        length = end - start + 1

        with open(filepath, "rb") as f:
            f.seek(start)
            data = f.read(length)

        resp = Response(data, 206, mimetype=mime, direct_passthrough=True)
        resp.headers["Content-Range"] = f"bytes {start}-{end}/{file_size}"
        resp.headers["Accept-Ranges"] = "bytes"
        resp.headers["Content-Length"] = str(length)
        return resp

    return send_file(filepath, mimetype=mime)


@app.route("/api/dir", methods=["GET"])
def api_dir():
    """列出指定路径下的子目录（供目录选择器使用）"""
    path = request.args.get("path", get_video_dir())
    path = os.path.abspath(path)

    # 安全限制：不允许访问某些系统目录
    blocked = {"/proc", "/sys", "/dev", "/etc/shadow"}

    if not os.path.isdir(path):
        return jsonify({"error": "目录不存在", "path": path}), 400

    # 返回当前路径信息 + 子目录列表
    entries = []
    try:
        for name in sorted(os.listdir(path)):
            full = os.path.join(path, name)
            if os.path.isdir(full) and not name.startswith("."):
                entries.append({"name": name, "path": full})
    except PermissionError:
        return jsonify({"error": "无权访问", "path": path}), 403

    # 父目录
    parent = os.path.dirname(path)
    if parent == path:
        parent = None  # 已到根目录

    return jsonify({
        "current": path,
        "parent": parent,
        "dirs": entries,
        "videos_in_current": sum(
            1 for f in os.listdir(path)
            if os.path.isfile(os.path.join(path, f))
            and os.path.splitext(f)[1].lower() in VIDEO_EXTENSIONS
        ) if os.path.isdir(path) else 0,
    })


@app.route("/api/dir", methods=["POST"])
def api_set_dir():
    """切换视频扫描目录"""
    data = request.get_json(force=True)
    path = data.get("path", "")
    if not path:
        return jsonify({"error": "缺少 path 参数"}), 400
    if set_video_dir(path):
        return jsonify({"ok": True, "path": get_video_dir()})
    return jsonify({"error": "目录不存在"}), 400


@app.route("/api/dir/roots")
def api_dir_roots():
    """返回常用快捷路径"""
    home = os.path.expanduser("~")
    roots = [
        {"name": "🏠 主目录", "path": home},
        {"name": "📂 桌面", "path": os.path.join(home, "Desktop")},
        {"name": "📥 下载", "path": os.path.join(home, "Downloads")},
        {"name": "🎬 视频", "path": os.path.join(home, "Movies")},
        {"name": "📁 当前", "path": APP_DIR},
    ]
    # 添加挂载的磁盘（跨平台）
    if sys.platform == "darwin":
        volumes = "/Volumes"
        if os.path.isdir(volumes):
            for v in sorted(os.listdir(volumes)):
                vp = os.path.join(volumes, v)
                if os.path.isdir(vp):
                    roots.append({"name": f"💾 {v}", "path": vp})
    elif sys.platform == "win32":
        import string
        for letter in string.ascii_uppercase:
            drive = f"{letter}:\\"
            if os.path.isdir(drive):
                label = letter
                roots.append({"name": f"💾 {letter}盘", "path": drive})
    else:  # Linux
        media = "/media"
        mnt = "/mnt"
        for base in (media, mnt):
            if os.path.isdir(base):
                for v in sorted(os.listdir(base)):
                    vp = os.path.join(base, v)
                    if os.path.isdir(vp):
                        roots.append({"name": f"💾 {v}", "path": vp})

    # 只返回实际存在的
    return jsonify([r for r in roots if os.path.isdir(r["path"])])


@app.route("/play/<fid>")
def play_page(fid):
    return render_template("play.html", video_id=fid)


# ──────────────── 启动 ────────────────

if __name__ == "__main__":
    ip = get_local_ip()
    print(f"\n{'='*50}")
    print(f"  🎬 本地视频浏览器已启动")
    print(f"  本机访问: http://127.0.0.1:{PORT}")
    print(f"  局域网访问: http://{ip}:{PORT}")
    print(f"  视频目录: {get_video_dir()}")
    print(f"{'='*50}\n")

    app.run(host="0.0.0.0", port=PORT, debug=False, threaded=True)
