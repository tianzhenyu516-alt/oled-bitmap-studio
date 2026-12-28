"""OLED bitmap conversion core: pixels -> C arrays in every common scan mode."""
from __future__ import annotations

# pixels: list[list[int]] rows of 0/1
Pixels = list[list[int]]


def pack(pixels: Pixels, mode: str = "horizontal_msb") -> list[int]:
    """Pack 0/1 pixels into bytes.
    horizontal_msb/lsb: row-major, 8 horizontal pixels per byte (image2cpp style)
    vertical_msb/lsb: column-major in 8-row pages (SSD1306 style); lsb = top pixel is bit0
    """
    h = len(pixels)
    w = len(pixels[0]) if h else 0
    out: list[int] = []
    if mode.startswith("horizontal"):
        lsb = mode.endswith("lsb")
        for y in range(h):
            for x0 in range(0, w, 8):
                byte = 0
                for i in range(8):
                    x = x0 + i
                    if x < w and pixels[y][x]:
                        byte |= (1 << i) if lsb else (1 << (7 - i))
                out.append(byte)
    elif mode.startswith("vertical"):
        lsb = mode.endswith("lsb")
        for page in range(0, h, 8):
            for x in range(w):
                byte = 0
                for i in range(8):
                    y = page + i
                    if y < h and pixels[y][x]:
                        byte |= (1 << i) if lsb else (1 << (7 - i))
                out.append(byte)
    else:
        raise ValueError(f"unknown mode {mode}")
    return out


def invert(pixels: Pixels) -> Pixels:
    return [[1 - p for p in row] for row in pixels]


def flip_h(pixels: Pixels) -> Pixels:
    return [list(reversed(row)) for row in pixels]


def flip_v(pixels: Pixels) -> Pixels:
    return [list(row) for row in reversed(pixels)]


def rotate90(pixels: Pixels) -> Pixels:
    return [list(col) for col in zip(*pixels[::-1])] if pixels else []


def to_c_array(name: str, data: list[int], width: int, height: int,
               style: str = "c", per_line: int = 16, comment: str = "") -> str:
    body = []
    for i in range(0, len(data), per_line):
        body.append("    " + ",".join(f"0x{b:02X}" for b in data[i:i + per_line]) + ",")
    decl = {
        "c": f"const unsigned char {name}[{len(data)}] = {{",
        "arduino": f"const unsigned char {name}[] PROGMEM = {{",
        "u8g2": f"static const uint8_t {name}[{len(data)}] = {{",
    }[style]
    head = f"// {width}x{height}, {len(data)} bytes" + (f", {comment}" if comment else "")
    return "\n".join([head, decl, *body, "};"])


def render_text(text: str, font_path: str | None, size: int,
                width: int, height: int, threshold: int = 128) -> Pixels:
    """Render text centered on width x height canvas -> 0/1 pixels."""
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("L", (max(width, size * len(text)), height), 0)
    draw = ImageDraw.Draw(img)
    if not font_path:
        import os
        for cand in [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf",
                     r"C:\Windows\Fonts\simsun.ttc",
                     "/System/Library/Fonts/PingFang.ttc",
                     "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
                     "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"]:
            if os.path.exists(cand):
                font_path = cand; break
    font = (ImageFont.truetype(font_path, size) if font_path
            else ImageFont.load_default(size=size))
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    width = img.width
    draw.text(((width - tw) // 2 - bbox[0], (height - th) // 2 - bbox[1]),
              text, fill=255, font=font)
    px = img.load()
    return [[1 if px[x, y] >= threshold else 0 for x in range(width)]
            for y in range(height)]


def image_to_pixels(path: str, width: int, height: int,
                    threshold: int = 128, dither: bool = False) -> Pixels:
    from PIL import Image
    img = Image.open(path).convert("L")
    img.thumbnail((width, height), Image.LANCZOS)
    canvas = Image.new("L", (width, height), 0)
    canvas.paste(img, ((width - img.width) // 2, (height - img.height) // 2))
    if dither:
        canvas = canvas.convert("1")  # Floyd-Steinberg
        px = canvas.load()
        return [[1 if px[x, y] else 0 for x in range(width)] for y in range(height)]
    px = canvas.load()
    return [[1 if px[x, y] >= threshold else 0 for x in range(width)]
            for y in range(height)]


def compose(width: int, height: int, items) -> Pixels:
    """Place (pixels, x, y) items onto a screen canvas (layout mode)."""
    canvas = [[0] * width for _ in range(height)]
    for px, ox, oy in items:
        for y, row in enumerate(px):
            for x, p in enumerate(row):
                if p and 0 <= ox + x < width and 0 <= oy + y < height:
                    canvas[oy + y][ox + x] = 1
    return canvas
