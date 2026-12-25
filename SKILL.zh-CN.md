# 影视剧照检索助手 · Skill 中文对照版

[English · 正式技能入口](SKILL.md) · [中文使用说明](README.zh-CN.md)

这份中文对照版供人阅读。Agent 只需加载 [SKILL.md](SKILL.md)。想先了解选图体验，可以直接读第 1、5、7 节。

**技能如何触发**　正式入口顶部的 `name` 是 `movie-still-finder`。`description` 面向“剧照、电视剧剧照、剧集截图、电影截图、影视截图、影片帧、文章配图、朋友圈剧照、PPT 剧照配图、封面、影视创作参考”等中英文请求，也包括核实某句对白。宿主根据描述判断是否调用，用户也可以直接指定入口。默认脚本需要 Python 3.9+ 和 Pillow，无需登录或密钥。梗图属于可选功能。

**入口中的其他信息**　显示名为 Movie Still Finder，版本 1.1.0，作者 Fitzfeichi，代码许可 MIT。类别为媒体，标签涵盖电影帧、图像搜索、文章配图、封面和 Agent 工具。默认配置为 `profiles/minimal.json`。

## 1. 谁负责哪一步

> “我想找一张两个人吵完架后，坐在一起却不说话的电影画面。”

Agent 把“沉默”转成看得见的线索，例如两个人各自望向一边。它核对剧情、找到图库或影评网页，再让脚本批量取图、编号、拼成预览。视觉模型或人查看候选。公众号模式下，由创作者选定最终画面。

```text
提出需求 → 核实线索 → 选择来源 → 批量取图 → 编号预览
         → 看图筛选 → 获取高清原图 → 按需裁剪或加字幕
         → 复查成品 → 交付图片和来源清单
```

- **必须看图。** 文件名只能定位候选，无法说明画面是否贴合文章。
- **先核实再找图。** 具体的台词、场景或集数都要核对。有些流传很广的说法只是影评概括，见[事实核查](references/fact-check.zh-CN.md)。

### 同一主题，按用途选图

先从上下文判断用途。只有用途会改变选图且无法判断时，才在同一轮顺带问。用户没指定或交给助手决定时，优先选最直观贴题的图。先满足主题、读者和明确要求，再按用途排序。

| 用途 | 选图时重点看什么 |
|---|---|
| 文章正文 | 画面能否接住段落的具体意思或情绪转折 |
| 社交媒体 | 缩到手机大小，不熟悉剧情的人能否读懂情绪 |
| PPT | 指出文字放哪一侧，检查远看时的反差和人物位置 |
| 封面 | 缩略图里主体是否醒目，目标比例下标题会不会挡人、裁边会不会丢掉关键细节 |
| 影视创作参考 | 说明构图、光线或色彩如何产生效果，提出可复现的拍摄建议，不猜器材和导演意图 |

一题多用时复用同一批候选和搜索额度。每种用途给出首选和局限，允许重复选中同一张。用途不改变确认配置，也不代表同意改图。见[对比示例](references/workflow.zh-CN.md)。

### 搜索前，什么时候需要问一句？

先看用户已经说过什么。具体画面或镜头足够明确时直接搜。只有主题宽泛、不同理解会改变选图时，才一次问清缺少的选项，等用户回复再查网页、取图。允许只回答一部分。

- **怎么表达？** 第一眼能看懂的动作、熟悉角色或故事才懂的联想，或两种都要（默认）。作品范围可选不限（默认）、国产、海外或指定作品与类型。
- **想看多少？** 同一轮提供快速 3 张、标准 6 张（默认）、深度 9 张。已指定就沿用，不单为模式打断搜索。只有考虑文化联想时才顺带问读者，可跳过。
- **“你直接帮我决定”** 或只回答部分选项时，保留已有要求，缺项用默认值，读者按普通大众考虑，直接开始。代选搜索条件不代表确认选图。取图和推荐沿用同一模式。
- 两种都要时分组展示。标准模式争取各 3 张，其他模式尽量均分，可按质量调整，同一张只算一次。直观画面不限制作品知名度。文化联想优先选目标读者熟悉的作品，说明需要知道哪段故事才能理解。见[对话示例](references/workflow.zh-CN.md)。

## 2. 每个配图需求用哪种模式

| 模式 | 从哪里找 | 每轮最多尝试的图片链接 | 每页预览 | 推荐目标 |
|---|---|---:|---:|---:|
| 快速 quick | 先找最合适的来源 | 18 | 12 | 3 张 |
| 标准 standard（默认） | 比较多个合适来源 | 40 | 24 | 6 张 |
| 深度 deep | 多个来源、不同画面思路 | 84 | 42 | 9 张 |

