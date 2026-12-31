# UWB CSV 轨迹图

复制本目录，在 Python 3.10+ 环境执行以下命令。输入可以来自 `uwb-csv` 或 `uwb-clean`。

```bash
python3 -m pip install -r requirements.txt
python3 plot_uwb_csv.py input.csv --mode 2d -o output/filtered.png
python3 plot_uwb_csv.py input.csv --x-col raw_x_m --y-col raw_y_m -o output/raw.png
python3 plot_uwb_csv.py input.csv --mode 3d -o output/height.png
```

- 自动按 `x_m/y_m`、`x/y`、`filtered_x_m/filtered_y_m`、`raw_x_m/raw_y_m` 的顺序选择首对存在的列。显式选择时要同时提供两列，坐标需要是有限数值。
- 3D 模式读取 `pitch`（度），按 `距离 × sin(pitch)` 估算高度。滤波坐标使用 `distance_filtered`，其他坐标使用 `distance` 或 `原始距离`（米）。高度估计取决于距离定义和传感器姿态。
- 省略 `-o` 时打开交互窗口。在无图形界面的机器上请指定输出路径。需要原始与滤波轨迹叠加或 GIF 时，使用仓库的 `uwb-animation`。
