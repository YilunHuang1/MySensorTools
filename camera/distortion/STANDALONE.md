# 单文件夹使用

复制本文件夹即可使用；如含 `sensor_tools` 子目录，也要一起复制。
在本文件夹内执行：

```bash
python3 -m pip install -r requirements.txt
python3 stereo_intrinsic.py --help
```

不需要安装 MySensorTools 项目，不需要复制仓库根目录或生成部署包。
Python 版本要求 3.10+。输入数据路径由命令参数指定；数据不会随工具复制。

## 标定图与曝光估算

```bash
python3 visualize_distortion_ring.py pinhole.yaml -o output/pinhole
python3 visualize_distortion_ring_fisheye.py fisheye.yaml -o output/fisheye
python3 motion_blur_calculator.py --width 1920 --hfov 96.8 --angular-speed-dps 60 --exposure-ms 5 --max-blur-px 3
python3 motion_blur_calculator.py --speed-mps 1 --distance-m 2 --exposure-ms 5
```

前两个入口共用 `distortion_ring.py`，分别检查径向切向和等距鱼眼模型，复制时保留该文件。运动模糊按均匀角像素密度和局部横向角速度估算，输出模糊长度与对应曝光上限。静止时运动项没有曝光上限。实际成像还受镜头投影、景深和读出方式影响。
