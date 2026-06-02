# Camera Tool — 摄像头桌面工具

Windows 桌面摄像头工具，支持画面镜像、系统托盘、打包为独立 EXE。

## 技术栈

- Python 3.14 + tkinter（GUI）
- pygrabber + DirectShow（摄像头采集）
- MediaPipe（手部骨骼追踪，21 个关键点）
- OpenCV（骨骼绘制）
- pystray（系统托盘）
- Pillow（图像处理）
- PyInstaller（打包 EXE）

## 项目结构

```
She_xiang_tou/           # 项目根目录
├── camera_app.py            # 主程序 — 桌面版（骨骼追踪 + 系统托盘）
├── camera.py                # 简易版 — 纯 OpenCV 窗口（调试/备用）
├── hand_landmarker.task     # MediaPipe 手部模型（7.8MB）
├── .gitignore
└── CLAUDE.md
```

## 常用命令

```bash
# 运行
python camera_app.py

# 打包为 EXE
pyinstaller --onefile --windowed --name "摄像头工具" camera_app.py

# 安装依赖
pip install pillow pystray pygrabber pyinstaller mediapipe opencv-python
```

## 约定

- 新增依赖必须同步更新本文档的安装命令
- 主程序入口是 `camera_app.py`，不要新开入口文件
- 打包前先跑一遍确认能正常运行
- 不提交 `build/` `dist/` `*.spec` 到 git
