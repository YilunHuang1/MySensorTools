import argparse
from pathlib import Path
from typing import Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def resolve_xy_columns(df: pd.DataFrame, x_col: Optional[str], y_col: Optional[str]) -> Tuple[str, str]:
    if x_col is not None or y_col is not None:
        if not x_col or not y_col or x_col not in df or y_col not in df:
            raise ValueError('provide two existing columns with --x-col and --y-col')
        return x_col, y_col
    candidates = [
        ("x_m", "y_m"),
        ("x", "y"),
        ("filtered_x_m", "filtered_y_m"),
        ("raw_x_m", "raw_y_m"),
    ]
    for x_name, y_name in candidates:
        if x_name and y_name and x_name in df.columns and y_name in df.columns:
            return x_name, y_name
    raise ValueError("CSV must contain x/y or x_m/y_m columns, or pass --x-col and --y-col")


def plot_2d(df: pd.DataFrame, x_col: str, y_col: str, output: Optional[str]) -> None:
    fig, ax = plt.subplots(figsize=(10, 8))
    ax.scatter(df[x_col], df[y_col], s=12, alpha=0.75)
    ax.scatter(0, 0, color="black", s=40, label="origin")
    ax.set_xlabel(x_col)
    ax.set_ylabel(y_col)
    ax.set_title("UWB XY trajectory")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.set_aspect("equal", adjustable="box")
    ax.legend()
    fig.tight_layout()
    if output:
        fig.savefig(output, dpi=160)
    else:
        plt.show()


def plot_3d(df: pd.DataFrame, x_col: str, y_col: str, output: Optional[str]) -> None:
    distance_col = 'distance_filtered' if x_col == 'filtered_x_m' else 'distance' if 'distance' in df.columns else '原始距离'
    if 'pitch' not in df.columns or distance_col not in df.columns:
        raise ValueError('3D mode requires pitch in degrees and distance in meters')
    if not np.isfinite(df[['pitch', distance_col]].to_numpy(dtype=float)).all():
        raise ValueError('non-finite pitch or distance')
    pitch_rad = np.radians(df['pitch'])
    z = df[distance_col] * np.sin(pitch_rad)

    fig = plt.figure(figsize=(10, 8))
    ax = fig.add_subplot(111, projection="3d")
    ax.scatter(df[x_col], df[y_col], z, s=12, alpha=0.75)
    ax.set_xlabel(x_col)
    ax.set_ylabel(y_col)
    ax.set_zlabel("height estimate (m)")
    ax.set_title("UWB 3D trajectory")
    fig.tight_layout()
    if output:
        fig.savefig(output, dpi=160)
    else:
        plt.show()


def main() -> None:
    parser = argparse.ArgumentParser(description="Plot UWB CSV trajectory data")
    parser.add_argument("csv", help="Input CSV file")
    parser.add_argument("--mode", choices=["2d", "3d"], default="2d")
    parser.add_argument("--x-col", help="X column name")
    parser.add_argument("--y-col", help="Y column name")
    parser.add_argument("-o", "--output", help="Output image path. If omitted, opens an interactive window.")
    args = parser.parse_args()

    csv_path = Path(args.csv)
    df = pd.read_csv(csv_path)
    if df.empty:
        parser.error("CSV contains no data")
    if args.output:
        if Path(args.output).resolve() == csv_path.resolve():
            parser.error('plot output must differ from input CSV')
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    x_col, y_col = resolve_xy_columns(df, args.x_col, args.y_col)

    if not np.isfinite(df[[x_col, y_col]].to_numpy(dtype=float)).all():
        raise ValueError('non-finite XY measurements')
    if args.mode == "2d":
        plot_2d(df, x_col, y_col, args.output)
    else:
        plot_3d(df, x_col, y_col, args.output)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(f'error: {error}')
