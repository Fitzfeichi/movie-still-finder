# 数据来源

[English](sources.md) · [中文技能说明](../SKILL.zh-CN.md) · [中文首页](../README.zh-CN.md)

下表来自 2026-11-05 至 06 日在 Windows 上的四轮测试。站点情况会变，先运行 `python scripts/still.py probe`，再记录本次访问日期和结果。

## 按需求找图

先搜“流浪地球2 剧照”，再看哪些图里有外骨骼或机库。需要缩小范围时，单独加年份、角色或场景。海外作品可换用原片名加 stills。搜索结果只提供线索，回到来源页核对图注和上下文。

| 要找的画面 | 可尝试的来源 | 核对重点 |
|---|---|---|
| 电影场景 | 新浪新闻、新华网、央视网 | 留意片名角标、新闻字幕条，排除现实新闻照片 |
| 电视剧人物 | 澎湃剧评、分集介绍 | 核对角色、集数和拼图 |
| 动画及海外作品 | 豆瓣单张剧照页、中文影评、可访问的 FilmGrab | 排除同名作品、旧作和宣传海报 |

Agent 先找同一作品的主页面与备用页。用 `grab --out ./work --page URL --fallback ALT`，备用页可重复指定。主批次没有任何图片通过解码和尺寸检查时，才自动取一轮备用页。每轮各用一次候选上限。若图片能打开却跑题，Agent 看图后另换来源。不可把搜索结果里的孤立直链认作来源已核实。

新浪特定缩图和图库明确配对的图片先看小图，入围后用 `shortlist` 取原图复核。原图不可用时更换候选或来源。清单用 `preview_url`、`original_url` 和 `url` 区分预览、原图和当前文件的来源。以解码尺寸为准。选图标签由 Agent 看图后填写，缺少中文字体时预览使用英文。

用 `probe --only --host URL` 检查指定页，再用 `grab --out ./sample --page URL --limit 1` 试图。第一张失败不能断定全站不可用，遇到验证或拒绝访问就换来源。找台词首页能打开也不代表能查到时间点。分别记录页面、图片尺寸和看图结果。

仅在需要排查网络时给 probe 或 grab 加 `--no-proxy`，它只让本次脚本忽略应用代理，不改变系统设置，无法关闭 VPN 或虚拟网卡，也不能证明国内直连。

## 优先级表

| 优先级 | 来源 | 提供内容 | 必需参数 / 请求头 | 限制 |
|---|---|---|---|---|
| 优先 | **精选剧照库**（`film-grab.com`） | 每部影片 100+ 张干净、宽幅、无字幕的画面 | 搜索：`https://film-grab.com/?s=<title>`。提取 `https://film-grab.com/20\d\d/\d\d/\d\d/[a-z0-9-]+`。图片为 `i0.wp.com/...` 或 `wp-content/uploads/...`，无需 Referer | 并非每部影片都有页面（较老／经典片名常缺失）。同一画面会以 5-6 种尺寸出现，因此相邻 ID 可能是重复项 |
| 优先 | **带图注的影评或媒体文章**（中文媒体、微信文章、电影博客） | 观影截图 + 图注文字。在情绪氛围上语义匹配最好 | 微信：完整 URL，包含 `&chksm=...`。提取 `data-src="https://mmbiz.qpic.cn/..."`。下载时带 `Referer: https://mp.weixin.qq.com/` | 反爬与权限策略各不相同。JS 渲染的正文不返回图片。截图通常带字幕／水印 |
| 常用 | **门户文章**（搜狐、新浪、腾讯） | 明文图片链接 + 图注 | 搜狐的 `data-src` 经过混淆：使用页面尾部的明文 URL 列表，其顺序与正文一致 | 头条和 Bilibili 专栏把图片放在 JS 中或置于反机器人页面之后。**2026-11-06 复查：** 搜狐文章页返回 200，并列出 12 个明文 `p*.itc.cn` URL，但无论以文章 URL 还是站点根地址作为 `Referer`，每个图片请求都返回 403。页面可达**并不**证明图片可用——换源 |
| 常用 | **逐帧库**（`movie-screencaps.com`） | 按编号取精确帧，1920x1080 | 图库 `/{slug}/page/{N}`，每页 180 帧。缩略图 `caps2.b-cdn.net/...-{N}.jpg?class=thumbnail`，需 `Referer: https://movie-screencaps.com/`。全尺寸 `i0.wp.com/imgs.screencaps.us/...-{N}.jpg?ssl=1` | 仅限商业院线影片。**没有 Netflix／艺术片** |
| 常用 | `screencapsmovie.com` | 艺术片精选画面，约 1329 px，干净 | 每帧有两个尺寸链接。取 `blogger.googleusercontent.com/img/b/...` 中的 `s1329` 那个。`Referer: https://www.screencapsmovie.com/` | 目录较小。**2026-11-06：** 图库页可打开，但其 `blogger.googleusercontent.com` / `1.bp.blogspot.com` 图片经网络代理返回 `502 Bad Gateway`。批量获取前先试一张 |
| 常用 | `allscreencaps.com` | 覆盖面广的缩略图目录 | `/mobile/intro/{id}.html`。图片位于 `http://img.allscreencaps.com/uploads_s/{id}/s/...jpg` —— **原记录为 HTTP** | 部分影片返回非图片内容。在内存中逐个校验文件 |
| 常用 | 公开台词检索接口（`zhaotaici.cn`） | 台词 → 影片 + 毫秒时间戳 | `php/api/subtitle_seek_api.php?action=seek_all&search_type=text&query=<words_joined_by_>&is_en=1&pageNum=0`。响应 `items[].sentence.json_sub_item.{start,end,zh,en}`，`start` 单位为**毫秒**。`title_filter` 会影响排序，仍可能返回其他影片 | 其截图接口经常返回 500 / COS 404。不要在它们上面耗时间，改用逐帧库 |
| 备用 | 通用图片搜索（Bing） | 直接的图片 URL | `https://www.bing.com/images/search?q=...&form=HDRSC2&first=1&mkt=zh-CN`（简短英文查询可用 `mkt=en-US`）。用 `json.loads(html.unescape(m))["murl"]` 解析 `m="{...}"` | 结果容易偏题，尤其是中文影片查询。务必人工目视复核 |
| 备用 | 百度图片 `acjson` | 中文候选结果 | `image.baidu.com/search/acjson?tn=resultjson_com&...&word=...&rn=30`。用 `json.loads(t, strict=False)` 解析（存在非法转义） | 很快触发限流，随后返回 0 条结果 |

