#!/usr/bin/env python3
"""
对比一个或多个串口 CSV 的角度和角速度
"""
import argparse
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
import matplotlib
matplotlib.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei']
matplotlib.rcParams['axes.unicode_minus'] = False

from sensor_tools.angles import circular_span
from serial_analysis import angle_delta, angle_stats, angular_speed, load_datasets, plot_grid


def plot_all_angles_comparison(datasets, output_path):
    """对比所有测试的角度变化"""
    axes = plot_grid(len(datasets), 2)
    
    for idx, data in enumerate(datasets):
        df = data['df']
        ax = axes[idx]
        
        # 角度随时间变化
        ax.plot(df['time_rel'], df['angle_deg'], 
               color=data['color'], linewidth=1.5, alpha=0.8)
        ax.axhline(y=0, color='red', linestyle='--', alpha=0.3, linewidth=1)
        
        ax.set_xlabel('时间 (秒)', fontsize=10)
        ax.set_ylabel('角度 (°)', fontsize=10)
        ax.set_title(data['label'], fontsize=12, fontweight='bold')
        ax.grid(True, alpha=0.3)
        
        mean, std = angle_stats(df["angle_deg"])
        stats_text = f"范围: {df['angle_deg'].min():.1f}° ~ {df['angle_deg'].max():.1f}°\n"
        stats_text += f"圆均值: {mean:.1f}°\n"
        stats_text += f"圆标准差: {std:.1f}°"
        ax.text(0.02, 0.98, stats_text, transform=ax.transAxes,
               fontsize=8, verticalalignment='top',
               bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    plt.suptitle('所有测试 - 角度随时间变化对比', fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✅ 保存: {output_path}")
    plt.close()

def plot_angle_distributions(datasets, output_path):
    """角度分布对比（箱线图 + 直方图）"""
    fig = plt.figure(figsize=(16, 10))
    gs = fig.add_gridspec(2, 1, height_ratios=[1, 2], hspace=0.3)
    
    # 箱线图
    ax1 = fig.add_subplot(gs[0])
    angle_data = []
    labels = []
    colors = []
    for data in datasets:
        angle_data.append(data['df']['angle_deg'])
        labels.append(data['label'])
        colors.append(data['color'])
    
    bp = ax1.boxplot(angle_data, tick_labels=labels, patch_artist=True,
                     showmeans=True, meanline=True)
    for patch, color in zip(bp['boxes'], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.6)
    
    ax1.set_ylabel('角度 (°)', fontsize=12)
    ax1.set_title('角度分布对比（箱线图）', fontsize=13, fontweight='bold')
    ax1.grid(True, alpha=0.3, axis='y')
    ax1.axhline(y=0, color='red', linestyle='--', alpha=0.3)
    ax1.tick_params(axis='x', rotation=15)
    
    # 直方图（重叠）
    ax2 = fig.add_subplot(gs[1])
    for data in datasets:
        ax2.hist(data['df']['angle_deg'], bins=40, 
                alpha=0.5, label=data['label'], color=data['color'],
                edgecolor='black', linewidth=0.5)
    
    ax2.set_xlabel('角度 (°)', fontsize=12)
    ax2.set_ylabel('频次', fontsize=12)
    ax2.set_title('角度分布直方图（重叠）', fontsize=13, fontweight='bold')
    ax2.legend(loc='best', fontsize=10)
    ax2.grid(True, alpha=0.3, axis='y')
    ax2.axvline(x=0, color='red', linestyle='--', alpha=0.3, linewidth=2)
    
    plt.suptitle('角度分布统计对比', fontsize=14, fontweight='bold')
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✅ 保存: {output_path}")
    plt.close()

def plot_angular_velocity_comparison(datasets, output_path):
    """角速度对比"""
    axes = plot_grid(len(datasets), 2)
    
    for idx, data in enumerate(datasets):
        df = data['df']
        ax = axes[idx]
        
        angular_velocity = angular_speed(df)

        ax.plot(df['time_rel'][1:], angular_velocity[1:], 
               color=data['color'], alpha=0.6, linewidth=1)
        ax.axhline(y=0, color='black', linestyle='-', alpha=0.3)
        
        ax.set_xlabel('时间 (秒)', fontsize=10)
        ax.set_ylabel('角速度 (°/s)', fontsize=10)
        ax.set_title(data['label'], fontsize=12, fontweight='bold')
        ax.grid(True, alpha=0.3)
        
        # 统计信息
        abs_vel = angular_velocity.abs()
        stats_text = f"最大: {abs_vel.max():.1f}°/s\n"
        stats_text += f"平均: {abs_vel.mean():.1f}°/s"
        ax.text(0.98, 0.98, stats_text, transform=ax.transAxes,
               fontsize=8, verticalalignment='top', horizontalalignment='right',
               bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    plt.suptitle('角速度对比（角度变化率）', fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✅ 保存: {output_path}")
    plt.close()

def analyze_all_angles(datasets, output_dir):
    """生成所有测试的角度统计表"""
    print("\n" + "="*100)
    print("  所有测试角度统计对比")
    print("="*100)
    
    stats = []
    for data in datasets:
        df = data['df']
        angle_diff = angle_delta(df).abs()
        
        mean, std = angle_stats(df["angle_deg"])
        stable = (angle_diff < 1.0).sum()
        moderate = ((angle_diff >= 1.0) & (angle_diff < 5.0)).sum()
        changing = (angle_diff >= 5.0).sum()
        total = len(df) - 1
        
        stats.append({
            '测试场景': data['label'],
            '帧数': len(df),
            '原始角度范围': f"{df['angle_deg'].min():.1f}° ~ {df['angle_deg'].max():.1f}°",
            '最小覆盖弧': f"{circular_span(df['angle_deg']):.1f}°",
            '圆均值': f"{mean:.1f}°",
            '圆标准差': f"{std:.1f}°",
            '稳定(<1°/帧)': f"{stable/total*100:.1f}%",
            '缓变(1-5°/帧)': f"{moderate/total*100:.1f}%",
            '快变(≥5°/帧)': f"{changing/total*100:.1f}%",
            '最大变化': f"{angle_diff.max():.2f}°/帧",
        })
    
    stats_df = pd.DataFrame(stats)
    
    # 保存CSV
    output_csv = output_dir / "angle_stats_all.csv"
    stats_df.to_csv(output_csv, index=False, encoding='utf-8-sig')
    print(f"\n✅ 保存统计表: {output_csv}")
    
    # 打印表格
    print("\n" + stats_df.to_string(index=False))
    print("\n" + "="*100 + "\n")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', nargs='+', type=Path)
    parser.add_argument('--output-dir', type=Path, default=Path('output/uwb_logs'))
    args = parser.parse_args()
    datasets = load_datasets(args.files)
    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    # 生成图表
    print("📊 生成角度分析图表...")
    plot_all_angles_comparison(datasets, output_dir / "7_all_angles_comparison.png")
    plot_angle_distributions(datasets, output_dir / "8_angle_distributions.png")
    plot_angular_velocity_comparison(datasets, output_dir / "9_angular_velocity.png")
    
    # 统计分析
    print("\n📋 生成统计分析...")
    analyze_all_angles(datasets, output_dir)
    
    print(f"✅ 所有角度分析完成！结果保存在: {output_dir}")
    print("="*100)

    return int(len(datasets) != len(args.files))

if __name__ == "__main__":
    raise SystemExit(main())
