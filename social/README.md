# social：fayespark 的分发素材

把 fayespark.com 发到小红书、X 等平台的帖子草稿和配图。分发计划见 Linear PEG-2095。

注意：`faye_blog/` 整个目录合并后会同步到公开仓库 SimsFaye/fayespark，这里的草稿和图片也会公开。不要放没打算公开的照片、原图或行程信息。网站构建只读 `src/` 和 `public/`，这个目录不会出现在网站上。

## 结构

一篇帖子一个目录，命名沿用 ppmedia 的规则：`[done_]YYYYMMDD_主题/`，发布后给目录加 `done_` 前缀。

```
social/
└── 20261222_像素客厅开篇/
    ├── post.md      # 各平台文案 + frontmatter
    └── assets/      # 这篇用到的图，按发布顺序编号
```

录屏视频比较大，原始文件留在本地，不进仓库；只提交剪好的成品（尽量控制在 10 MB 以内）。

## 截图方法

截图来自线上网站，参数和页面一致：

- `?scale=2` 截全景，`?scale=4` 截局部，都是整数倍，像素不会糊。
- `?time=day|dusk|night`、`?weather=clear|rain|snow` 切换时间和天气。
- 小红书用 3:4 竖图（这里是 1500×2000 或 1200×1600），截之前隐藏右上角的声音按钮和底部提示文字。
- `?faye=stand|read|warm|sleep|away` 固定小人的动作。

## 录动图

`20261227_小人入住` 的 GIF 和视频是用 playwright-core 驱动本机 Chrome 打开线上网站逐帧截图，再用 ffmpeg 合成的：

- 用 `page.clock` 接管页面时钟，每 50 毫秒推进一次，同时把 `document.getAnimations()` 全部暂停并设到同一时刻，这样雨、火和小人的帧都对得上，不会因为截图慢而跳帧。
- 录的长度取动作的一个完整循环（帧数 × 帧时长，见 `public/room/manifest.json`），GIF 首尾能接上。
- GIF 用 `?scale=2` 截，裁成 736×720 的方形；视频用 `?scale=3` 截，裁成 1104×1080。都是整数倍，像素不会糊。
- GIF 调色板用 `paletteuse=dither=none`，和抖动版看不出差别，文件更小。
- 烟花是随机发射的。`20270101_新年烟花` 录的时候用 `addInitScript` 把 `Math.random` 换成固定种子（mulberry32，种子 1），每次录出来一样；参数是 `?time=night&weather=clear&faye=read&season=winter,newyear&scale=3`，时钟每帧推进 1000/30 毫秒，出 30 fps。烟花原速在视频里显得太快，所以又包了一层 `requestAnimationFrame`，把传给回调的时间戳按 0.2 倍缩放（在 `page.clock.install` 之后注入，否则会被假时钟覆盖）。只有烟花用这个时间戳，小人、烛光这些不受影响，烟花每秒走的步数从约 22 降到约 6。
- 视频的声音是网站自己的合成代码离线渲染的：用 esbuild 把 `RoomSound`（八音盒华尔兹）和 `ambience.ts` 的 `fire` 打包，在 Chrome 里交给 `OfflineAudioContext` 渲染出 WAV，音量配比和网站一致（音量 0.6）。再整体拉到 −16 LUFS，首尾淡入淡出，混进 MP4。