### 查找影片在图库网址中的标识（slug）

**不要**猜 slug。站内 `?s=` 搜索常常什么都搜不到。改用外部搜索：

```
site:movie-screencaps.com "<Film> (<year>)"
site:screencapsmovie.com "<Film>"
site:allscreencaps.com "<Film>"
site:film-grab.com "<Film>"
```

从结果中取准确的 URL。曾连续猜了四个 slug，得到四个 404，之后才改用这个方法。

## 已知不可达 / 不可用（截至 2026-11-06）

| 主机 | 状态 | 原因 |
|---|---|---|
| `shotdeck.com` | 403 | 付费订阅，无公开 API |
| `getyarn.io` | 403 | Cloudflare |
| PlayPhrase.me 公开 API | 403 | `check-bot` 反机器人。仅有人工网页界面 |
| 33台词 | 需签名 | 需要 `X-Token` + `X-Signature` + 登录 |
| Criterion / TMDB 网页 | 403 | 不要绕过 |
| GitHub API 未认证 | 限流 | search 10/min，repos 60/hour。README 用 `raw.githubusercontent.com` |

**换源规则**　遇到 403 或签名要求就换源。不要尝试等效的变通办法，不要循环重试，并记下日期。

## 如何在各来源之间选择

- 封面、宽幅、干净、无文字 → 精选剧照库。
- “吵架之后的两个人”“安静的和解”，任何情绪氛围 → 带图注的影评或媒体文章。
- “01:02:19 处 X 说 Y 的那一帧精确画面” → 台词检索 + 逐帧库。
- 动画／电视剧集的图注 → 影评或媒体文章。通用图片搜索返回的是 logo 卡片、同人画和文字信息图，而不是画面。
- 任何中文内容 → 优先影评或媒体文章而非图片搜索。含“截图”的中文查询容易搜到软件截图。

## 新增或重新验证一个来源

1. `python scripts/still.py probe`（或 `curl -L -s -o /dev/null -w "%{http_code}"`）。
   **这只检查页面主机，不检查图片 CDN。**
2. 抓取一个页面，下载**一张图片**，在内存中打开它，记下所需的请求头。
   文章返回 200 而每张图片都返回 403，则本轮就换源。
3. 用日期更新本表。如果失败，把它加入 [常见问题排查](pitfalls.zh-CN.md)。

## 查询模板

```
# 中文影视和情绪
"<片名>" 并肩 OR 沉默 OR 和解 剧照 影评
site:mp.weixin.qq.com "<片名>" <场景关键词> 影评 / 观后感
"<片名>" 第N话 OR 最终话 表白 画面 影评

# 英文场景
"<Film>" final scene reconciliation still
"<Film>" "I see you" final scene screenshot

# 查找图库
site:film-grab.com "<Film>"
```

在中文图片搜索中，优先用 画面 / 剧照 / 观影截图 / 場面 / キャプチャ，而不是 截图。用简短的词组描述具体动作和场景，避免只输入抽象概念。
