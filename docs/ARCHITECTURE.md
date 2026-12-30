# 架构说明（阶段 1）

基于 `main` @ `1c7b5e2`。行号指 `web/index.html`。

> 阶段 2 之后的变动：拿掉了 `towers`（人口高楼）、`fog-*`（迷雾）和「原」角标；地图标志改为「地图上叠什么」里的独立选项（`marksOn()`），和区标识、事件三选一；窄屏改成上栏 + 下方抽屉（`place()`、`drawTabs()`）。
>
> 阶段 3 之后：事件圆点（ScatterplotLayer）换成格子上的符号（IconLayer `events` + 件数 `event-count`）；每个地点载入时算出 `p.cell`、`p.spot`（格心），`eventCells()` 按格子分组，`eventsIn(r)` 给卡片做回溯。下文行号仍指阶段 1 的版本。
>
> 阶段 4 之后：`index.html` 只剩外壳；原 `start()` 搬到 `web/packs/taiwan/pack.js`，数据和插画搬到 `web/packs/taiwan/{data,art}/`。从中抽出的引擎在 `web/engine/`（见 README「引擎与内容包」）：§3.3 的边界、外框、名称位置 → `grid.js`；事件归格、分组、回溯 → `events.js`；§2.2 的 `rail/train` 与坐火车播放 → `tracer.js`；§2.2 的图层顺序 → `stack.js`（底色、叠加符号的 under/mid/over 三段、边框、名称）；窄屏抽屉、防挤、提示框位置 → `view.js`。`#reign` 改名 `#era`。§4 的耦合清单中，台湾专用的部分都留在 pack.js。
>
> 阶段 5：`sim.js` 改成按编号 0…N-1 和定长数组运算（`space()` 预先算好连接，可带权重表示海路），`simulate` 可每隔几回合存一帧供回放和逐格回溯；第一个推演内容包 `web/packs/punish/`，见 README。

## 0. 总览

```
            离线（Python，一次性）                          在线（浏览器，纯静态）
 ┌──────────────────────────────────────────┐      ┌───────────────────────────────────────────┐
 │ raw/  ──fetch.py──►  pipeline/01…12      │      │ index.html                                │
 │                          │               │      │  ├─ MapLibre：海 + 周边陆地(land.json)    │
 │                 out/*.parquet（中间档）   │      │  └─ deck.gl MapLibreOverlay：其余全部     │
 │                          ▼               │      │       ▲                                   │
 │                    web/data/*.json ──────┼──────┼─► start()  一个闭包，含全部状态与逻辑     │
 │ 人工：events.json、landmarks.json        │      │                                           │
 │ draw_*.py ──► web/art/*.svg              │      │                                           │
 └──────────────────────────────────────────┘      └───────────────────────────────────────────┘
       checks/verify.py 只读最终产物验收                 GitHub Pages 直接发布 web/
```

没有构建步骤、没有模块、没有后端。前端所有逻辑在 `start()`（217–1592）一个函数里。

## 1. 数据怎么进来

### 1.1 离线管线

核心是一张 **格子×村里 面积权重表** `out/hex_vill_weights.parquet`（02 生成），其他统计都靠它从村里摊到格子：

```
01_boundaries  村里界 → WGS84（缺口地块代码第 9 位为 G）
      │
02_grid  H3 res7 铺陆地 → grid.parquet + hex_vill_weights(h3, VILLCODE, area_m2, vill_share, hex_share)
      │
      ├─ 03_terrain     DEM 聚合 → elev / slope / terrain
      ├─ 04_population  Σ pop(vill)·vill_share → pop，city
      ├─ 05_income      村里中位数按人口加权
      │        └─► 06_export → hexes.json
      ├─ 08_election    Σ votes(vill)·vill_share → elections.json（仅最近两场有格子级）
      │
07_basemap   Natural Earth，挖掉台湾本体 → land.json
09_districts 不经格子，官方村里直接加总 → districts.json（368 乡镇 + 22 县市）
10_history   1994 起历届，换算到今天的乡镇 → history.json（只到乡镇）
11_ballots   公投 + 各场投票率 → ballots.json（只到乡镇，按 towns 数组下标排）
12_ages      年龄结构 → ages.json（2018 起，按 towns 数组下标排）
```

### 1.2 前端读入的 9 个文件

