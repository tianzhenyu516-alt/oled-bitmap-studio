"""OLED Bitmap Studio — text/image -> monochrome bitmap -> C array.
One window, live preview, click pixels to edit, copy-ready export."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import core
import targets

PRESETS = {"128x64 OLED": (128, 64), "128x32 OLED": (128, 32),
           "96x64": (96, 64), "64x48": (64, 48), "16x16 汉字": (16, 16),
           "12x12 汉字": (12, 12), "24x24 汉字": (24, 24), "32x32 图标": (32, 32)}
MODES = {"逐行 MSB（image2cpp）": "horizontal_msb",
         "逐行 LSB": "horizontal_lsb",
         "逐列 LSB（SSD1306 页模式）": "vertical_lsb",
         "逐列 MSB": "vertical_msb"}
STYLES = {"C 数组": "c", "Arduino PROGMEM": "arduino", "u8g2 / uint8_t": "u8g2"}


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("OLED Bitmap Studio — 取模器")
        self.geometry("980x640")
        self.font_path = None
        self.pixels = [[0] * 128 for _ in range(64)]
        self.layout_items = []
        self.frames = []
        self._build()
        self.refresh()

    def _build(self):
        left = ttk.Frame(self, padding=8)
        left.pack(side="left", fill="y")
        ttk.Label(left, text="① 选你的板子/环境").pack(anchor="w")
        self.target = tk.StringVar(value=list(targets.TARGETS)[0])
        ttk.Combobox(left, textvariable=self.target, values=list(targets.TARGETS),
                     state="readonly", width=26).pack(fill="x", pady=(0, 8))
        ttk.Label(left, text="② 输入文字或图片").pack(anchor="w")
        ttk.Label(left, text="文字").pack(anchor="w")
        self.text = tk.StringVar(value="你好 OLED")
        ttk.Entry(left, textvariable=self.text, width=24).pack(fill="x")
        ttk.Button(left, text="选择字体文件…", command=self.pick_font).pack(fill="x", pady=2)
        self.font_label = ttk.Label(left, text="字体：系统默认", wraplength=180)
        self.font_label.pack(anchor="w")
        self.size = tk.IntVar(value=16)
        ttk.Label(left, text="字号").pack(anchor="w")
        ttk.Spinbox(left, from_=6, to=128, textvariable=self.size).pack(fill="x")
        ttk.Label(left, text="尺寸预设").pack(anchor="w", pady=(8, 0))
        self.preset = tk.StringVar(value="128x64 OLED")
        ttk.Combobox(left, textvariable=self.preset, values=list(PRESETS),
                     state="readonly").pack(fill="x")
        row = ttk.Frame(left); row.pack(fill="x", pady=2)
        self.w = tk.IntVar(value=128); self.h = tk.IntVar(value=64)
        ttk.Spinbox(row, from_=1, to=512, textvariable=self.w, width=6).pack(side="left")
        ttk.Label(row, text="x").pack(side="left")
        ttk.Spinbox(row, from_=1, to=512, textvariable=self.h, width=6).pack(side="left")
        ttk.Label(left, text="阈值").pack(anchor="w", pady=(8, 0))
        self.threshold = tk.IntVar(value=128)
        ttk.Scale(left, from_=1, to=254, variable=self.threshold,
                  command=lambda _: self.refresh()).pack(fill="x")
        self.dither = tk.BooleanVar()
        ttk.Checkbutton(left, text="图片抖动（Floyd）", variable=self.dither).pack(anchor="w")
        self.invert = tk.BooleanVar()
        ttk.Checkbutton(left, text="反色", variable=self.invert,
                        command=self.refresh).pack(anchor="w")
        ttk.Button(left, text="文字取模", command=self.from_text).pack(fill="x", pady=(8, 2))
        ttk.Button(left, text="图片取模…", command=self.from_image).pack(fill="x", pady=2)
        ttk.Button(left, text="逐字批量取模", command=self.batch).pack(fill="x", pady=2)
        row = ttk.Frame(left); row.pack(fill="x", pady=2)
        ttk.Button(row, text="左右翻转", command=lambda: self.transform(core.flip_h)).pack(side="left", expand=True, fill="x")
        ttk.Button(row, text="上下翻转", command=lambda: self.transform(core.flip_v)).pack(side="left", expand=True, fill="x")
        ttk.Button(row, text="旋转90°", command=lambda: self.transform(core.rotate90)).pack(side="left", expand=True, fill="x")
        ttk.Label(left, text="扫描方式").pack(anchor="w", pady=(8, 0))
        self.mode = tk.StringVar(value=list(MODES)[2])
        ttk.Combobox(left, textvariable=self.mode, values=list(MODES),
                     state="readonly").pack(fill="x")
        ttk.Label(left, text="导出格式").pack(anchor="w")
        self.style = tk.StringVar(value=list(STYLES)[0])
        ttk.Combobox(left, textvariable=self.style, values=list(STYLES),
                     state="readonly").pack(fill="x")
        self.name = tk.StringVar(value="bitmap_data")
        ttk.Entry(left, textvariable=self.name).pack(fill="x", pady=2)
        ttk.Label(left, text="③ 布局 / 动画（可选）").pack(anchor="w", pady=(8, 0))
        row = ttk.Frame(left); row.pack(fill="x")
        self.pos_x = tk.IntVar(value=0); self.pos_y = tk.IntVar(value=0)
        ttk.Label(row, text="x").pack(side="left")
        ttk.Spinbox(row, from_=0, to=512, textvariable=self.pos_x, width=5).pack(side="left")
        ttk.Label(row, text="y").pack(side="left")
        ttk.Spinbox(row, from_=0, to=512, textvariable=self.pos_y, width=5).pack(side="left")
        ttk.Button(left, text="把当前文字放进布局", command=self.add_layout).pack(fill="x", pady=2)
        ttk.Button(left, text="清空布局", command=self.clear_layout).pack(fill="x", pady=2)
        ttk.Button(left, text="把当前画面加为动画帧", command=self.add_frame).pack(fill="x", pady=2)
        ttk.Button(left, text="导出全部动画帧", command=self.export_frames).pack(fill="x", pady=2)
        ttk.Label(left, text="④ 复制 / 保存").pack(anchor="w", pady=(8, 0))
        ttk.Button(left, text="复制 C 数组", command=self.copy).pack(fill="x", pady=2)
        ttk.Button(left, text="保存 .h 文件…", command=self.save).pack(fill="x", pady=2)
        for var in (self.preset, self.mode, self.style, self.name, self.target):
            var.trace_add("write", lambda *_: self.on_option())
        self.text.trace_add("write", lambda *_: self.from_text())
        self.size.trace_add("write", lambda *_: self.from_text())

        right = ttk.Frame(self, padding=8)
        right.pack(side="left", fill="both", expand=True)
        ttk.Label(right, text="预览（点击像素可修改）").pack(anchor="w")
        self.canvas = tk.Canvas(right, bg="#0a0a12", height=300)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.click)
        self.output = tk.Text(right, height=12, font=("Consolas", 9))
        self.output.pack(fill="both", expand=True, pady=(6, 0))

    def on_option(self):
        if self.preset.get() in PRESETS:
            w, h = PRESETS[self.preset.get()]
            if (self.w.get(), self.h.get()) != (w, h):
                self.w.set(w); self.h.set(h)
        self.refresh()

    def pick_font(self):
        path = filedialog.askopenfilename(
            filetypes=[("字体", "*.ttf *.otf *.ttc"), ("全部", "*.*")])
        if path:
            self.font_path = path
            self.font_label.config(text="字体：" + path.split("/")[-1].split("\\")[-1])
            self.from_text()

    def from_text(self):
        try:
            self.pixels = core.render_text(self.text.get() or " ", self.font_path,
                                           self.size.get(), self.w.get(),
                                           self.h.get(), self.threshold.get())
        except Exception as e:
            messagebox.showwarning("取模失败", str(e)); return
        self.h.set(len(self.pixels)); self.w.set(len(self.pixels[0]))
        self.refresh()

    def from_image(self):
        path = filedialog.askopenfilename(
            filetypes=[("图片", "*.png *.jpg *.jpeg *.bmp *.gif"), ("全部", "*.*")])
        if not path:
            return
        self.pixels = core.image_to_pixels(path, self.w.get(), self.h.get(),
                                           self.threshold.get(), self.dither.get())
        self.refresh()

    def batch(self):
        chars = [c for c in self.text.get() if not c.isspace()]
        if not chars:
            return
        blocks = []
        for i, ch in enumerate(chars):
            px = core.render_text(ch, self.font_path, self.size.get(),
                                  self.w.get(), self.h.get(), self.threshold.get())
            if self.invert.get():
                px = core.invert(px)
            data = core.pack(px, MODES[self.mode.get()])
            blocks.append(core.to_c_array(f"{self.name.get()}_{i}", data,
                                          self.w.get(), self.h.get(),
                                          STYLES[self.style.get()], comment=repr(ch)))
        self.output.delete("1.0", "end")
        self.output.insert("1.0", "\n\n".join(blocks))

    def transform(self, fn):
        self.pixels = fn(self.pixels)
        self.h.set(len(self.pixels)); self.w.set(len(self.pixels[0]))
        self.refresh()

    def click(self, event):
        cw = self.canvas.winfo_width(); ch = self.canvas.winfo_height()
        w, h = len(self.pixels[0]), len(self.pixels)
        cell = max(1, min(cw // w, ch // h))
        x, y = event.x // cell, event.y // cell
        if 0 <= x < w and 0 <= y < h:
            self.pixels[y][x] ^= 1
            self.refresh()

    def current_code(self):
        px = core.invert(self.pixels) if self.invert.get() else self.pixels
        return targets.export(self.target.get(), self.name.get() or "bitmap_data",
                              px, MODES[self.mode.get()])

    def refresh(self):
        px = core.invert(self.pixels) if self.invert.get() else self.pixels
        w, h = len(px[0]), len(px)
        self.canvas.delete("all")
        cw = max(self.canvas.winfo_width(), 400)
        ch = max(self.canvas.winfo_height(), 300)
        cell = max(1, min(cw // w, ch // h))
        for y in range(h):
            for x in range(w):
                if px[y][x]:
                    self.canvas.create_rectangle(
                        x * cell, y * cell, (x + 1) * cell, (y + 1) * cell,
                        fill="#7df9ff", outline="")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", self.current_code())

    def add_layout(self):
        glyph = core.render_text(self.text.get() or " ", self.font_path,
                                 self.size.get(), self.w.get(), self.h.get(),
                                 self.threshold.get())
        self.layout_items.append((glyph, self.pos_x.get(), self.pos_y.get()))
        self.pixels = core.compose(self.w.get(), self.h.get(), self.layout_items)
        self.refresh()

    def clear_layout(self):
        self.layout_items = []
        self.from_text()

    def add_frame(self):
        self.frames.append([list(r) for r in self.pixels])
        messagebox.showinfo("动画帧", f"已添加第 {len(self.frames)} 帧")

    def export_frames(self):
        if not self.frames:
            messagebox.showwarning("动画帧", "先添加至少一帧"); return
        blocks = [targets.export(self.target.get(), f"{self.name.get()}_frame{i}",
                                 fr, MODES[self.mode.get()])
                  for i, fr in enumerate(self.frames)]
        self.output.delete("1.0", "end")
        self.output.insert("1.0", "\n\n".join(blocks))

    def copy(self):
        self.clipboard_clear()
        self.clipboard_append(self.output.get("1.0", "end").strip())
        messagebox.showinfo("已复制", "C 数组已复制到剪贴板")

    def save(self):
        path = filedialog.asksaveasfilename(defaultextension=".h",
                                            filetypes=[("头文件", "*.h")])
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.output.get("1.0", "end"))


if __name__ == "__main__":
    App().mainloop()
