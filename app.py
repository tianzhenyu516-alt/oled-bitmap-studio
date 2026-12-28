"""OLED Bitmap Studio — modern dark UI, tkinter only.
文字/图片 → 单色点阵 → C 数组。选板子，输入，复制。"""
import json
import threading
import tkinter as tk
import urllib.request
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import core
import targets

VERSION = "v1.0.4"
REPO = "tianzhenyu516-alt/oled-bitmap-studio"
BG, CARD, CARD2 = "#111318", "#1B1E26", "#232733"
FG, MUTED, ACCENT = "#F2F4F8", "#9AA3B2", "#FFD640"
FONT = "Microsoft YaHei UI"

PRESETS = {"128x64 OLED": (128, 64), "128x32 OLED": (128, 32),
           "96x64": (96, 64), "64x48": (64, 48), "16x16 汉字": (16, 16),
           "12x12 汉字": (12, 12), "24x24 汉字": (24, 24), "32x32 图标": (32, 32)}
MODES = {"逐行 MSB（image2cpp）": "horizontal_msb",
         "逐行 LSB": "horizontal_lsb",
         "逐列 LSB（SSD1306 页模式）": "vertical_lsb",
         "逐列 MSB": "vertical_msb"}
STYLES = {"C 数组": "c", "Arduino PROGMEM": "arduino", "u8g2 / uint8_t": "u8g2"}


def label(parent, text, size=11, bold=False, color=FG, **kw):
    return tk.Label(parent, text=text, bg=kw.pop("bg", parent.cget("bg")),
                    fg=color, font=(FONT, size, "bold" if bold else "normal"), **kw)


def button(parent, text, command, primary=False, **kw):
    return tk.Button(parent, text=text, command=command, relief="flat", bd=0, highlightthickness=0,
                     cursor="hand2", padx=14, pady=7, font=(FONT, 11, "bold" if primary else "normal"),
                     bg=ACCENT if primary else CARD2, fg="#16181D" if primary else FG,
                     activebackground=ACCENT if primary else "#2C3140",
                     activeforeground="#16181D" if primary else FG, **kw)


def entry(parent, var, width=None):
    e = tk.Entry(parent, textvariable=var, relief="flat", bd=0, highlightthickness=0,
                 bg="#0D0F13", fg=FG, insertbackground=FG, font=(FONT, 11))
    if width:
        e.config(width=width)
    return e


def card(parent, title=None):
    c = tk.Frame(parent, bg=CARD, padx=16, pady=10,
                 highlightbackground="#262B38", highlightthickness=1)
    if title:
        label(c, title, 12, True).pack(anchor="w", pady=(0, 10))
    return c


def combo(parent, var, values):
    return ttk.Combobox(parent, textvariable=var, values=values, state="readonly")