模式决定搜索范围，通用或公众号配置决定由谁确认，两者独立。给 `grab` 或 `frames` 加 `--mode quick` 或 `--mode deep` 即可切换。链接上限仅适用于 `grab`，可用 `--limit` 覆盖。每页数量可用 `--per` 调整。

- 只读当前需要的一种语言、一份手册。同一需求尽量沿用已核实的资料和预览，发生变化或存在疑问再核对。
- 多次传入 `--page` 可比较多个页面。先看第一张编号预览，首屏从不同页面和不同位置取样。相似画面往后排，只有文件内容完全相同的图片会合并展示，原件和编号全部保留。
- 看图后，用实际编号执行类似 `python scripts/still.py shortlist ./work p1_02 p2_03` 的命令，查看推荐拼图和对应来源。看图后为实际编号加标签，例如 `--zh --tag p1_02=clean --tag p2_03=subtitles,logo`。干净画面用 clean，字幕用 subtitles，角标用 logo，宣传素材用 promo，拼图用 collage，拿不准用 uncertain。推荐时列出标签、尺寸、来源，用一句话说明画面背景和它为什么贴题。宣传素材单列，保留角标和字幕说明。入围图片或看不清的细节再打开大图。
- 画面贴题、来源可靠且数量足够时停止。不足时先翻下一页，再换来源。宁可少推荐，也不凑数。指定某个镜头时，找到准确画面即可停止，不能只看首页就断言没有。

### 快速上手（默认通用模式）

从项目根目录执行。下面是历史测试用的图库地址，源站可用性会变化。先用 `probe` 探测，再试一张实际图片。`--image-referer` 通常使用站点根地址。

```bash
python -m pip install -r requirements.txt
python scripts/still.py probe --only --host "https://movie-screencaps.com/avatar-2009/page/114"
python scripts/still.py grab --out ./work --page "https://movie-screencaps.com/avatar-2009/page/114" --image-referer "https://movie-screencaps.com/" --mode standard
```

在 `work/candidates/` 找候选，在 `work/manifest.json` 看来源，打开 `work/contact_1.jpg` 等编号预览。查看全部候选（含重复图）时执行 `python scripts/still.py sheet ./work/candidates --out ./all-previews`。

参考[选图模板](examples/sample-picks.json)准备 `picks.json`，把示例编号和片名换成实际值。假设选中 `p1_02`，需要裁去底部 100 像素的字幕。先执行第一行，打开成品检查，再执行第二行。

```bash
python scripts/still.py crop ./work/candidates/p1_02.jpg --bottom 100 --for-subtitle-removal -o ./work/clean.jpg
python scripts/still.py deliver ./work --picks picks.json --profile profiles/minimal.json --out ./delivery
```

交付处理版时，把 `edited_file` 写成相对于工作目录的路径，例如 `clean.jpg`。保留同目录的 `clean.jpg.edit.json`。交付原图时省略 `edited_file`。

如果需求里有台词，先用 `quote` 查可能的影片和时间点，单位为毫秒。仍需核对说话人和具体场景。

```bash
python scripts/still.py quote "I see you" --title Avatar
```

离线测试见[快速上手（英文）](examples/quickstart.md)第 D 节。命令列表可用 `python scripts/still.py --help` 查看。

## 3. 根据需求选择来源

- 用户指定国产、海外、电影、电视剧或动画时按要求筛选。没有限定时，根据读者和画面匹配度选片，国内外作品同等考虑。先搜“片名 + 剧照”，核对年份和版本，再看图筛人物与动作。结果不足时每次只加一个条件，跑题就撤回。国内网络优先查中文媒体、剧评和剧照页。找到同一作品的新浪、央视网、澎湃或豆瓣备用页后，给 `grab` 加 `--fallback 备用页网址`，见[来源指南](references/sources.zh-CN.md)。
- 快速模式优先尽快找到贴题画面，标准模式比较不同来源，深度模式再查别名和不同场景。每张入围图都要对照画面、附近图注和上下文，防止影评引用其他作品。优先正片画面，宣传照单列为备选。海报、采访、幕后照不计入正片数量。不能仅凭标题认定集数或镜头。


| 需求 | 首选 | 备选 |
|---|---|---|
| 电视剧某一集 | 核实剧名、季数和集数，优先查找带配图的分集介绍或剧评，用 `grab` 获取候选 | 找不到指定画面时说明情况，先征得同意再换相近镜头 |
| 场景或感觉 | 带图注的文章、FilmGrab 精选剧照库，使用 `grab` | 逐帧图库配合人工或视觉模型筛选 |
| 某个角色说出一句台词的画面 | `quote` 查时间点，核实后到图库找画面。需要合成时明确标注 | 影评中自带原字幕的截图 |
| 宽幅、无字幕的封面 | 精选剧照库 | 观察原图后用 `crop` 试裁底部 95–100 像素 |
| 有本地视频 | [本地语义检索](references/optional-adapters.zh-CN.md) | — |
| 梗图 | [梗图附录](references/meme-optional.zh-CN.md) | — |

