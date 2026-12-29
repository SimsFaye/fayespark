# pixel：客厅像素素材生成

方案见 [../docs/living-room-prd.md](../docs/living-room-prd.md)。只用 Python 3 标准库，唯一的例外是处理照片的 `photos.py`（要 Pillow）。

```bash
python3 pixel/build.py                     # 生成全部素材 + manifest，并拼样板图
python3 pixel/build.py armchair --preview  # 只生成沙发，额外输出 6× 预览
```

- 素材输出到 `public/room/sprites/`，位置和尺寸写进 `public/room/manifest.json`，这两样提交进仓库。
- 样板图（`sample_{1,2,3}x.png`）和预览图输出到 `pixel/out/`，不进仓库。
- 网页预览：`pnpm dev` 后打开首页 `/`。网址参数 `?scale=1|2|3`、`?time=day|dusk|night`、`?weather=clear|rain|snow` 可以临时指定倍数、时间和天气。

## 结构

| 文件 | 内容 |
|---|---|
| `lib/palette.py` | 全局色板，所有颜色从这里取 |
| `lib/iso.py` | 世界坐标和屏幕坐标换算（2:1 等距） |
| `lib/shape.py` | 三维距离场形状、确定性噪声 |
| `lib/shade.py` | 主光方向、受光强度、Bayer 抖动、羊羔绒纹理 |
| `lib/render.py` | 渲染器：逐像素求交、着色、描边、地面投影 |
| `lib/sprite.py` | 输出单位：图层、动画帧、变体，以及逐像素绘制（火焰、窗外） |
| `lib/png.py` | RGBA 图像、PNG 读写 |
| `lib/scene.py` | 程序生成的小风景（照片墙的样例照片、填充照片、明信片） |
| `sprites/*.py` | 一个脚本一件东西，顶部是可调参数，`build()` 返回一层或几层 `Sprite` |
| `photos.py` | 照片墙原图 → 96×96 像素版（Pillow） |
| `photos/` | `photos.py` 的输出，提交进仓库 |
| `build.py` | sprite 列表、在房间里的位置（`LAYOUT`）、manifest 和样板图；顺手删掉不再用到的旧 PNG |

## 约定

- 世界坐标：原点在里侧墙角地面，x 沿右墙往前，y 沿左墙往前，z 向上。约 58 单位 = 1 米。
- 屏幕坐标：`u = x - y`，`v = (x + y) / 2 - z`，1 单位 = 1 逻辑像素。
- 物件落地点必须是整数且 `x + y` 为偶数，否则投影落在半像素上，2:1 台阶会错位（`build.py` 会检查）。
- 前后遮挡按落地点的 `x + y` 排序，build.py 换算成 manifest 里的 `z`。图层从下到上：floor、wall、rug、shadow、object、emissive。emissive 是自发光的灯笼，放在前端明暗叠加层上面，夜里不被压暗。
- 贴在墙上的平面东西（照片、明信片）先画成墙面贴图 `{(y 格, z 格): 颜色}`，再用 `lib/sprite.py` 的 `on_left_wall` 变形到屏幕上。观众看左墙时 y 越大越靠左。
- 不用 `random` 全局状态；噪声用坐标哈希，同一份代码每次输出的 PNG 逐字节相同。

## 新增一件家具

1. 在 `sprites/` 下新建脚本，参考 `armchair.py`：用 `lib.shape` 的形状组合零件，每个零件给一个 material 决定色阶。
2. 在 `build.py` 的 `LAYOUT` 里登记名字和落地点。
3. `python3 pixel/build.py <name> --preview` 看 6× 预览，调参数直到满意，再跑一次全量生成。

## 照片墙

`sprites/photowall.py` 输出照片墙的全部图层，样子参考 `~/Desktop/fayespark_idea/life_is_strange.jpg`：一大片微歪的拍立得，暖黄纸灯笼串灯从上面垂下来，电线垂到地上的插座。

**换成自己的照片**（原图不进仓库）：

```bash
pip install pillow
mkdir -p pixel/input/photos            # 把 8 到 12 张照片放进来，已 gitignore
python3 pixel/photos.py                # 输出 pixel/photos/<id>.png（96×96，已映射到色板）
python3 pixel/build.py photowall       # 重新排照片墙
```

- `pixel/photos/` 里一有照片，样例照片（`sample-*`）就不再出现。id 是文件名转成小写加连字符；文件名里加 `@top` / `@bottom` / `@left` / `@right` 可以让裁剪偏一点。
- 照片说明、日期、是否公开原图写在 `src/data/room/photos.ts`，按 id 对应。公开原图的照片自己把原图放到 `public/` 下，填 `original` 路径。
- 删照片：删掉原图后跑 `python3 pixel/photos.py --clean`，再跑 `build.py photowall`。
- 墙上只有能点开的照片用真照片，其余填充用的小照片是 `lib/scene.py` 生成的小风景，让墙看起来是满的。

