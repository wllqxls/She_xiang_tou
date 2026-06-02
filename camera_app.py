import tkinter as tk
from PIL import Image, ImageTk, ImageDraw
import pystray
import threading
import sys
import numpy as np
import cv2
import mediapipe as mp
from mediapipe.tasks.python import vision
from mediapipe.tasks.python.core.base_options import BaseOptions

from pygrabber.dshow_graph import FilterGraph

# ── 手部骨骼连接 ────────────────────────────────────
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17),
]

# ── MediaPipe ─────────────────────────────────────────
# VIDEO 模式：利用帧间追踪，比 IMAGE 模式快且平滑
detector = vision.HandLandmarker.create_from_options(
    vision.HandLandmarkerOptions(
        base_options=BaseOptions(
            model_asset_path="She_xiang_tou/hand_landmarker.task"
        ),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=2,
        min_hand_detection_confidence=0.5,
        min_tracking_confidence=0.5,
    )
)


def draw_skeleton(rgb, hand_landmarks):
    """直接在 RGB 图像上画骨骼"""
    h, w = rgb.shape[:2]
    for a, b in HAND_CONNECTIONS:
        ax, ay = int(hand_landmarks[a].x * w), int(hand_landmarks[a].y * h)
        bx, by = int(hand_landmarks[b].x * w), int(hand_landmarks[b].y * h)
        cv2.line(rgb, (ax, ay), (bx, by), (255, 255, 255), 2)
    for lm in hand_landmarks:
        x, y = int(lm.x * w), int(lm.y * h)
        cv2.circle(rgb, (x, y), 5, (66, 133, 244), -1)  # 蓝色 RGB
    return rgb


class CameraApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("摄像头工具")
        self.root.geometry("680x540")
        self.root.minsize(320, 240)
        self.root.configure(bg="black")

        self.video_label = tk.Label(self.root, bg="black")
        self.video_label.pack(fill=tk.BOTH, expand=True)

        self._show_skeleton = tk.BooleanVar(value=True)
        self._frame = None
        self._lock = threading.Lock()
        self._running = False
        self._frame_count = 0

        self.graph = FilterGraph()
        devices = self.graph.get_input_devices()
        if not devices:
            tk.Label(self.root, text="未检测到摄像头", fg="white", bg="black",
                     font=("Microsoft YaHei", 16)).pack(expand=True)
        else:
            print(f"摄像头: {devices[0]}")
            self.graph.add_video_input_device(0)
            self.graph.add_sample_grabber(self._on_frame)
            self.graph.add_null_render()
            self.graph.prepare_preview_graph()
            self.graph.run()
            self._running = True

        self.root.protocol("WM_DELETE_WINDOW", self.quit_app)

        self.tray = None
        self._start_tray()

        self._photo = None
        self._update_display()

    def _on_frame(self, frame):
        with self._lock:
            self._frame = frame

    def _update_display(self):
        if self._running:
            self.graph.grab_frame()
            self.root.after(5, self._show_frame)
        self.root.after(100, self._update_display)

    def _show_frame(self):
        with self._lock:
            bgr = self._frame
        if bgr is None:
            return

        self._frame_count += 1

        # 一次转换：BGR → RGB，镜像，连续内存
        rgb = cv2.cvtColor(np.copy(bgr), cv2.COLOR_BGR2RGB)
        rgb = np.ascontiguousarray(np.fliplr(rgb))

        # AI 每帧跑（摄像头 3fps，实际每 3 次才有一帧新的）
        if self._show_skeleton.get():
            small = cv2.resize(rgb, (224, 168), interpolation=cv2.INTER_NEAREST)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=small)
            ts = self._frame_count * 100
            result = detector.detect_for_video(mp_image, ts)
            if result.hand_landmarks:
                for hand_lms in result.hand_landmarks:
                    rgb = draw_skeleton(rgb, hand_lms)

        # 用 OpenCV 缩放（比 PIL 快），RGB 直接给 PIL
        w = self.video_label.winfo_width()
        h = self.video_label.winfo_height()
        if w > 10 and h > 10:
            rgb = cv2.resize(rgb, (w, h), interpolation=cv2.INTER_NEAREST)
        self._photo = ImageTk.PhotoImage(image=Image.fromarray(rgb))
        self.video_label.configure(image=self._photo)

    def toggle_skeleton(self):
        self._show_skeleton.set(not self._show_skeleton.get())

    def _make_icon(self):
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([8, 16, 56, 52], radius=6, fill="#4285f4")
        d.rectangle([20, 20, 44, 44], fill="white")
        d.ellipse([26, 26, 38, 38], fill="#4285f4")
        d.rectangle([22, 12, 30, 16], fill="#4285f4")
        return img

    def _start_tray(self):
        menu = pystray.Menu(
            pystray.MenuItem("显示窗口", self.show_window, default=True),
            pystray.MenuItem("切换骨骼追踪", self.toggle_skeleton),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("退出", self.quit_app),
        )
        self.tray = pystray.Icon("camera_tool", self._make_icon(), "摄像头工具", menu)
        t = threading.Thread(target=self.tray.run, daemon=True)
        t.start()

    def hide_window(self):
        self.root.withdraw()

    def show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def quit_app(self):
        self._running = False
        if self.graph:
            self.graph.stop()
        if self.tray:
            self.tray.stop()
        self.root.destroy()
        sys.exit(0)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = CameraApp()
    app.run()
