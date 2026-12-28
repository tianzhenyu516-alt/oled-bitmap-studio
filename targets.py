"""Platform targets: pick your board first, scan mode & format follow.
STM32 / GD32 / CH32 / APM32 / HK32 (domestic STM clones) share plain C.
ESP32/Arduino: Adafruit GFX or u8g2 XBM. Linux boards (Raspberry Pi, RK):
Python bytes or LVGL image descriptor."""
import core

TARGETS = {
    "STM32 / GD32 / CH32 等国产兼容 (Keil/HAL)": dict(mode="vertical_lsb", style="c",
        usage="// SSD1306 页模式: 按页写入 GRAM\n// OLED_ShowPicture(x, y, {w}, {h}, {name});"),
    "ESP32 Arduino (Adafruit GFX)": dict(mode="horizontal_msb", style="arduino",
        usage="// display.drawBitmap(x, y, {name}, {w}, {h}, SSD1306_WHITE);"),
    "ESP32 / Arduino (u8g2)": dict(mode="horizontal_lsb", style="u8g2",
        usage="// u8g2.drawXBMP(x, y, {w}, {h}, {name});"),
    "Arduino AVR (PROGMEM)": dict(mode="horizontal_msb", style="arduino",
        usage="// display.drawBitmap(x, y, {name}, {w}, {h}, WHITE);"),
    "树莓派 / RK Linux (Python)": dict(mode="horizontal_msb", style="python",
        usage="# PIL: Image.frombytes('1', ({w}, {h}), {name})"),
    "LVGL (ESP32/STM32/Linux 通用)": dict(mode="horizontal_msb", style="lvgl",
        usage="// lv_img_set_src(img, &{name}_dsc);"),
    "通用 C 数组 (自己选扫描)": dict(mode=None, style="c", usage=""),
}


def export(target: str, name: str, pixels, manual_mode: str = "vertical_lsb") -> str:
    cfg = TARGETS[target]
    mode = cfg["mode"] or manual_mode
    data = core.pack(pixels, mode)
    w, h = len(pixels[0]), len(pixels)
    if cfg["style"] == "python":
        hexs = "".join(f"\\x{b:02x}" for b in data)
        body = f'{name} = bytes.fromhex("{bytes(data).hex()}")  # {w}x{h}, {len(data)} bytes'
    elif cfg["style"] == "lvgl":
        body = core.to_c_array(name + "_map", data, w, h, "u8g2") + f"""
const lv_img_dsc_t {name}_dsc = {{
  .header.cf = LV_IMG_CF_ALPHA_1BIT, .header.w = {w}, .header.h = {h},
  .data_size = {len(data)}, .data = {name}_map,
}};"""
    else:
        body = core.to_c_array(name, data, w, h, cfg["style"])
    usage = cfg["usage"].format(w=w, h=h, name=name)
    return body + ("\n" + usage if usage else "")
