# 台湾 Civ 地图 —— 第一阶段：基础底图

台湾（本岛、澎湖、金门、马祖）铺满 H3 res 7 六边形，共 8,050 格，可切换选举、所得、人口、地形四个图层，前三个可按乡镇市区（默认）、县市或格子上色。规格见 [SPEC.md](SPEC.md)。

## 使用

```bash
pip install -r requirements.txt
python -I pipeline/fetch.py     # 下载原始数据到 raw/（约 230 MB，约 30 秒）
python -I pipeline/build.py     # 重建 web/data/ 下的资料（约 20 秒）
python -I checks/verify.py      # 验收
python -m http.server -d web    # 打开 http://localhost:8000
```

`web/` 是纯静态目录，前端库已放在 `web/vendor/`，推到 `main` 后由 `.github/workflows/pages.yml` 自动部署到 GitHub Pages（仓库 Settings → Pages 的 Source 须选 GitHub Actions）。底图是仓库自带的周边陆地轮廓，运行时不依赖任何外部服务。县市界和乡镇界常驻显示，放大后名称从县市换成乡镇。「区域」图层里每个县市一个色系，相邻乡镇深浅不同。

## 数据

| # | 数据 | 实际使用 | 资料集 |
|---|---|---|---|
| D1 | 村里界 | 2021-09 版，npm `taiwan-atlas` 的简化版 | 7438 |
| D2 | 海拔 | Copernicus GLO-30（聚合成约 90 m） | 官方 DEM 为 7507 |
| D3 | 村里人口 | 2021 年 9 月，接口 ODRP014 | 77132 |
| D4 | 村里所得中位数 | 110 年度（2021 年） | 103066 |
| D6 | 村里级得票 | 2026 县市长、2024 总统 | [中选会选举资料库](https://db.cec.gov.tw/) |

### 与规格不同的地方

- **D1、D2 不是官方原档。** 官方文件只放在 www.tgos.tw 和 www.land.moi.gov.tw，这两个网站拒绝云端机器连接。
- **统计时点是 2021 年。** 人口和所得要与村界版本对齐，而能自动下载的村界是 2021-09 版。
- **GLO-30 是地表模型**，含树冠和建筑，森林和市区的海拔会比官方 DEM 略高，靠近分类门槛的格子可能被归到高一级。

### 换成官方最新数据

1. 从 [130549](https://data.gov.tw/dataset/130549) 或 [7438](https://data.gov.tw/dataset/7438) 下载村里界 SHP，解压到 `raw/D1_village_boundary/`
2. 从 [7507](https://data.gov.tw/dataset/7507) 下载 100 m DEM，把栅格档（.tif / .grd / .asc）放进 `raw/D2_dem100/`；没覆盖到的格子继续用 GLO-30
3. `python -I pipeline/fetch.py --pop 11410 --income 112`，年月与村界版本对齐
4. 在 `checks/verify.py` 的 `OFFICIAL` 补上该月的官方总人口

官方 SHP 和官方 DEM 这两条读取路径是按格式说明写的，还没有用真实文件测过。

## 处理规则

- **海岸**：格心在陆地上、或陆地占比 ≥ 50% 才保留；舍弃的碎片并入最近的格子，总量不变。小岛至少保留一格（陆地 ≥ 2%）
- **范围**：不含东沙、南沙、钓鱼台
- **村界缺口**：简化版村界缺 40 个里。其中 23 个放回它们留下的缺口，17 个太小的（占人口 0.10%）在同乡镇内分摊
- **城市**：人口最多的 200 格里，至少两格相连的才标为城市

## 已知限制

- 每格只归到占地最大的一个乡镇市区（四个不足一格的小区例外，见「按区显示」）
- 人口按面积平均分摊，山区大村的人口会被摊到无人的高山上（TODO：按海拔或土地利用修正）
- 所得是「每个纳税单位（户）综合所得总额」的村里中位数，再按人口加权平均，不是格子内真正的中位数；不申报的人不在内

## 按区显示

- `pipeline/09_districts.py` 输出 `web/data/districts.json`：368 个乡镇市区、22 个县市的人口、面积、所得、得票。直接加总官方资料，不经过格子分摊
- 乡镇所得是官方的每户申报所得中位数。县市和全台没有同口径的官方中位数，用各乡镇中位数按纳税单位数加权平均。申报所得反映居民收入，不代表当地产值
- 每个乡镇至少有一格：台中市中区、高雄市新兴、前金、盐埕区不足一格，拿走自己占地最多的那一格，所以画得比实际大

## 历史事件

`web/data/events.json` 是人工整理的，不由 `build.py` 生成，直接编辑即可。每条要有出处；说法不一的写在 `disputed`；没有查到精确坐标的地点标 `approx`。`verify.py` 会检查坐标是否落在写明的乡镇里。「坐火车看时间线」按年份顺序把每件事的第一个地点（`places[0]`）连成铁轨，只表示先后，不代表因果，也不是真实铁路。

页面上方的「当时的时代与执政者」取自同一文件的 `periods` 和 `rulers`，按每件事的 `at` 日期查。执政党指总统（或台湾当地首长）所属政党，不是立法院多数党。

内容主要依据中文维基百科，适合导览，不适合当学术引用。

## 地图标志

分成三层，互不影响：

- **清单** `web/data/landmarks.json`：80 个地点，人工整理，分七类。`art` 指定用哪张图，`tier` 决定缩放到多大才出现（1 最先），`approx` 表示大致位置。坐标主要取自中文维基百科。
- **插画** `web/art/*.svg`：45 张，35 张一地一图，10 张同类共用。换图只需替换同名文件（方形、透明底）。现有的由 `python -I pipeline/draw_art.py` 画出；重跑会覆盖同名文件。
- **摆放** `web/index.html` 的 `badgeLayer()`：每个地标固定在坐标所在的格子正中，尺寸按公里算，随地图缩放；同一格有多个时在格内分位置摆。缩小时格子太小，改用最小显示尺寸，并只放重点的。

### 格子画面

「地形」图层放大到 9.5 级以上，每格按 `hexes.json` 的地形、海拔、人口选一张画面（`sceneOf()`）：市区（>40,000 人）、市镇（>15,000）、近郊（>6,000）、村落（平原 >1,500、丘陵 >1,000）、农田、阔叶林、针叶林山地、高山（≥2,600 m）。画面是示意，不是实际土地利用。图在 `web/art/cell/`，由 `python -I pipeline/draw_cells.py` 画出。

`verify.py` 会检查地点是否落在写明的乡镇、插画是否齐全。

## 选举图层

- 村里得票按面积分摊到格子（`pipeline/08_election.py`），输出 `web/data/elections.json`。每位候选人的格子加总都与中选会县市合计核对过
- 颜色是该格得票最高者的政党，越暗表示差距越小。县市长选举只比较该格所属县市的候选人
- 几个村合并开票的（连江、金门等）按村名拆开，按人口分。村界版本之后新设的里（2026 年 83 个，2024 年 40 个）在同乡镇内分摊，这些地方只有乡镇级的准确度
- **云林县、花莲县是验票前的票数**：中选会 2026-12-18 公告了更正值，但选举资料库尚未更新。当选人不变，更正值写在页面提示里。资料库更新后重新下载、重建，并删掉 `08_election.py` 里对应的 `notes`

再加一场选举：在 `fetch.py` 的 `ELECTIONS` 填主题代码（见 `https://db.cec.gov.tw/static/elections/list/ELC_C1.json` 等清单），在 `08_election.py` 的 `META` 加说明。

对照表 `pipeline/out/hex_vill_weights.parquet`（`h3, VILLCODE, area_m2, vill_share, hex_share`）由 `build.py` 生成，不进 git。代码第 9 位是 `G` 的是补上的缺口地块。

## 授权

政府资料依[政府資料開放授權條款第 1 版](https://data.gov.tw/license)使用。GLO-30：© DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; all rights reserved。周边陆地轮廓来自 Natural Earth（公有领域）。`web/vendor/` 内各库的授权见同目录 LICENSE 文件。