def check_update(parent, status_var):
    status_var.set("正在检查更新…")

    def work():
        try:
            req = urllib.request.Request(
                f"https://api.github.com/repos/{REPO}/releases/latest",
                headers={"Accept": "application/vnd.github+json", "User-Agent": "OLEDBitmapStudio"})
            with urllib.request.urlopen(req, timeout=8) as r:
                data = json.load(r)
            tag = data.get("tag_name", "")
            url = data.get("html_url", f"https://github.com/{REPO}/releases")
            if tag and tag != VERSION:
                parent.after(0, lambda: (status_var.set(f"有新版本 {tag}（当前 {VERSION}）"),
                                         messagebox.askyesno("检查更新", f"发现新版本 {tag}，打开下载页？")
                                         and webbrowser.open(url)))
            else:
                parent.after(0, lambda: status_var.set(f"已是最新版本 {VERSION}"))
        except Exception:
            parent.after(0, lambda: status_var.set("检查失败：无网络或 GitHub 暂时不可达，不影响使用"))

    threading.Thread(target=work, daemon=True).start()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"OLED Bitmap Studio {VERSION} — 取模器")
        self.geometry("1180x840")
        self.minsize(980, 640)
        self.configure(bg=BG)
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TCombobox", fieldbackground="#0D0F13", background=CARD2,
                        foreground=FG, arrowcolor=FG, borderwidth=0, font=(FONT, 11))
        style.configure("TSpinbox", fieldbackground="#0D0F13", background=CARD2,
                        foreground=FG, arrowcolor=FG, borderwidth=0, font=(FONT, 11))
        style.configure("Horizontal.TScale", background=CARD, troughcolor="#0D0F13")
        style.configure("TCheckbutton", background=CARD, foreground=FG, font=(FONT, 11))
        style.map("TCheckbutton", background=[("active", CARD)])
        self.font_path = None
        self.pixels = [[0] * 128 for _ in range(64)]
        self.layout_items = []
        self.frames = []
        self._cell, self._ox, self._oy = 1, 0, 0
        self.update_status = tk.StringVar(value=f"当前版本 {VERSION}")
        self.pages, self.nav_btns = {}, {}
        self._build()
        self.after(50, self.from_text)

    # ---------- layout ----------
    def _build(self):
        nav = tk.Frame(self, bg="#0D0F13", width=180)
        nav.pack(side="left", fill="y")
        nav.pack_propagate(False)
        label(nav, "取", 26, True, ACCENT, bg="#0D0F13").pack(pady=(26, 2))
        label(nav, "OLED Bitmap", 13, True, bg="#0D0F13").pack()
        label(nav, "Studio 取模器", 10, color=MUTED, bg="#0D0F13").pack(pady=(2, 24))
        for key, text in [("home", "主页"), ("convert", "取模"),
                          ("layout", "布局 / 动画"), ("about", "关于")]:
            b = tk.Button(nav, text=text, command=lambda k=key: self.show_page(k),
                          relief="flat", bd=0, highlightthickness=0, cursor="hand2", anchor="w",
                          padx=22, pady=11, font=(FONT, 12), bg="#0D0F13", fg=MUTED,
                          activebackground=CARD, activeforeground=FG)
            b.pack(fill="x", padx=12, pady=2)
            self.nav_btns[key] = b
        label(nav, VERSION, 10, color=MUTED, bg="#0D0F13").pack(side="bottom", pady=16)

        # control pages (left column)
        self.content = tk.Frame(self, bg=BG, width=380)
        self.content.pack(side="left", fill="y")
        self.content.pack_propagate(False)
        for key in ("home", "convert", "layout", "about"):
            page = tk.Frame(self.content, bg=BG, padx=20, pady=14)
            page.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.pages[key] = page

        # preview + output (always visible, right)
        right = tk.Frame(self, bg=BG, padx=20, pady=20)
        right.pack(side="left", fill="both", expand=True)
        label(right, "预览（点击像素可修改）", 12, True).pack(anchor="w", pady=(0, 8))
        self.canvas = tk.Canvas(right, bg="#0A0C10", highlightbackground="#262B38",
                                highlightthickness=1)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.click)
        self.canvas.bind("<Configure>", lambda _: self.refresh())
        label(right, "导出的 C 数组", 12, True).pack(anchor="w", pady=(14, 8))
        self.output = tk.Text(right, height=10, relief="flat", bd=0, highlightthickness=0, bg="#0D0F13",
                              fg="#B7F0C0", insertbackground=FG, font=("Consolas", 10))
        self.output.pack(fill="x")
        row = tk.Frame(right, bg=BG); row.pack(fill="x", pady=(12, 0))
        button(row, "复制 C 数组", self.copy, primary=True).pack(side="left")
        button(row, "保存 .h 文件…", self.save).pack(side="left", padx=10)

        self._page_home(self.pages["home"])
        self._page_convert(self.pages["convert"])
        self._page_layout(self.pages["layout"])
        self._page_about(self.pages["about"])
        self.show_page("convert")

    def show_page(self, key):
        self.pages[key].tkraise()
        for k, b in self.nav_btns.items():
            b.config(bg=CARD if k == key else "#0D0F13",
                     fg=ACCENT if k == key else MUTED)

    def _header(self, page, title, sub):
        label(page, title, 18, True).pack(anchor="w")
        label(page, sub, 10, color=MUTED, wraplength=330, justify="left").pack(anchor="w", pady=(4, 14))

    # ---------- pages ----------
    def _page_home(self, page):
        self._header(page, "取模，不用先建工程",
                     "选板子 → 输入文字或图片 → 复制 C 数组粘进工程。")
        c = card(page, "适配")
        c.pack(fill="x", pady=6)
        for t in ("STM32 / GD32 / CH32 等国产兼容",
                  "ESP32（Adafruit GFX / u8g2）",
                  "Arduino、树莓派 / RK Linux、LVGL"):
            label(c, "·  " + t, 11, color=MUTED, bg=CARD).pack(anchor="w", pady=3)
        button(page, "去取模 →", lambda: self.show_page("convert"), primary=True).pack(anchor="w", pady=14)

    def _page_convert(self, page):
        self._header(page, "取模", "先选板子，扫描和格式自动对好；也能手动改。")
        c = card(page, "① 板子 / 环境")
        c.pack(fill="x", pady=5)
        self.target = tk.StringVar(value=list(targets.TARGETS)[0])
        combo(c, self.target, list(targets.TARGETS)).pack(fill="x", ipady=3)

        c2 = card(page, "② 文字 / 图片")
        c2.pack(fill="x", pady=5)
        self.text = tk.StringVar(value="你好 OLED")
        entry(c2, self.text).pack(fill="x", ipady=7)
        row = tk.Frame(c2, bg=CARD); row.pack(fill="x", pady=(8, 0))
        button(row, "选择字体…", self.pick_font).pack(side="left")
        self.font_label = label(row, "字体：系统中文", 10, color=MUTED, bg=CARD)
        self.font_label.pack(side="left", padx=10)
        row2 = tk.Frame(c2, bg=CARD); row2.pack(fill="x", pady=(10, 0))
        label(row2, "字号", 11, bg=CARD).pack(side="left")
        self.size = tk.IntVar(value=16)
        ttk.Spinbox(row2, from_=6, to=128, textvariable=self.size, width=7).pack(side="left", padx=8)
        label(row2, "尺寸", 11, bg=CARD).pack(side="left", padx=(8, 0))
        self.preset = tk.StringVar(value="128x64 OLED")
        combo(row2, self.preset, list(PRESETS)).pack(side="left", fill="x", expand=True, padx=8)
        row3 = tk.Frame(c2, bg=CARD); row3.pack(fill="x", pady=(8, 0))
        label(row3, "宽", 11, bg=CARD).pack(side="left")
        self.w = tk.IntVar(value=128); self.h = tk.IntVar(value=64)
        ttk.Spinbox(row3, from_=1, to=512, textvariable=self.w, width=7).pack(side="left", padx=6)
        label(row3, "高", 11, bg=CARD).pack(side="left")
        ttk.Spinbox(row3, from_=1, to=512, textvariable=self.h, width=7).pack(side="left", padx=6)
        label(c2, "阈值", 11, bg=CARD).pack(anchor="w", pady=(10, 0))
        self.threshold = tk.IntVar(value=128)
        ttk.Scale(c2, from_=1, to=254, variable=self.threshold,
                  command=lambda _: self.refresh()).pack(fill="x")
        row4 = tk.Frame(c2, bg=CARD); row4.pack(fill="x", pady=(6, 0))
        self.dither = tk.BooleanVar()
        ttk.Checkbutton(row4, text="图片抖动", variable=self.dither).pack(side="left")
        self.invert = tk.BooleanVar()
        ttk.Checkbutton(row4, text="反色", variable=self.invert,
                        command=self.refresh).pack(side="left", padx=14)
        row5 = tk.Frame(c2, bg=CARD); row5.pack(fill="x", pady=(12, 0))
        button(row5, "文字取模", self.from_text, primary=True).pack(side="left", expand=True, fill="x")
        button(row5, "图片取模…", self.from_image).pack(side="left", expand=True, fill="x", padx=8)
        button(row5, "逐字批量", self.batch).pack(side="left", expand=True, fill="x")
        row6 = tk.Frame(c2, bg=CARD); row6.pack(fill="x", pady=(8, 0))
        button(row6, "左右翻转", lambda: self.transform(core.flip_h)).pack(side="left", expand=True, fill="x")
        button(row6, "上下翻转", lambda: self.transform(core.flip_v)).pack(side="left", expand=True, fill="x", padx=8)
        button(row6, "旋转90°", lambda: self.transform(core.rotate90)).pack(side="left", expand=True, fill="x")

        c3 = card(page, "③ 导出")
        c3.pack(fill="x", pady=5)
        label(c3, "扫描方式", 11, bg=CARD).pack(anchor="w")
        self.mode = tk.StringVar(value=list(MODES)[2])
        combo(c3, self.mode, list(MODES)).pack(fill="x", pady=(4, 8), ipady=3)
        label(c3, "导出格式", 11, bg=CARD).pack(anchor="w")
        self.style = tk.StringVar(value=list(STYLES)[0])
        combo(c3, self.style, list(STYLES)).pack(fill="x", pady=(4, 8), ipady=3)
        row7 = tk.Frame(c3, bg=CARD); row7.pack(fill="x")
        label(row7, "数组名", 11, bg=CARD).pack(side="left")
        self.name = tk.StringVar(value="bitmap_data")
        entry(row7, self.name).pack(side="left", fill="x", expand=True, padx=(10, 0), ipady=6)

        for var in (self.preset, self.mode, self.style, self.name, self.target):
            var.trace_add("write", lambda *_: self.on_option())
        self.text.trace_add("write", lambda *_: self.from_text())
        self.size.trace_add("write", lambda *_: self.from_text())

    def _page_layout(self, page):
        self._header(page, "布局 / 动画", "把文字摆到整屏任意位置，或攒多帧动画一起导出。")
        c = card(page, "布局")
        c.pack(fill="x", pady=5)
        row = tk.Frame(c, bg=CARD); row.pack(fill="x")
        self.pos_x = tk.IntVar(value=0); self.pos_y = tk.IntVar(value=0)
        label(row, "x", 11, bg=CARD).pack(side="left")
        ttk.Spinbox(row, from_=0, to=512, textvariable=self.pos_x, width=7).pack(side="left", padx=6)
        label(row, "y", 11, bg=CARD).pack(side="left")
        ttk.Spinbox(row, from_=0, to=512, textvariable=self.pos_y, width=7).pack(side="left", padx=6)
        button(c, "把当前文字放进布局", self.add_layout, primary=True).pack(fill="x", pady=(12, 6))
        button(c, "清空布局", self.clear_layout).pack(fill="x")
        label(c, "先在「取模」页设好整屏尺寸（如 128x64）和文字，再回来摆位置。",
              10, color=MUTED, bg=CARD, wraplength=300, justify="left").pack(anchor="w", pady=(10, 0))
        c2 = card(page, "动画帧")
        c2.pack(fill="x", pady=5)
        self.frame_label = label(c2, "已添加 0 帧", 11, color=MUTED, bg=CARD)
        self.frame_label.pack(anchor="w", pady=(0, 10))
        button(c2, "把当前画面加为动画帧", self.add_frame, primary=True).pack(fill="x", pady=(0, 6))
        button(c2, "导出全部动画帧", self.export_frames).pack(fill="x")

    def _page_about(self, page):
        self._header(page, "关于", "OLED Bitmap Studio — 轻量取模，打开就能用。")
        c = card(page, "版本")
        c.pack(fill="x", pady=5)
        label(c, f"当前版本：{VERSION}", 12, bg=CARD).pack(anchor="w")
        label(c, f"开源仓库：github.com/{REPO}", 10, color=MUTED, bg=CARD,
              wraplength=300, justify="left").pack(anchor="w", pady=(6, 12))
        button(c, "检查更新", lambda: check_update(self, self.update_status), primary=True).pack(anchor="w")
        tk.Label(c, textvariable=self.update_status, bg=CARD, fg=MUTED,
                 font=(FONT, 11), wraplength=300, justify="left").pack(anchor="w", pady=(10, 0))

    # ---------- actions ----------
    def on_option(self):
        if self.preset.get() in PRESETS:
            w, h = PRESETS[self.preset.get()]
            if (self.w.get(), self.h.get()) != (w, h):
                self.w.set(w); self.h.set(h)
        self.refresh()

    def pick_font(self):
        path = filedialog.askopenfilename(
            parent=self, title="选择字体文件",
            filetypes=[("字体", "*.ttf *.otf *.ttc"), ("全部文件", "*.*")])
        if path:
            self.font_path = path
            self.font_label.config(text=Path(path).name)
            self.from_text()

    def from_text(self):
        try:
            self.pixels = core.render_text(self.text.get() or " ", self.font_path,
                                           self.size.get(), self.w.get(),
                                           self.h.get(), self.threshold.get())
        except Exception as e:
            messagebox.showwarning("取模失败", str(e), parent=self)
            return
        self.h.set(len(self.pixels)); self.w.set(len(self.pixels[0]))
        self.refresh()

    def from_image(self):
        path = filedialog.askopenfilename(
            parent=self, title="选择图片",
            initialdir=str(Path.home() / "Desktop") if (Path.home() / "Desktop").exists() else str(Path.home()),
            filetypes=[("图片", "*.png *.jpg *.jpeg *.bmp *.gif"), ("全部文件", "*.*")])
        if not path:
            return
        try:
            self.pixels = core.image_to_pixels(path, self.w.get(), self.h.get(),
                                               self.threshold.get(), self.dither.get())
        except Exception as e:
            messagebox.showwarning("取模失败", str(e), parent=self)
            return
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
        x = (event.x - self._ox) // self._cell
        y = (event.y - self._oy) // self._cell
        if 0 <= x < len(self.pixels[0]) and 0 <= y < len(self.pixels):
            self.pixels[y][x] ^= 1
            self.refresh()

    def current_code(self):
        px = core.invert(self.pixels) if self.invert.get() else self.pixels
        return targets.export(self.target.get(), self.name.get() or "bitmap_data",
                              px, MODES[self.mode.get()])

    def refresh(self):
        if not hasattr(self, "canvas"):
            return
        px = core.invert(self.pixels) if self.invert.get() else self.pixels
        w, h = len(px[0]), len(px)
        cw = max(self.canvas.winfo_width(), 400)
        ch = max(self.canvas.winfo_height(), 300)
        cell = max(1, min(cw // w, ch // h))
        self._cell = cell
        self._ox = (cw - cell * w) // 2
        self._oy = (ch - cell * h) // 2
        self.canvas.delete("all")
        self.canvas.create_rectangle(self._ox, self._oy, self._ox + cell * w,
                                     self._oy + cell * h, outline="#262B38")
        for y in range(h):
            for x in range(w):
                if px[y][x]:
                    self.canvas.create_rectangle(
                        self._ox + x * cell, self._oy + y * cell,
                        self._ox + (x + 1) * cell, self._oy + (y + 1) * cell,
                        fill=ACCENT, outline="")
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
        self.frame_label.config(text=f"已添加 {len(self.frames)} 帧", fg=ACCENT)

    def export_frames(self):
        if not self.frames:
            messagebox.showwarning("动画帧", "先添加至少一帧", parent=self)
            return
        blocks = [targets.export(self.target.get(), f"{self.name.get()}_frame{i}",
                                 fr, MODES[self.mode.get()])
                  for i, fr in enumerate(self.frames)]
        self.output.delete("1.0", "end")
        self.output.insert("1.0", "\n\n".join(blocks))

    def copy(self):
        self.clipboard_clear()
        self.clipboard_append(self.output.get("1.0", "end").strip())
        messagebox.showinfo("已复制", "C 数组已复制到剪贴板", parent=self)

    def save(self):
        path = filedialog.asksaveasfilename(
            parent=self, defaultextension=".h",
            filetypes=[("头文件", "*.h"), ("全部文件", "*.*")])
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.output.get("1.0", "end"))


if __name__ == "__main__":
    App().mainloop()