**纪念品明信片**写在 `src/data/room/souvenirs.json`（Python 和前端共用）：

```json
[{ "id": "kyoto-2027", "date": "2027-01-05", "title": "Kyoto in winter", "note": "Brought back from a trip.", "scene": "snow", "seed": 3 }]
```

`scene` 是 `lib/scene.py` 的 `KINDS` 之一。改完跑 `build.py photowall`。明信片在 `date` 当天之前不会显示。

## 书架和唱机

`sprites/bookshelf.py` 输出矮书架（含书和地面投影）和唱机。唱机是一张 sprite sheet：第 0 帧停着，后面几帧是唱片在转，前端点击后才播放。

**书单**写在 `src/data/room/books.json`（Python 和前端共用）：

```json
[{ "title": "A Book", "author": "Someone", "color": "SAGE", "note": "Why I keep it.", "link": "https://..." }]
```

`color` 是 `bookshelf.py` 里 `SPINE_RAMPS` 之一。改完跑 `python3 pixel/build.py bookshelf`。上层放不下时脚本会报错。

曲目写在 `src/data/room/music.ts`，音乐文件放 `public/room/audio/`；没有曲目时唱机放浏览器合成的八音盒曲子。

## 饮料推车

`sprites/cart.py` 输出推车（含地面投影）和每种饮料一张冲泡动画 `brew_<id>`（8 帧：空杯、倒进去、满了）。`sprites/cups.py` 输出茶几上的那杯 `cup_<id>`，落地点和茶几相同。两种都平时隐藏，由前端按访客选的饮料显示。

- 四种饮料的杯子、液体颜色、从推车上哪样东西倒出来、是不是热的，都写在 `cart.py` 的 `DRINKS` 和 `CUPS`。
- 菜单文字写在 `src/data/room/drinks.ts`，id 和 `DRINKS` 对应；`DRINKS` 里没有的饮料不会出现在菜单里。
- 茶几上那杯的热气和柠檬水的气泡是前端粒子，位置来自 manifest 里 `cup_<id>` 的 `points`（`top` 液面中心，`bottom` 液体底部）。

## 冬季被炉

`sprites/kotatsu.py` 输出冬季的被炉（红被子、奶油雪花、墨绿条纹下摆）和桌面上的笔记本、便签、每种饮料一杯，落地点和茶几相同，全部挂 `season: winter`。茶几、它上面的笔记本、便签和杯子挂 `seasonOff: winter`，前端在冬季藏起来。笔记本、笔、便签的零件来自 `table.py` 的 `notebook_part` / `pen_part` / `away_part`，杯子来自 `cups.py` 的 `cups()`，换个桌面高度复用。`python3 pixel/build.py --season winter` 出冬季样板图。

## 小人

`sprites/faye.py` 按 `ACTIONS` 给每个动作输出一张 sprite sheet（`faye_<动作>.png`），站着的动作再带一张脚下的投影。每张都有自己的落地点（`Sprite.pos`，不用 `LAYOUT` 里 `faye` 那一项），manifest 里带 `faye: <动作>`，前端同一时间只显示一个。身体、头发、脸都是 `lib/figure.py` 的二维形状（椭圆、胶囊、多边形），自带法线，按右上方来光上色、抖动、描边；眼睛、嘴、腮红、发夹、Zzz 和裙子上的图案是文件里手画的字符格子。

| 动作 | 位置 | 帧 |
|---|---|---|
| `stand` 站着眨眼 | 沙发前面 (60, 128) | 20 × 150 ms |
| `warm` 烤火搓手 | 壁炉前 (76, 44) | 16 × 150 ms |
| `read` 看书，偶尔翻页 | 沙发 (32, 90) | 24 × 250 ms |
| `sleep` 盖毯子睡觉，冒 Zzz | 沙发 (32, 90) | 8 × 500 ms |

- 坐进沙发的动作和沙发同一个落地点，z 排在沙发和扶手上的毛毯（`armchair_blanket`，单独一层）之间。靠近观众的扶手要挡住她：`faye.py` 拿 `armchair.scene()` 的零件名，把落在 `arm_left` / `roll_left` 上的像素挖掉。
- 睡觉时毯子盖在她身上，前端把扶手上那层毛毯藏起来；出门时衣帽架上的围巾和包（`coatrack.py` 的 `coatrack_things`）也藏起来。两者都是 manifest 里的 `hideWhen: <状态>`。
- 不在家时茶几的笔记本上贴一张便签（`table.py` 的 `away_note`，`faye: away`），点开显示 `status.ts` 里的字。
- 发型、刘海、马尾、眼睛的形状都是文件顶部的常量（`BANGS`、`TAIL`、`EYES` 等）。
- `python3 pixel/faye_styles.py` 把每个动作里不重复的帧放大输出到 `pixel/out/faye_styles.png`。
- `python3 pixel/build.py --faye sleep` 让样板图里的小人做指定动作（默认 `read`，`away` 是不在家）。
