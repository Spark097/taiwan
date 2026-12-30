# 架构

写函数名，不写行号，行号改几次就不准了。

## 总览

```
        离线（Python）                              在线（浏览器，纯静态，无构建步骤）
raw/ ─ fetch.py ─► pipeline/01…12                index.html   外壳：面板容器，?pack=名称（默认 taiwan）
                      │                              │
              out/*.parquet（中间档）             engine/app.js   载入内容包和它的数据
                      ▼                              │
     web/packs/taiwan/data/*.json ─────────►  packs/taiwan/pack.js   台湾的全部内容
人工：events.json、landmarks.json                    │ 使用
draw_art.py、draw_kit.py ─► art/*.svg             engine/*.js   格子、事件、示踪、图层栈、画面
                                                     │ 使用
checks/verify.py     只读最终数据                 vendor/   MapLibre（海、周边陆地）+ deck.gl（其余全部）+ h3
checks/engine_test.mjs  引擎，部署前自动跑
checks/ui_test.mjs      开浏览器走一遍
```

## 引擎与内容包

| 文件 | 管什么 |
|---|---|
| `engine/app.js` | 载入内容包，启动 |
| `engine/grid.js` | H3 格 + 几层归属 → 各层边界、外框、名称位置、经纬度找格子 |
| `engine/events.js` | 地点归格、按格分组、回溯、类型符号 |
| `engine/tracer.js` | 站点连成路线、逐站播放、小火车、控制条 |
| `engine/stack.js` | 图层顺序：底色 + 至多一种叠加符号，第二种放不进去 |
| `engine/atlas.js` | 把插画拼成一张大图 |
| `engine/view.js` | 地图、窄屏抽屉、提示框、名称防挤 |
| `engine/sim.js` | 推演：可复现的随机数、几个群体占格、每隔几回合存一帧、跑 N 次汇总。台湾没有用到，是和 spark097/europe-sim 共用时留下的 |

这里只有一个内容包 `taiwan`；推演内容包「惩罚的谱系」在另一个仓库 spark097/europe-sim，引擎最初是同一份，现在各自维护，改了这边的引擎不同步过去。引擎里只放和内容无关的东西，内容包专用的留在包里。

内容包导出 `title`、`map`（取景、缩放、底图）、`data`（要载入的资料档名）和 `start(view, data, base)`。`engine_test.mjs` 用地中海上的一块假格子跑引擎，并检查引擎源码里没有任何内容包（台湾的县市、选举，或推演的尼采、惩罚）的专用字眼；两个仓库里这份测试保持一致。

## 数据怎么进来

核心是**格子 × 村里的面积权重表** `pipeline/out/hex_vill_weights.parquet`，靠它把村里的统计摊到格子：

```
01_boundaries  村里界
02_grid        铺格子 → 权重表
  ├─ 03_terrain  04_population  05_income ─► 06_export ─► hexes.json
  └─ 08_election ─► elections.json（只有最近两场到格子）
07_basemap     land.json（周边陆地）
09_districts   官方村里直接加总，不经格子 ─► districts.json
10_history     历届选举，换算到今天的乡镇 ─► history.json
11_ballots     公投、投票率 ─► ballots.json
12_ages        年龄结构 ─► ages.json
```

`start()` 一开始把它们汇成三种形状一致的记录：格子 `hexes`、乡镇 `towns`、县市 `counties`，都带 `{id, pop, area, income, votes, …}`。`recordOf()` 把一格对应到当前单位的记录；历届、公投、年龄只到乡镇，单格用 `areaOf()` 借所在乡镇的。

命名要小心：`events.json` 在 `pack.js` 里叫 `history`，`history.json` 叫 `past`。

## 从操作到画面

```
操作 ─► 改 state ─► update()  清颜色缓存，重画图例和卡片
                      └─► render()  用 state 重建全部图层
```

`state` 是唯一的状态来源，但没有自动通知：改了它就要自己调 `update()`、`render()`、`drawEvents()` 或 `card()`。面板都是整块重写 HTML 再绑定按钮。浏览器控制台里可用 `__civ` 看到 `map`、`hexes`、`state`。

图层由下往上（`render()` 交给 `stack()`）：

```
名称上   区标识 | 事件符号、件数、小火车
名称     县市名 / 乡镇名
名称下   支线连线 | 铁轨
边框     乡镇界、县市界、选中和悬停的外框
边框下   地图标志
底色     8,050 格；按乡镇、县市上色时，也是用格子涂同一个颜色拼出来的
```

互斥规则：

- `state.token` 决定叠什么：`pull` `fort` `age` `coin` `pop` 是区标识（只在选举图上），`mark` 是地图标志，空的是历史事件
- 打开事件面板会换成事件，收起再换回来（`resume` 记住原来的）
- 坐火车时（`state.tour`）底色变素，只留事件和铁轨
- 选中一个区后（`state.pin`），只标它所在的县市

防挤：名称用 `uncrowded()`；区标识用 `tokenList()`，按重要程度依次放，放不下的不画，放大后再出现。

## taiwan/pack.js 里有什么

一个约 1,200 行的文件，几乎都在 `start()` 里，共用同一个 `state`。依序是：状态、单位记录、区标识的算法和样子、颜色、名称、历史事件、插画、绘制、人物支线、时间列车、提示、卡片、窄屏抽屉、图例。

要拆就一次拆一块，先拆零件（算法和样子，不直接改 `state`）；拆之前和之后都跑 `ui_test.mjs`，并逐张比对截图。

