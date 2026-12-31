# 把分镜变成 MP4

脚本 `scripts/render.py` 做本地渲染。使用 Python 3.10 以上、Pillow、NumPy、带 libx264 的 FFmpeg，以及一套覆盖片中文字的本机字体。以下命令在技能目录演示。实际制作时请把输出和素材放进用户的项目，不要改写技能目录。Python 命令按用户的环境调整，优先用已有环境或项目专用虚拟环境。

```sh
python -m pip install -r scripts/requirements.txt
python scripts/render.py --demo --out shots.jpg
python scripts/render.py --demo --out preview.mp4 --size 540
```

## 自己的故事

在项目里新建 `story.json`。下面的歌名和文件名是虚构示例，换成用户提供的内容再渲染。所有素材使用相对于 JSON 文件的路径。路径不得越过该文件夹。只放要使用的材料。

```json
{
  "label": "SIDE A",
  "covers": {
    "tide": {"file":"report.jpg", "crop":[0.10, 0.20, 0.50, 0.40]},
    "tide2": {"file":"sleeve.png"}
  },
  "music": "music.wav",
  "ambience": "waves.wav",
  "lead": 0.8,
  "shots":[
    {"scene":"night", "title":"一班夜车", "caption":"01.08", "seconds":2.5},
    {"scene":"record", "title":"沿岸灯火", "cover":"tide", "seconds":2},
    {"scene":"wall", "title":"唱片架", "covers":["tide","tide2"], "seconds":2},
    {"scene":"dawn", "title":"海面亮了", "seconds":3.5}
  ]
}
```

`shots` 必填，按顺序播放。每镜须指定场景、显示标题与秒数。可省略顶部小字 `label`、单镜小字 `caption`、封面、两个音频字段和提前时间。只使用素材能证实的文字。片名过长时，保留有辨识度的短标题，其余移到小字或下一镜，别把所有内容挤在唱片上方。

| scene | 可见画面 | 用法 |
| --- | --- | --- |
| night / dawn | 月下列车与日出列车 | 首尾呼应，也可用一段自制片头或结尾替换 |
| record | 唱片纹路和圆形标签 | `cover` 对应一张封面的键 |
| wall | 沿弧线排列的封面 | `covers` 列出键，按顺序循环铺放 |
| clock | 黄铜表盘和走动的指针 | 陪伴时长或具体的一刻 |
| bands | 弧形色带 | 曲风和变化，装饰动效不代表实测频谱 |
| hills | 山坡、草和飞鸟 | 关键词或留白 |

`crop` 为左、上、右、下四个相对坐标，范围 0 到 1。先按正常观看方向取图，把四条边的像素位置分别除以宽、高、宽、高。脚本会在选区内居中取正方形。小图优先找同一张封面的较大出处。不给封面时会显示几何图案，勿将其描述为真实专辑。

`music` 是从零秒开始铺满全片的底轨，可以是整段配乐，也可以是录好的海浪、风声等。`ambience` 是一条环境声，在片尾最后一镜之前 `lead` 秒进入，默认 0.8 秒。支持 WAV、FLAC、MP3、M4A、AAC、AIFF、OGG、Opus。短于时间线的音轨会补静音，长于时间线的会截短，脚本在片尾淡出。若音乐需要变速、分段或跨作品过渡，先剪好再传入。两者都省略就输出无声视频。不要把无声预览当成用户要求的有声成片。

用 `ffmpeg -hide_banner -i waves.wav -af volumedetect -f null -` 查看原素材的平均响度和峰值，实际听一遍再定。两路都很轻时，可在 JSON 顶层给定 `"music_db": 4, "ambience_db": -3`。这里的数值分别表示相对每路原始录音的增益，0 表示原音量，范围为 −60 至 +24 dB。省略时会把环境声放得比底轨轻。增益过大会触发限幅，忽大忽小请先检查两路音量。

## 先检查，再导出

下面以十秒分镜为例。在用户的项目中调用脚本，把命令里的脚本路径换成安装目录下的实际文件。建议先输出 JPG 检查分镜。每次导出使用新名字。

```sh
python scripts/render.py --story story.json --out board.jpg --portrait
python scripts/render.py --story story.json --start 6 --duration 4 --size 540 --out ending.mp4
python scripts/render.py --story story.json --size 1080 --fps 30 --out film-v1.mp4
python scripts/render.py --story story.json --size 1080 --fps 30 --portrait --out film-v1-vertical.mp4
ffprobe -v error -show_entries stream=codec_type,width,height,r_frame_rate,duration -of json film-v1.mp4
```

- `--size` 指短边像素，默认 720。使用 360、540、720 或 1080 时正好是 16∶9 或 9∶16。JPG 是分镜总览，分辨率固定。
- `--font` 接受本机 TTF、TTC 或 OTF 文件。若没有中文字库或字形缺失，指定可用字体再试。不要把本机字体打包进公用工程。
- 画面默认以 24 fps 按累计秒数取整。验片时让文字留足阅读时间。头尾截取的是整片中的相同位置，不会重新触发环境声。
- 片中需要实景、人物或特殊动作时，保留用户选定的切点，结合合适的制作工具继续完成。当前脚本只内置上表的场景。

## 改成自己的物件

例如，用户随记里的东西是一把伞。可以先在项目里复制 `scripts`，在副本的 `scenes.py` 里新增 `umbrella`。把它加入 `SCENES` 及 `Frame.__init__` 的背景方法表，为它画一张背景。调用 `self.disk(d,颜色)` 画出伞面，按 `self.xy(角度,缩进)` 取得伞骨的位置。每帧让雨点运动时只改 `Frame.draw(t)` 中这个场景的分支。这里的 `t` 是镜头进度，范围在 0 和 1 之间。用相同进度测试横竖构图。连同改动后的脚本一起交付，避免以后只用原版脚本重建时丢失伞面。
