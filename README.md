# 🎬 Local Video Browser

本地视频浏览 & 播放工具，无需数据库，Python 一键启动，局域网任意设备访问。

![](https://img.shields.io/badge/Python-3.9%2B-blue) ![](https://img.shields.io/badge/Flask-3.x-green) ![](https://img.shields.io/badge/platform-cross--platform-lightgrey)

## ✨ 功能特性

- 📂 **自动扫描** — 扫描指定目录下 MP4 / MKV / AVI / MOV / WebM / FLV 等主流视频格式
- 🖼️ **智能封面** — FFmpeg 自动提取视频帧作为封面（无 FFmpeg 时生成彩色占位图）
- 🔍 **搜索排序** — 实时搜索过滤，支持按名称、日期、大小、时长排序
- 📂 **目录选择器** — 网页端可视化浏览目录，一键切换视频所在文件夹
- 📱 **响应式布局** — PC 端 B 站风格网格，移动端自适应
- ▶️ **全功能播放器** — 拖拽进度条、倍速播放（0.5x~3x）、全屏、画中画
- ⌨️ **键盘快捷键** — 空格暂停、方向键控制、F 全屏、M 静音
- 🌐 **局域网访问** — 同一 WiFi 下手机 / 平板 / 电视直接打开
- 🚫 **零依赖数据库** — 纯文件系统，即开即用

## 🖥️ 跨平台支持

| 平台 | 状态 | 说明 |
|------|------|------|
| macOS | ✅ | 原生支持 |
| Windows | ✅ | 需放行防火墙 |
| Linux | ✅ | 原生支持 |

## 📦 快速开始

### 1. 克隆仓库

```bash
git clone https://github.com/<your-username>/local-video-browser.git
cd local-video-browser
```

### 2. 安装依赖

```bash
pip install flask pillow
```

### 3. （可选）安装 FFmpeg

FFmpeg 用于提取视频封面，不装也能正常运行（会使用占位图）。

```bash
# macOS
brew install ffmpeg

# Ubuntu / Debian
sudo apt install ffmpeg

# Windows (scoop)
scoop install ffmpeg

# Windows (choco)
choco install ffmpeg
```

### 4. 启动

```bash
# 方式一：视频文件放在项目目录下
python app.py

# 方式二：指定视频目录
VIDEO_DIR=/path/to/videos python app.py

# 方式三：指定端口
PORT=9090 python app.py
```

启动后终端显示：

```
==================================================
  🎬 本地视频浏览器已启动
  本机访问: http://127.0.0.1:8080
  局域网访问: http://192.168.1.100:8080
  视频目录: /path/to/videos
==================================================
```

手机/平板在同一 WiFi 下，打开局域网地址即可访问。

## 📂 目录结构

```
local-video-browser/
├── app.py                  # 主程序（Flask + 视频扫描 + 封面提取 + 流式传输）
├── templates/
│   ├── index.html          # 首页：视频网格 + 搜索 + 目录选择器
│   └── play.html           # 播放页：全功能播放器
├── static/
│   └── thumbnails/         # 自动生成的封面缓存（可删除重建）
├── requirements.txt        # Python 依赖
└── README.md
```

## 🎮 播放器快捷键

| 按键 | 功能 |
|------|------|
| `空格` / `K` | 播放 / 暂停 |
| `←` | 后退 5 秒 |
| `→` | 前进 5 秒 |
| `↑` | 音量 + |
| `↓` | 音量 - |
| `F` | 全屏 |
| `M` | 静音 |

## ⚙️ 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `VIDEO_DIR` | 项目目录 | 视频文件所在目录 |
| `PORT` | `8080` | 服务端口 |

## 📋 支持的视频格式

`mp4` `mkv` `avi` `mov` `wmv` `flv` `webm` `m4v` `mpg` `mpeg` `3gp` `ts` `rmvb` `rm`

## 🛡️ 安全提示

- 本工具设计用于**本地 / 局域网**环境，**请勿直接暴露到公网**
- 如需公网访问，建议搭配 Nginx 反向代理 + 密码认证
- 目录选择器限制在用户可访问范围内，不遍历系统目录

## 📝 License

MIT