| 文件 | 粒度 | 生成 | 进入 `start()` 的参数名 |
|---|---|---|---|
| hexes.json (1.2 MB) | 8050 格 | 06 | `{meta, hexes}` |
| elections.json (0.9 MB) | 格 | 08 | `recent` |
| districts.json | 乡镇/县市 | 09 | `districts` |
| **events.json** | 点 | 人工 | **`history`** |
| landmarks.json | 点 | 人工 | `{kinds, landmarks}` |
| **history.json** | 乡镇/县市 | 10 | **`past`** |
| ballots.json | 乡镇 | 11 | `ballots` |
| ages.json | 乡镇 | 12 | `ages` |
| land.json | 多边形 | 07 | MapLibre 直接读 |

注意命名错位：文件 `events.json` 在代码里叫 `history`，文件 `history.json` 叫 `past`（210、217 行）。阶段 4 应统一。

### 1.3 载入后的归一化（217–300）

全部汇成三种「单位记录」，形状一致：`{id, county, town?, pop, area, income, votes{场次:[[候选人下标, 票数]…]}, ref{}, poll{}, ages{}}`

```
hexes[]          ──► h.id=h3, h.votes 只有 recent 两场（县市长先按本县候选人过滤）
towns  Map(368)  ──► votes 并入 past；ref/poll/ages 按下标挂上
counties Map(22) ──► 由 towns 加总 ref/poll/ages
national         ──► 全台合计（公投、投票率）
```

`recordOf(h, unit)`（327）把一格映射到它所属的格/乡镇/县市记录；`areaOf(r)`（291）让单格借用所在乡镇的资料（公投、投票率、年龄、历届）。

## 2. 图层怎么叠

### 2.1 两套渲染器

- **MapLibre**（187–201）：只画海、周边陆地、海岸线三层，样式内联，不连外部服务。
- **deck.gl**：`MapLibreOverlay({interleaved:false})`（855），盖在 MapLibre 上面一整层，其余全部由它画。

### 2.2 deck 图层栈（`render()` 862–913，自下而上）

```
  ┌ event-label     TextLayer     事件地名（黄字）
  ├ train           IconLayer     坐火车时的小火车
  ├ events          Scatterplot   事件圆点（颜色=事件类型）
  ├ tokens / tokens-pull  Icon    区标识：箭头 | 票仓 | 年龄 | 所得
  ├ town-label / county-label / focus-label   Text
  ├ towers          IconLayer     人口高楼
  ├ thread-* / laid / leg         人物支线连线 | 铁轨
  ├ selected(-back) / hovered / focus(-back)  Path  选中/悬停/聚焦县市轮廓
  ├ fog-0..2        BitmapLayer   报税少的区起雾（看所得时）
  ├ county-border / town-border   Path  沿格子边算出的行政界
  ├ badges          IconLayer     地图标志插画（钉在格心，按米缩放）
  └ hex             H3HexagonLayer  底色
```

### 2.3 互斥规则（谁和谁不同时出现）

```
state.tour ──► 底色变素色、铁轨+火车、隐藏标识/标志/图例
state.token ≠ null（默认 'pull'）
     ├─► 画 towers + tokens
     └─► quiet()=true：隐藏 events 圆点 和 badges
state.token = null（选「事件」或打开事件面板）
     └─► 画 events 圆点 + badges（缩放够大时）
state.pin（选中某区）──► 其他县市底色压暗 FADE，标识/标志只画本县
```

切换逻辑分散在 `showToken`（1390）、`showEvents`（1398）、事件面板开关（1479）和 `resume` 变量里。

## 3. 渲染怎么做

### 3.1 状态 → 绘制

```
用户操作 ─► 改 state ─► update()  ── 清颜色缓存、重画图例、重画卡片
                         └─► render() ── 用 state 重新 new 全部 deck 图层，overlay.setProps
地图 zoomend ─► render()（跨过 TOWN_ZOOM=8.6 时也重画图例的标识段）
悬停 ─► hover() ─► 只在非格子单位时 render()（为了画悬停轮廓）
```

`state`（224–234）是唯一的数据源，但没有订阅机制：每个改动点手动调 `update()` / `render()` / `drawEvents()` / `drawLegend()` / `card()`。面板 DOM 都是模板字符串 `innerHTML` 整块重写，再逐个绑定 `onclick`。

### 3.2 底色

`fill[state.layer](record)`（437–446）→ RGB，按单位记录缓存（`cache`，update 时清空）：

- 选举：领先者党色，按差距从淡到浓（`shade`）；或「某党 ±」时，相对 `baseOf()` 场次的增减。
- 公投：同意/不同意两色按偏离 50% 的程度；或「不跟党走」时用 `fitOf` 回归残差。

H3HexagonLayer 始终画 8050 格；按乡镇/县市上色时，每格取所属单位的颜色，描边同色把格缝盖掉——**乡镇/县市视图其实也是格子画出来的**。

