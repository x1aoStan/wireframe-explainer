# Wireframe Explainer · 三维线框科普动画

让 Codex 用镜头、轮廓和光线解释空间关系。包含通用 ModernGL 工程、三套历史案例和视频检查脚本。

![老君山金顶、明十三陵与天坛的六幅渲染画面](references/frames.jpg)

## 安装到 Codex

在 PowerShell 中运行以下命令，然后重新打开 Codex。

```powershell
git clone https://github.com/x1aoStan/wireframe-explainer.git "$HOME/.codex/skills/wireframe-explainer"
```

在 Codex 里试试这条指令。

> $wireframe-explainer 做一段 12 秒的三维科普动画，解释山脊上的建筑为什么像浮在云海上。先从谷底看，再把镜头抬到山脊上方。交付 MP4 和可编辑工程。

## 本地试渲染

已测试环境为 Windows、Python 3.11、OpenGL 4.3，以及带有 libx264 的 FFmpeg 和 ffprobe。请在可写的工作目录里运行。

```powershell
$skill = "$HOME/.codex/skills/wireframe-explainer"
python "$skill/scripts/new_project.py" demo
Set-Location demo
python -m pip install --target .deps -r requirements.txt
python render.py check
python render.py preview 0.5 --out proof
```

打开 `proof` 查看校准画面。编辑 `scene.py` 和 `shot.py` 后运行 `python render.py movie --out delivery`。

## 选择起点

| 工程 | 适用场景 |
| --- | --- |
| [studio](references/studio.md) | 新题材的几何、相机与线条测试 |
| [ridge](assets/ridge) | 老君山金顶、曲面网格与云海 |
| [basin](assets/basin) | 明十三陵、地形与空间布局 |
| [radial](assets/radial) | 天坛、环形建筑与传播路径 |

复用案例时，在创建命令的目标目录前加入案例名，例如 `python "$skill/scripts/new_project.py" ridge demo-ridge`。选择一个还不存在的目标目录。

[创作判断](references/design.md) · [案例说明](references/scenes.md) · [渲染与导出](references/render.md) · [验片](references/review.md)

Blender 和 [Sculta](references/sculta.md) 用于可选建模流程，需单独安装。通用工程与三个案例可独立运行。
