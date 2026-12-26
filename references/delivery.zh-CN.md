# 交付、来源与版权

默认由助手看图后代选。用户说“我自己选”或“等我选”，即使只要一张图，也用 `--profile profiles/manual.json`。明确需要公众号编辑交付时才用 `--profile profiles/editorial-wechat.json`，另附全量候选和 2.35:1 封面试裁对比。搜索前确定配置，取图和交付沿用同一配置，交付目录须为空或尚未创建。两种人工流程都要确认选图，改图后另行确认。

按需求在 brief.json 顶层填写 `placements` 数组（article、cover、social、slide、reference）。单一用途会预选，未知时省略。中文选图页给 shortlist 加 `--zh`。用户回贴网页选择时，按 ` + ` 拆分每张图的用途，原文原序写入对应的 `placements` 数组，如 `["PPT", "朋友圈"]`。自然语言回复需对照本批次核实编号和用途。缺原图的预览不得交付。

[English](delivery.md) · [中文技能说明](../SKILL.zh-CN.md) · [中文首页](../README.zh-CN.md)

## 两种布局

**默认（`minimal.json`）** — `single-folder`：

```
delivery/
  selected/       按 picks.json 命名的精选图片
  manifest.json   来源与处理记录
```

**使用 `editorial-wechat.json` 时** — `dual-folder`：

```
delivery/
  selected/         按选图清单交付的原图或处理版
  all-candidates/   按来源分组的已下载原图，含已选图片
  previews/         尚未入围的小图（如有），重新选用时先取原图
  cover_compare.jpg 精选图按 2.35:1 试裁的对比图
  manifest.json
```

用户看过精选后，可能会从其他候选里重新选图。未入选的图片也要保留。

规则：

- 完整的候选集要原样复制，不做过滤、重命名或去重。同一帧的不同分辨率副本属于预期情况，予以保留。
- 中间产物（原始 HTML、编号预览图、候选目录）都要保留。不要为了整洁而清理。
- 本仓库中没有任何脚本调用删除操作。
- 分开报告精选、候选原图和预览的数量。改选预览时先重新执行 `shortlist`，检查原图后再确认。

## picks.json

```json
{
  "request": "what the image is for",
  "profile_hint": "editorial-wechat",
  "picks": [
    {
      "id": "p1_02",
      "as": "01_cover.jpg",
      "film": "Film Title (year)",
      "note": "why this frame",
      "edited_file": "clean.jpg"
    }
  ]
}
```

`id` 要与编号预览和 `work/manifest.json` 中的候选编号一致。`as` 指定交付文件名。封面对比图的所有图片共用配置中的裁剪位置 `anchor`。

若使用原图，省略 `edited_file`，并让 `processed` 保持未设置或为 "none"。若是编辑后的版本，把 `edited_file` 设为相对于工作目录的路径。保留由 `crop` 或 `subtitle` 生成的相邻 `.edit.json` 文件。缺少这份记录的旧改图需从原图重新处理一次。交付时会依据记录的哈希校验这两个文件，并使用记录的处理步骤。编辑文件缺失或哈希不匹配，会在复制任何选中图片之前就失败。

`subtitle_composited` 记录是否执行过 `subtitle` 命令。它无法识别原图是否自带文字。裁字幕时用 `crop --for-subtitle-removal` 标记意图，再看图确认。替换字幕时，`processed` 依次保留裁剪和合成两步。

## 公众号模式如何确认选图

在 `grab` 或 `frames` 和最后的 `deliver` 命令中都加上 `--profile profiles/editorial-wechat.json`。

1. 等用户明确选定编号和用途，再由 Agent 准备选图清单，用 `review ./work select` 记录回复。
2. 原图可直接交付。改过的图片需要先展示给用户，等用户认可后再执行 `review ./work edits`。两条确认命令都需传入 `--picks` 和 `--reply`。
3. 换一批或改需求时，用 `review ./work reset` 重置确认，保留候选。
4. 批次、选图清单或原图改变，需要重新选图确认。处理后的画面改变，需要再次确认预览。

本地 `review.json` 包含用户回复，请勿外发。完整命令顺序见[技能中文对照版](../SKILL.zh-CN.md)。

## manifest.json 结构

`grab` 在工作目录记录候选，`deliver` 在交付目录记录最终文件。

```json
{
  "generated_at": "2026-11-06T12:00:00Z",
  "profile": "editorial-wechat",
  "request": "...",
  "sources": [
    { "page": "https://...", "fetched_at": "...", "status": 200, "urls_found": 120 }
  ],
  "items": [
    {
      "id": "p1_02",
      "file": "selected/01_cover.jpg",
      "source_page": "https://...",
      "source_image": "https://.../frame.jpg",
      "film": "Film Title (year)",
      "width": 1329,
      "height": 720,
      "edited_file": "clean.jpg",
      "processed": ["cropped 100px bottom"],
      "subtitle_composited": false,
      "note": "..."
    }
  ],
  "dead_ends": [
    { "host": "example.com", "status": 403, "action": "switched source" }
  ]
}
```

交付前检查每张图的来源页 `source_page` 和图片直链 `source_image`。缺少任一项时先补查。无法确认许可时，在说明中标记 `unknown`。

## 交付说明必须写明的内容

1. 每个文件夹装了什么，里面有多少张图片。
2. 每张图片的来源页面和直链 URL（或指向 `manifest.json` 的说明）。
3. 片名与年份。相关时注明集数／场景。
4. 字幕是被裁掉了，还是被合成上去的（合成 = **不是**原生画面），以及水印是否被去除。
5. 与需求不符的任何偏差及其原因（例如“影片中不存在所要求的那句台词。这是相邻的真实场景”）。
6. 失效的主机及替代办法。
7. 下文的版权边界。

## 各种状态不可混用

`candidate` / `selected` / `inserted into the article` / `published` 是不同的状态。交付一张选中的图片，并不等于声称它已被发布。本技能从不发布，也从不修改稿件。

## 版权边界

- 案例剧照不在代码许可范围内。用户获得的图片是第三方素材，受其各自权利约束。
- 逐帧图库、编辑用截图和宣传剧照归制片方／出版方所有。为个人学习或作为草稿配图而下载，并不构成再分发或发布的许可。
- 为 API 或搜索服务付费，**并不**买到其图片的版权。
- 合成字幕的版本需明确标注，避免读者误以为该台词出现在原始画面中。
- 公开发布前，先取得授权，或改用官方／媒体宣传素材。未经核实的许可标为 `unknown`。
- 屏蔽自动化访问的主机要记录并跳过。不要绕过访问控制，也不要把绕过后取得的来源说成可用。

中文长文建议将来源记录和草稿一起保存，公开使用前与权利人确认许可范围。
