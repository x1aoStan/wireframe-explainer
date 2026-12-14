# 通用绘制工程

适合程序建模、实体遮挡、参数曲面与路径动画。需要复杂形变、体积、真实材质或既有模型工作流时，可以自行扩展或换引擎。工具只解决绘制问题，构图和题材另行决定。

在工作目录执行 `python "<skill>/scripts/new_project.py" work/film`，随后进入新目录。环境安装、影片导出见[运行说明](render.md)。默认预览显示坐标轴和校准平面，用于确认投影、遮挡和线条正常。创作时替换 `scene.py` 里的校准内容，`shot.py` 决定输出尺寸、帧率、总秒数、预览时间、背景与辉光。

## 两个必要函数

- `build()` 一次性返回名称到 `drawing.Layer` 的字典。用任意单位在局部空间建模，右手系，Y 向上。一起运动的点、线、面放在同一层。几何创建后上传显卡，播放中修改顶点数组不会生效。
- `direct(t, layers)` 在每一帧直接设定各层状态，返回 `Camera(eye, target, fov=38, up=(0,1,0), near=.05, far=1000)`。`t` 为秒，`fov` 是垂直视场角度数。适当收紧远近裁面有助于减少深度闪烁。正俯视时把 up 改成水平向量。以绝对秒数计算所有变化，保持单帧预览和顺序渲染一致。

## 几何与运动

| 操作 | 参数含义 |
| --- | --- |
| `Layer.grid(points, cells=(nx,ny), fill=…, wire=…, width=…)` | points 为行 × 列 × 3 数组。nx 是沿列的可见格数，ny 沿行。几何平滑度取决于数组采样密度。可用同形前两维的二维坐标 `uv` 覆盖均匀网格，每单位一格。 |
| `Layer.triangles(vertices, indices, fill=…)` | 传入 N × 3 顶点和 M × 3 整数索引，生成遮挡面。用 path 单独描需要的构造线，面片不会自动暴露三角剖分。 |
| `Layer.path(points, color=…, width=…, glow=…, closed=False, at=None)` | 局部三维折线。传 `at=(开始秒,结束秒)` 时按三维累计弧长依次点亮，终点到达后常亮。多段连续动作要共享长度参数或合成一条路径。 |
| `layer.matrix = pose(offset, axis, angle, pivot)` | 绕经过 pivot 的轴旋转 angle 弧度，随后平移 offset。组合用 `父矩阵 @ 子矩阵`。固定轴和运动件分层。 |
| `layer.visible` 和 `layer.gain` | 可见性与亮度。gain 变为零仍写深度，需要移除遮挡时用 visible。 |

颜色为 0 至 1 的 RGB，线宽为输出像素。每轴 2 倍超采样时显存用量约为 1 倍的四倍，显存紧张可在 `shot.py` 改 `SAMPLES_PER_AXIS`。`film.py` 集中处理投影、深度、近面裁切、远处网格淡化、发光和亮部压缩。刚体变换和按弧长显现已内置，其余动画自行定义。

## 屏幕文字与取景

可在 `scene.py` 定义 `overlay(t, draw, project, size)`。draw 是 Pillow 的 ImageDraw 对象，size 是输出宽高，原点在左上。`project(世界坐标)` 返回像素坐标或 None。它判断视锥，不判断物体遮挡。对象局部点需要先随 layer.matrix 变到世界空间。需要贴在表面的文字应做成带深度的几何或纹理。`--clean` 只关掉 overlay。

镜头复杂时可在渲染前遍历时间，通过 `camera.project(point, W, H)` 检查关键部件的边界点和轨迹。检查极值与中间帧，结合实际渲染排除被前景挡住的情况。改画幅时先重选相机和排版，再验边缘留白。
