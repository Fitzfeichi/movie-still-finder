# 图片处理

[English](image-ops.md) · [中文技能说明](../SKILL.zh-CN.md) · [中文首页](../README.zh-CN.md)

`scripts/still.py` 提供命令，`scripts/still_lib.py` 用 Pillow 处理图片。保留原图，每个新版本都用不同的输出文件名。

## 三条原则

1. 先用 `Image.open(BytesIO(data))` 在内存中读图并检查格式和尺寸，再保存有效图片，减少图标和错误页面混入候选。
2. `crop`、`subtitle` 和 `deliver` 分别输出处理版或交付副本，原候选留在工作目录。
3. 预览图等比缩放，空余处留边。强制裁满格子会截掉人脸或字幕。

## 编号预览图 · `grab` 和 `sheet`

每格建议宽 200–300 像素，浅色背景，编号印在下方。抓图时快速、标准、深度模式每页分别放 12、24、42 格。单独执行 `sheet` 默认每页 42 格。

`grab` 生成 `contact_1.jpg`、`contact_2.jpg` 等预览图。用图上的编号在 `manifest.json` 中找来源。已有候选可用 `sheet <dir>` 重新拼图。让视觉模型或人直接看图，文件名 `p1_07.jpg` 只表示编号。

## 裁去原有字幕 · `crop`

```bash
python scripts/still.py crop in.jpg --bottom 100 --for-subtitle-removal -o clean.jpg
```

- 过往样本中，底部 95–100 像素常包含字幕条及右下角的平台水印。只为更换字幕时，部分图片裁约 58 像素就够了。
- 普通裁剪省略 `--for-subtitle-removal`。该参数只记录去字幕的目的。
- 有些字幕位置更高，处理后重新打开成品，检查字幕残留及人物构图。

## 合成字幕 · `subtitle`

```bash
python scripts/still.py subtitle frame.jpg "I see you" -o out.png \
  --note "subtitle composited, not native"
```

- 白字黑描边，主行字号为 `max(24, int(width * 0.028))` 像素，描边随字号变化。
- 底部用渐变压暗，透明度参数从 0 逐渐接近 105，避免黑条挡住人物。
- 双语字幕用 `--second-line` 添加较小的第二行，约为主行的 55%，两行居中。
- 自动寻找系统字体。中文缺字时用 `--font /path/to/font.ttf` 指定支持中文的字体。
- 交付清单和图注都要写明“后期合成字幕”，以免读者误认成影片自带的文字。

## 封面试裁 · `deliver`

配置启用 `cover_crop_preview` 时，程序把精选图片按目标比例试裁，纵向排列在一张对比图里。公众号模式默认比例为 2.35:1，`anchor` 为 0.42，输出宽度为 900 像素。

上下裁剪时，`anchor` 为 0 保留顶部，为 1 保留底部。宽幅画面可从 0.42 开始试，接近方形的画面可试 0.22，给天空或人物头顶多留空间。整批图片共用配置值。原图过宽时，程序从左右居中裁剪。

试裁图只用来比较。确定构图后，另从原图制作成品并检查。

## 来源记录

交付 `manifest.json` 记录生成时间，以及各图的编号、来源页、直链、尺寸、填写的片名与年份、处理步骤和字幕合成标记。详见[交付与来源](delivery.zh-CN.md)。

## 字体查找

| 系统 | 常见路径或文件 |
|---|---|
| Windows | `C:\Windows\Fonts\arialbd.ttf`、`segoeuib.ttf`、`msyh.ttc`（中文） |
| macOS | `/System/Library/Fonts/Supplemental/Arial Bold.ttf`、`/Library/Fonts/Arial Unicode.ttf` |
| Linux | `/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf`、`.../noto/NotoSansCJK-Regular.ttc` |

`still_lib.load_font()` 尝试指定字体、常见系统路径和 DejaVu 字体，最后使用 `ImageFont.load_default()`。如果中文显示成方框，请用 `--font` 指定字体并重新看图。
