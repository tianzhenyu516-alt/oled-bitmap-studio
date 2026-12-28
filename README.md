# OLED Bitmap Studio — 取模器

Text / image -> monochrome bitmap -> C array for OLED & LCD displays.
One window, live preview, click pixels to edit, copy-ready export.
No project files, no account, works offline.

文字 / 图片取模，一键导出 C 数组。打开就能用：输入文字或导入图片，
实时预览点阵，点击像素可修改，复制数组直接粘进工程。

## Download / 下载

[Releases](https://github.com/tianzhenyu516-alt/oled-bitmap-studio/releases):
`OLEDBitmapStudio.exe` (Windows), `OLEDBitmapStudio-macos`,
`OLEDBitmapStudio-linux`. Double-click, no install.
Windows 首次打开可能弹“未知发布者”，点“更多信息 → 仍要运行”。

## Features / 功能

- Text rendering with any local TTF/OTF font, any size / 任意字体字号
- Image import with threshold or Floyd-Steinberg dithering / 图片阈值/抖动
- Presets: 128x64, 128x32 OLED, 16x16 / 12x12 / 24x24 汉字, custom size
- Scan modes: horizontal MSB/LSB (image2cpp style),
  vertical LSB (SSD1306 page mode), vertical MSB
  逐行/逐列、MSB/LSB、阴阳码全支持
- Batch per-character export for Chinese font tables / 逐字批量取模
- Invert, flip, rotate, click-to-edit pixels / 反色、翻转、旋转、点选编辑
- Export: C array, Arduino PROGMEM, u8g2 uint8_t; copy or save .h

## Run from source

```
pip install -r requirements.txt
python app.py
```

MIT License. Fonts are not bundled; use fonts you have rights to.