## 4. 每个 Agent 都需要遵守的规则

1. 不索取密钥，不代登录，不绕过付费或反自动化限制。站点返回 403 时记录情况并换源。
2. 从实际网页获取地址。网页能打开，图片仍可能下载失败。图片请求只校正一次 `Referer`，仍然被拒就换源。
3. `grab` 自动记录来源页、图片直链和尺寸。Agent 补全核实后的片名、年份，交付前检查 `manifest.json` 和处理记录。
4. 添加字幕后在图注中写明“后期合成字幕”。裁去原字幕和添加新字幕分别记录。
5. 打开成品确认内容和尺寸。默认交付宽度至少 1000 像素，低于要求会有警告，需要说明。
6. 按选定的配置执行人工选图、资料核实、双文件夹交付和封面试裁。

## 5. 两种模式与人工确认

默认配置 `profiles/minimal.json` 允许 Agent 在看图后自动选片。公众号配置 `profiles/editorial-wechat.json` 要求由人选图，核实场景和来源，标注字幕处理情况，交付精选、全量候选和 2.35:1 封面试裁对比图。参数见[配置说明（英文）](profiles/README.md)。

1. **展示候选，等用户选择。** 用 `grab` 或 `frames` 获取候选以及用 `deliver` 交付时，都加上 `--profile profiles/editorial-wechat.json`。展示编号和简短推荐理由。用户说“第 2 张做封面”，就对照实际预览确认编号。用途或编号有歧义时再问。
2. **需要更多候选时，保留上一批。** 用户说“换一批”或改变要求时，执行 `python scripts/still.py review ./work reset` 重置确认。展示新一批或全部候选，继续等用户选择。
3. **记录选图。** 用户明确选择后，Agent 把编号、用途和计划使用的改图路径 `edited_file` 写入 `picks.json`，再记录真实回复。只用原图时，确认一次即可。
4. **处理过的图片再确认一次。** 裁剪、加字幕等处理完成后，先把成品展示给用户。等用户认可，再记录第二次回复。改选需要重新确认选图，改图内容变化需要重新确认预览。

下面的 Bash 命令供 Agent 参考。用户直接在聊天里选图即可。`$SELECTION_REPLY` 和 `$EDIT_REPLY` 分别代表实际选图回复和改图确认回复。Agent 必须如实转录，程序负责核对批次、选择和文件是否一致。含回复的 `review.json` 只保存在本地。

```bash
python scripts/still.py rules --profile profiles/editorial-wechat.json
python scripts/still.py review ./work select --picks picks.json --reply "$SELECTION_REPLY"
# 只有改图才执行下一行，须先展示成品并得到明确认可
python scripts/still.py review ./work edits --picks picks.json --reply "$EDIT_REPLY"
python scripts/still.py deliver ./work --picks picks.json --profile profiles/editorial-wechat.json --out ./delivery
```

## 6. 按需查阅八份参考手册

| 手册 | 什么时候读 |
|---|---|
| [完整流程与验收](references/workflow.zh-CN.md) | 从需求到最终交付的 12 步 |
| [图片及台词来源](references/sources.zh-CN.md) | 挑选图库、核对请求参数、换源 |
| [常见问题排查](references/pitfalls.zh-CN.md) | 按编号查找访问失败、图片偏题等问题 |
| [图片处理](references/image-ops.zh-CN.md) | 编号预览、裁剪、字幕、字体和封面试裁 |
| [事实核查](references/fact-check.zh-CN.md) | 核实剧情、原话、说话人及图片性质 |
| [交付与来源](references/delivery.zh-CN.md) | 选图清单、人工确认、来源记录和使用许可 |
| [梗图](references/meme-optional.zh-CN.md) | 从文章的情绪或笑点寻找梗图 |
| [可选扩展工具](references/optional-adapters.zh-CN.md) | 本地视频检索及需要授权的服务 |

## 7. 交付前自查

- [ ] 已核实指定的台词或场景。
- [ ] 人或视觉模型已看过编号预览。
- [ ] 最终文件能打开，画面符合文章需求。
- [ ] 来源页、图片直链、片名和年份已记入清单。
- [ ] 已说明字幕裁剪和后期合成情况。
- [ ] 图片宽度达到 1000 像素，或已说明例外。
- [ ] 已记录失效来源和替代办法。
- [ ] 需要人工选择和改图确认时，已有对应记录。
- [ ] 保留了候选及中间文件。

## 8. 使用范围

这个技能负责找图和准备文件。它不会发布文章、修改原稿或替创作者敲定封面。图片使用许可需另行核对，见[交付手册](references/delivery.zh-CN.md)。
