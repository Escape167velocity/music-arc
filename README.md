# Music Arc · 听歌弧度

把年度听歌报告和几句随记，做成一部有自己故事的弧度短片。一个给 Codex 用的 Skill，附带可独立运行的本地渲染脚本。

![示例短片。列车驶过月下的桥，唱片、封面墙、表盘、色带和草坡在同一高度接过桥的轮廓，晨光里列车再次经过。](preview/loop.webp)

[下载技能 ZIP](https://github.com/Escape167velocity/music-arc/releases/download/v1.0.0/music-arc.zip)　·　[看 15 秒横屏 MP4](https://github.com/Escape167velocity/music-arc/releases/download/v1.0.0/landscape.mp4)　·　[看竖屏 MP4](https://github.com/Escape167velocity/music-arc/releases/download/v1.0.0/portrait.mp4)　·　[查看七个分镜](preview/contact.jpg)

演示片《潮汐来信》使用虚构听歌数据和代码绘制的几何封套。两个演示视频都没有声音。读者可以换成自己的素材，加入有权使用的录音。

## 在 Codex 里做自己的版本

**先建文件夹。** 把报告按顺序截图，保留歌名、统计和专辑页。头像、分享码和通知栏可以先遮掉。在旁边放一个文本文件，写一首歌、一件事和你想留下的声音。两句话就够。想参考的文风和准备入镜的故事请分开标明。

**安装一次。** 用 Codex 打开工作目录，发送这段话。

> 请使用 $skill-installer 从 https://github.com/Escape167velocity/music-arc 安装 skills/music-arc。安装前先看一遍技能说明和脚本，告诉我还缺什么本地依赖。不要把我的报告上传到 GitHub。

也可以下载上面的 ZIP，解压后把完整的 `music-arc` 文件夹放进项目的 `.agents/skills/`，确认 `.agents/skills/music-arc/SKILL.md` 存在。如果已有同名目录，请先核对版本。安装后若未识别，可以重新启动 Codex，并参考 [Codex 技能说明](https://developers.openai.com/codex/skills/)。

**开始制作。** 把这段话发给 Codex，写上你自己的要求。

> 用 $music-arc 读这个文件夹里的报告和随记。先把日期、歌名和数字的来源列出来，别替我编经历。挑一件和我有关的东西，片头出现一次，片尾让它有一点变化。先给我一张分镜图，再用我的封面做一段竖屏小样。没有可用音频就先留白。把文件保存在这里，保留旧版本。

**对着小样改。** 比起一次写完所有参数，选一个具体的位置，把你看到或听到的感觉告诉它。

- 画面接不上时，可以说「把这四格各放半秒。盯着弧顶看，换到第二格时是不是往下掉了一点？」
- 结尾生硬时，可以说「片尾十秒导出两份，另一份让下一场的声音先到。音量调齐，我想对着听一遍。」
- 字太抢眼时，可以说「让字跟着唱片边缘走，用背景里已经有的颜色。先截两张图给我选。」

## 也可以直接试脚本

本地需要 Python 3.10 或以上、Pillow、NumPy、支持 libx264 的 FFmpeg，以及能显示中文的字体。以下命令在解压出的 `music-arc` 技能文件夹运行。若下载的是整个仓库，先进入 `skills/music-arc`。建议用自己的虚拟环境。

```sh
python -m pip install -r scripts/requirements.txt
python scripts/render.py --demo --out storyboard.jpg
python scripts/render.py --demo --out first.mp4
python scripts/render.py --demo --portrait --out vertical.mp4
```

内置七种场景，支持唱片裁切、沿弧线排封面、计时、横竖屏重排、片尾环境声提前进入和片段导出。默认拒绝覆盖旧文件。脚本只读取分镜里指定的本地素材，不联网。报告识别与选材交给 Codex 或制作者。只运行脚本时，需要自己准备 JSON 分镜。使用在线模型之前请自行检查准备分享的内容。

[填写自己的分镜和音轨](skills/music-arc/references/render.md) · [示例 JSON](skills/music-arc/assets/example.json) · [技能说明](skills/music-arc/SKILL.md)

## 制作参考

把四张图的弧顶放在同一高度，再逐张换掉材质。先对齐轮廓，最后再调字和声音。以下是构思时参考的公开案例。

- [zahT3/china](https://github.com/zahT3/china) · 弧顶对齐与匹配剪辑
- [Kevin-730325/Opus5.5-Promo-skill](https://github.com/Kevin-730325/Opus5.5-Promo-skill) · 片头和片尾的照应
- [luvio-arlan/hometown-arc-film](https://github.com/luvio-arlan/hometown-arc-film) · 让一件具体物品带出记忆

示例不包含任何人的年度报告、原始曲库、第三方字体或登录信息。请按你自己的素材使用范围决定如何分享成片。
