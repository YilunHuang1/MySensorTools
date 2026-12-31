#!/usr/bin/env python3
"""可视化 PCD 点云帧 - 支持 Open3D 或 Matplotlib 后端"""
from pathlib import Path
from sensor_tools.pcd import frame_files, xyzi as read_pcd_binary
import argparse
import numpy as np


def visualize_with_open3d(pcd_path, frame_idx, points):
    """使用 Open3D 可视化（推荐）"""
    try:
        import open3d as o3d
    except ImportError:
        return False

    print("使用 Open3D 后端...")
    pcd = o3d.geometry.PointCloud()
    pcd.points = o3d.utility.Vector3dVector(points[:, :3])

    # 按高度着色
    z_min, z_max = points[:, 2].min(), points[:, 2].max()
    if z_max > z_min:
        z_norm = (points[:, 2] - z_min) / (z_max - z_min)
    else:
        z_norm = np.zeros(len(points))

    colors = np.zeros((len(points), 3))
    colors[:, 0] = z_norm  # R
    colors[:, 1] = 1.0 - z_norm  # G
    colors[:, 2] = 0.5  # B
    pcd.colors = o3d.utility.Vector3dVector(colors)

    print("按 Q 退出可视化窗口")
    o3d.visualization.draw_geometries(
        [pcd],
        window_name=f"Vanjee 722Z - Frame {frame_idx} ({len(points)} pts)",
        width=1280,
        height=720,
        point_show_normal=False,
    )
    return True


def visualize_with_matplotlib(pcd_path, frame_idx, points, output=None):
    """使用 Matplotlib 可视化（备用）"""
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return False

    print("使用 Matplotlib 后端...")

    # 按高度着色
    z_min, z_max = points[:, 2].min(), points[:, 2].max()
    if z_max > z_min:
        z_norm = (points[:, 2] - z_min) / (z_max - z_min)
    else:
        z_norm = np.zeros(len(points))

    fig = plt.figure(figsize=(12, 8))
    ax = fig.add_subplot(111, projection="3d")

    scatter = ax.scatter(
        points[:, 0],
        points[:, 1],
        points[:, 2],
        c=z_norm,
        cmap="coolwarm",
        s=1,
        alpha=0.6,
    )
    ax.set_xlabel("X (m)")
    ax.set_ylabel("Y (m)")
    ax.set_zlabel("Z (m)")
    ax.set_title(f"Vanjee 722Z - Frame {frame_idx} ({len(points)} pts)")
    plt.colorbar(scatter, ax=ax, label="Height (normalized)")
    plt.tight_layout()
    if output:
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(output, dpi=150)
        plt.close()
    else:
        plt.show()
    return True


def select_frame(directory, index):
    frames = frame_files(directory)
    if not frames:
        raise ValueError(f'no frame_N PCD files in {directory}')
    if index is None:
        index = frames[0][0]
    matches = [path for number, path in frames if number == index]
    if not matches:
        raise ValueError(f'frame {index} missing, available range {frames[0][0]} to {frames[-1][0]}')
    if len(matches) != 1:
        raise ValueError(f'multiple files match frame {index}')
    return index, matches[0]


def main():
    parser = argparse.ArgumentParser(description="Visualize one PCD frame")
    parser.add_argument("frame_idx", nargs="?", type=int, help="Frame number (default: first available)")
    parser.add_argument("--pcd-dir", default="pcd_output", help="Directory containing frame_XXXX.pcd")
    parser.add_argument("--output", help="Save a PNG using the headless Matplotlib backend")
    args = parser.parse_args()
    if args.output:
        import matplotlib
        matplotlib.use("Agg")
    frame_idx, pcd_path = select_frame(args.pcd_dir, args.frame_idx)
    if args.output and Path(args.output).resolve() == pcd_path.resolve():
        parser.error('output must differ from input')

    print(f"📂 加载: {pcd_path}")
    points = read_pcd_binary(pcd_path)
    points = points[np.isfinite(points[:, :3]).all(axis=1)]
    if not len(points):
        raise SystemExit("error: no finite points")

    print(f"✓ 点数: {len(points)}")
    print(f"  X 范围: [{points[:,0].min():.3f}, {points[:,0].max():.3f}] m")
    print(f"  Y 范围: [{points[:,1].min():.3f}, {points[:,1].max():.3f}] m")
    print(f"  Z 范围: [{points[:,2].min():.3f}, {points[:,2].max():.3f}] m")
    print(f"  强度范围: [{points[:,3].min():.1f}, {points[:,3].max():.1f}]")

    # 尝试使用 Open3D，失败则使用 Matplotlib
    print("\n🎨 启动可视化...")
    if args.output:
        visualize_with_matplotlib(pcd_path, frame_idx, points, args.output)
        return
    if visualize_with_open3d(pcd_path, frame_idx, points):
        return
    elif visualize_with_matplotlib(pcd_path, frame_idx, points):
        return
    else:
        raise SystemExit('Install open3d or matplotlib to visualize point clouds')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ImportError) as error:
        raise SystemExit(f'error: {error}')
