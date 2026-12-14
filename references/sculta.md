# 将 Sculta 实体用于线框动画

需要布尔开孔、倒角、放样、精密装配或重复的实体构件时，按需读同级官方 $sculta Skill 和本机 sculta spec。地形、自由曲面、光路和连续变化可独立使用通用工程，或与实体组合。保留用户指定的工作流。

## 建模阶段

用 Sculta MCP 的 eval 迭代建模、inspect 核对几何、export 导出三角化 OBJ。也可在新工程目录中用命令行执行以下命令，输入为自行编写的 Sculta-Pipe 文件。

```powershell
sculta.cmd eval --strict --out part.obj --render part.png part.sculta
```

其他平台使用 sculta。检查退出状态、实体数、包围盒和水密性，复核开口、接触面与朝向。严格模式失败先修几何。缺少安装时可改用通用工程直接建模。不要依赖其他用户项目的安装目录。每个独立运动或需单独着色的构件分别导出，保留共同坐标原点。只在建模阶段运行 Sculta，逐帧渲染无需重新调用。

## 通用工程内

新工程自带 sculta_mesh.py。已有通用工程可复制该模块到 drawing.py 旁。在 scene.py 中从 sculta_mesh 导入 load_obj，build() 中调用 `part = load_obj("part.obj", scale=1, z_up=True, crease=25)`，将 part 放入返回的图层字典。在 direct() 中按普通 Layer 设置 matrix、gain 或 visible。模型和轮廓随同一变换运动。

- 保留原点，默认把 Sculta 的 (x,y,z) 转为 (x,z,-y)，已是 Y 向上时设 z_up=False。OBJ 不带可靠单位，用实际包围盒核对 scale，枢轴也要同步换算。
- 以实体三角面写入深度，只画边界和相邻面夹角超过 crease 度的边。减小角度可显示更多折线，提高角度可压低碎线。曲面轮廓若缺失，单独补参数线或按视角求轮廓。此接口不自动提取动态剪影。
- fill、color、width、glow 控制填色、描边、像素线宽和发光。只读取 OBJ 顶点和三角面，不导入材质或动画。源码交付时附上所用 OBJ 和建模脚本，确保可离线重渲染。
