# 运行和交付

## 工程与环境

用单个目标目录创建通用工程，如 `python "<skill>/scripts/new_project.py" work/film`。进入新工程目录后再执行下列命令。命令行给出的音视频和输出路径按调用时的目录解析。程序自行寻找工程内的资源。使用项目自己的 Python 环境也可以。

```powershell
python render.py check
```

本地验证组合为 Windows、Python 3.11、OpenGL 4.3、FFmpeg / ffprobe 和 libx264。缺包时在工程里补齐。若已装 NumPy、SciPy、Pillow，只差 GL，第一行就够了。依赖完整时无需安装。

```powershell
python -m pip install --target .deps moderngl==5.13.0 glcontext==3.2.0
# 若所有依赖都缺，改为在新工程执行下面这一行
python -m pip install --target .deps -r requirements.txt
```

- 项目优先加载本地 `.deps`。不要将前一个工作目录、音轨或个人路径写进新项目。交付源码时只打包代码、必要数据、配置和依赖清单。
- `typeface.py` 优先用 Noto Serif SC，找不到会尝试宋体。必要时在当前进程设置 `$env:WIRE_FONT` 为支持中文的字体文件。看预览排除方框、标点缺失、标题超宽和字重问题。字体文件不随模板分发。
- `check` 测试 GL 上下文，预览才编译实际着色器。上下文失败时检查当前会话是否能使用本机显卡。若显存不足可先将通用工程的 `SAMPLES_PER_AXIS` 或旧工程的 `S` 从 2 降为 1，检查网格线宽、锐度及锯齿。若调整后质量不达标，要说明原因。

## 帧与音轨

```powershell
python render.py preview 0.3 2.1 4.4 --out proof-a
python render.py preview 2.1 --clean --out proof-b
python render.py movie --clean --out cut-a
python render.py movie --fps 60 --duration 12 --out cut-b
python render.py movie --audio music.wav --audio-start 2.5 --clean --out cut-c
python render.py compare reference.mp4 cut-c/final.mp4 compare.mp4 --start 2.5 --fps 30
python render.py audit cut-c/final.mp4 cut-c/clean.mp4 compare.mp4
python review.py cut-c/final.mp4 --out review-a
```

- 输出使用新路径，保留之前的结果。无明确时间时预览取 shot.SAMPLES，时间范围为零到 SECONDS，不含末端。实际最后一帧在 `SECONDS - SECONDS / 总帧数`。
- movie 默认无声。指定音源后读第一条音轨，偏移以秒为单位，末尾短淡出，过短时补静音。仅使用当前任务适用的音源。需要精准节拍、旁白、混音时先做好音轨，再对齐视觉事件。`--clean` 额外生成无叠字的静音版，保留模型自带文字与画面内的动效。
- `--duration` 将整条视觉时间线等比映射到新时长，音频不会随之变速。输出帧数必须是整数。若要截取一段或重新编排，调整采样时间和动作。修改 shot.SECONDS 时同时审查相机插值的末端及着色器内的时间区间。
- compare 左边放原片指定起点，右边放成片，按相同秒数对齐，音轨只取成片。默认 30 fps，等比缩放并补边。比较精度须与帧率相称。原片比目标短时先确定重合区间。
- `audit` 检查编码、时长和解码。用 `review.py` 生成概览与邻帧图后还要实际查看，见[验片](review.md)。

## 可选的旧工程兼容方式

仅在有意复用时用 `python "<skill>/scripts/new_project.py" ridge work/adapt`，把 ridge 换成 basin 或 radial 可复制另两套旧工程。这些工程自带具体内容，不使用通用绘制接口。见[案例索引](scenes.md)。

首次运行 basin 会生成 height.npy。scene.py 或 mountains.py 更新会触发重建。导入真实数据时同时改生成器或缓存加载逻辑，避免被示例地形覆盖。

ridge 与 basin 使用 1248 × 720 的逻辑构图，radial 用 1200 × 720。原生输出为逻辑尺寸的两倍，S 是额外的几何超采样倍数。OpenGL 读回需要一次垂直翻转，渲染脚本已处理。字幕按左上原点排，模型投影后再落到字幕像素。

相同比例的小尺寸可在编码后用 Lanczos 缩放。改为竖屏或其他宽高比时，在新工程同步调整 W/H、GLSL 投影半幅和线宽尺度、相机轨迹、叠字逻辑像素、云海纹理比例和安全区。重新取景并验证字幕与主体，不要横向压扁或直接拉伸。
