import tkinter as tk
from PIL import Image, ImageTk, ImageDraw
import pystray
import threading
import sys
import numpy as np

from pygrabber.dshow_graph import FilterGraph

class CameraApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("摄像头工具")
        self.root.geometry("680x540")
        self.root.minsize(320, 240)
        self.root.configure(bg="black")

        # 画面
        self.video_label = tk.Label(self.root, bg="black")
        self.video_label.pack(fill=tk.BOTH, expand=True)

        # 摄像头
        self._frame = None
        self._lock = threading.Lock()
        self._running = False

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

        # 关闭窗口 = 直接退出
        self.root.protocol("WM_DELETE_WINDOW", self.quit_app)

        # 系统托盘
        self.tray = None
        self._start_tray()

        # 帧刷新
        self._photo = None
        self._update_display()

    def _on_frame(self, frame):
        with self._lock:
            self._frame = frame

    def _update_display(self):
        if self._running:
            # 触发抓一帧
            self.graph.grab_frame()
            # 下一轮取帧显示（给 DirectShow 一点时间）
            self.root.after(10, self._show_frame)
        self.root.after(33, self._update_display)

    def _show_frame(self):
        with self._lock:
            frame = self._frame
        if frame is not None:
            frame = np.fliplr(frame)          # 水平镜像
            frame = frame[..., ::-1]           # BGR → RGB
            w = self.video_label.winfo_width()
            h = self.video_label.winfo_height()
            if w > 10 and h > 10:
                img = Image.fromarray(frame).resize((w, h))
            else:
                img = Image.fromarray(frame)
            self._photo = ImageTk.PhotoImage(image=img)
            self.video_label.configure(image=self._photo)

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
