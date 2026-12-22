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
