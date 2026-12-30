# 台湾 Civ 地图

主轴是**选举和台湾民主**。年龄、所得、票仓、投票率、历史事件都是用来解释选举的，不要让它们抢过主轴。

## 开工前

先同步 `main`（可能有别的会话已经推了新提交）：`git fetch origin && git merge --ff-only origin/main`。分支有自己的提交、不能快进时，用一般合并，不要强推。

## 目录

- `pipeline/`：Python，把原始数据做成 `web/packs/taiwan/data/*.json`，也画徽章和插画
- `web/index.html`：外壳；`web/packs/taiwan/`：台湾的全部内容（`pack.js`、样式、数据、插画）
- `web/packs/punish/`：第二个内容包「惩罚的谱系」（推演），见 `docs/punish.md`；不要为它改动台湾这边的主轴
- `web/engine/`：和内容无关的引擎。两个包都用得到的才放进来，不能出现台湾专用的字眼；改了它，两个包都要检查
- `checks/`：检查脚本；`docs/`：架构、数据、选举、事件、推演说明

前端是没有构建步骤的 JavaScript 模块，管线是 Python；不为换语言重写。

`events.json`、`landmarks.json` 是人工整理的，直接编辑；其余数据和 `art/` 里的图都由脚本生成，要改就改脚本再重跑。

## 画零件

地图上的任何符号，动手前先读 `PARTS.md`：四条规则、哪些视觉变量已占用、哪些画法试过又放弃。没登记的零件不能上地图；改了零件要同步更新那张表。国民党蓝在左，民进党绿在右；蓝、绿只用来表示这两党。

## 重建和检查

```bash
python -I pipeline/fetch.py && python -I pipeline/build.py   # 重建数据，改了 pipeline/ 才需要
python -I checks/verify.py       # 改了数据
node checks/engine_test.mjs      # 改了 web/engine/，部署前也会自动跑
node checks/ui_test.mjs          # 改了 web/ 的任何东西
```

改完界面，除了脚本通过，还要打开 `pipeline/out/shots/` 里的截图亲眼看，电脑和手机都要看。改了数字的算法，要另写一遍算法核对，不能只看画面。

`web/` 的改动推到 `main` 就会自动上线。
