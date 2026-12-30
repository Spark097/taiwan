# 台湾 Civ 地图

以选举和台湾民主为主轴的地图：台湾（本岛、澎湖、金门、马祖）铺满 8,050 个六边形，可看 1994 年以来的总统、县市长、立委选举和公投，按乡镇市区、县市或格子上色；年龄、所得、票仓等因素用小图标叠在选举图上，88 件历史事件落在发生的格子里。

线上版：https://spark097.github.io/taiwan/

同一套引擎还有第二个内容包「惩罚的谱系」：在欧洲与地中海上推演尼采所说的惩罚的四种意义，见 https://spark097.github.io/taiwan/?pack=punish 。

## 使用

只想看，不需要安装任何东西：

```bash
python -m http.server -d web    # 打开 http://localhost:8000
```

重建数据和检查：

```bash
pip install -r requirements.txt
python -I pipeline/fetch.py     # 下载原始数据到 raw/（约 230 MB，约 30 秒）
python -I pipeline/build.py     # 重建 web/packs/taiwan/data/ 下的资料（约 20 秒）
python -I pipeline/europe.py    # 重建 web/packs/punish/data/（不需要台湾的原始数据）
python -I checks/verify.py      # 数据检查（要先下载原始数据）
node checks/engine_test.mjs     # 引擎检查（不需要原始数据，部署前自动跑）
node checks/ui_test.mjs         # 界面检查：开浏览器走一遍并截图（要有 Playwright，约 1 分多钟）
```

`web/` 是纯静态目录，前端库已放在 `web/vendor/`，没有构建步骤，运行时不依赖外部服务。`web/` 有改动并推到 `main` 后，由 `.github/workflows/pages.yml` 自动部署到 GitHub Pages（仓库 Settings → Pages 的 Source 须选 GitHub Actions）。

## 文档

| 文件 | 内容 |
|---|---|
| [PARTS.md](PARTS.md) | 零件库：地图上每一种符号的规则、状态、对应代码。画新零件前先读 |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | 架构：目录、数据怎么进来、图层怎么叠 |
| [docs/data.md](docs/data.md) | 数据来源、处理规则、已知限制、怎么换成官方最新数据 |
| [docs/elections.md](docs/elections.md) | 得票、公投、投票率、年龄，以及区标识的算法和门槛 |
| [docs/events.md](docs/events.md) | 历史事件、人物支线、地图标志 |
| [docs/punish.md](docs/punish.md) | 第二个内容包「惩罚的谱系」：规则、设定、怎么看 |
| [docs/spec-phase1.md](docs/spec-phase1.md) | 第一阶段的原始规格，只留作记录 |

## 授权

政府资料依[政府資料開放授權條款第 1 版](https://data.gov.tw/license)使用。GLO-30：© DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; all rights reserved。周边陆地轮廓来自 Natural Earth（公有领域）。`web/vendor/` 内各库的授权见同目录 LICENSE 文件。