### 3.3 由格子派生的几何

- 行政界（457–470）：遍历每格的 6 个邻居，归属不同就取共享边 `directedEdgeToBoundary`。启动时算一次。
- 区轮廓 `outline(r)`：同理，按需算、缓存。
- 名称位置 `labels()`：每区取离重心最近的格心，保证落在区内。

### 3.4 图片与防挤

- 插画都拼成 atlas（canvas）给 IconLayer：地标 `atlas()`、徽章 `kitArt`、高楼 `towers`、箭头 `drawPulls` 一次画齐 484 种组合。
- 尺寸按米（跟格子一起缩放），有最小像素。
- 防重叠：`uncrowded()`（名称）、`tokenList()`（标识，按权重贪心放置，结果按缩放签名缓存）、`stacked()`（事件圆点 12 px 内合并）。

### 3.5 面板

```
#title      左上   标题 + 统计
#reign      上中   当时的时代 / 执政者 / 1895–今 时间轴
#legend     右上   单位、选举种类与年份、得票/±、标识选择、图例、走势图、地图标志开关
#left       左侧   #events 事件清单（时代/类型/支线筛选）+ #pin 卡片
#tour       下方   坐火车控制条
#credit     右下   资料来源
#tip        跟随   悬停提示
```

窄屏（≤700px）只靠 CSS 媒体查询（107、133–141）：#legend 缩到 170px、#left 改为底部 46% 高、#reign 缩小。三者都是绝对定位、浮在地图上，没有为地图留出可见区域，`roomy()`（481）用固定 padding 猜面板占位来取景。

## 4. 和"台湾"耦合在哪里（给阶段 4 的清单）

| 类别 | 位置 | 例子 |
|---|---|---|
| 格子分辨率、尺寸 | 604、600 | `latLngToCell(…, 7)`，`HEX_M=2600` |
| 视野 | 185–190 | `HOME` 台湾外框，min/maxZoom |
| 行政层级 | 236–329 处处 | `county`/`town` 两级写死，`county+town` 当 id |
| 政党 | 168–172、358、432、956 | 党名、党色、蓝绿二分、宋楚瑜特例 |
| 选举语义 | 219、331–385、396–422 | 总统/县市长/立委、票仓、箭头、拔河 |
| 人口统计 | 357、687–698 | 年龄段、山地原住民乡名单、楼层人数 |
| 历史 | 525–556、1006–1136 | 1895 起点、periods/rulers、火车 |
| 文案 | 全部 | 中文字符串内嵌在模板里 |
| 投影常数 | 655 | `102 公里/度`（迷雾） |

**可以直接抽出的通用部分**：H3 底色层、由格子派生边界/轮廓/标签、atlas 拼图、按米缩放的图标、防挤放置、事件点 + 火车时间线、状态→重绘循环。

**难点**：`start()` 是一个闭包，函数之间共享几十个局部变量，没有接口边界；渲染栈是一个大数组，图层的有无由散落的布尔条件决定。阶段 4 要先把"图层"定成接口（数据 + 可见条件 + 拾取行为），再搬代码。

## 5. 观察到、和后续阶段相关的问题

- **阶段 2（读性）**
  - 窄屏：#legend（右上 170px，最高 100dvh−156px）、#reign（左上）、#left（下方 46%）同时展开时，地图可见区很小；面板之间没有协调。
  - 编码数：选举图默认同时有 底色（党 + 差距深浅）+ 高楼（人口）+ 箭头（位置 + 方向 + 长度 + 黄光 + 数字）+「原」角标，超过两种。
  - 说明文字多在图例里（835–841 的 note），如"白圈是原本的位置""整条涂满 = 一边倒"。
- **阶段 3（事件上地图）**：事件现在是圆点（ScatterplotLayer），挂在 `places[].lng/lat`，和格子没有关联；`places[].town` 已有乡镇名，可直接接 `latLngToCell` 得到所属格。共 88 件事、109 个地点。点格子目前只出区卡片，不回溯事件。
- **阶段 4**：见第 4 节。另有 `web/art/cell/` 30 张格子画面未被使用（README 已注明）。
- **阶段 5**：底图 `land.json` 是挖掉台湾的周边轮廓，欧洲需重做；H3 res 7 铺欧洲+地中海陆地约 200 万格（台湾 8050），前端扛不住；res 5 约 4 万格、res 4 约 6 千格，需要降分辨率或分级加载。项目里目前没有"示踪"和"推演"的代码，是从零写。
