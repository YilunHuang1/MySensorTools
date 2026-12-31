#!/usr/bin/env python3
"""
从 MCAP 文件中提取万集 WLR-722Z 激光雷达 /lidar_packets 并转换为 PCD 点云文件。

数据包协议 (参考 decoder_vanjee_722z.hpp):
  - 点云包: head=0xEE 0xFF, data_type=0x00, 总长 80 字节
  - IMU包:  head=0xEE 0xFF, data_type=0x01, 总长 34 字节
  - 故障码: head=0xEE 0xDD, 总长 41 字节

点云包结构 (Vanjee722zSerialPointCloudMsopPkt, 80 bytes, packed):
  [0:2]   head            (2 bytes) = 0xEE 0xFF
  [2]     protocol_major  (1 byte)
  [3]     protocol_minor  (1 byte)
  [4]     diag_info_ver   (1 byte)
  [5]     data_type       (1 byte) = 0x00 表示点云
  [6:12]  datetime        (6 bytes) year-100, month, day, hour, min, sec
  [12:16] timestamp       (4 bytes) 微秒, little-endian
  --- Vanjee722zSerialPointCloud block ---
  [16:18] azimuth         (2 bytes, uint16, little-endian) 单位: 0.01度, 范围 0~35999
  [18:66] channel[16]     (16 * 3 = 48 bytes)
          每个 channel: distance (uint16, LE, 单位 0.002m) + reflectivity (uint8)
  [66:70] dirty_degree    (4 bytes, uint32, LE)
  [70]    lidar_state     (1 byte)
  [71]    reserved_id     (1 byte)
  [72:74] reserved_info   (2 bytes, uint16, LE)
  [74:76] sequence_num    (2 bytes, uint16, LE)
  [76:80] crc             (4 bytes)

角度校准: Vanjee_722z_VA.csv, 每行 vert_angle, horiz_angle (度)

坐标转换 (来自 C++ 源码):
  distance_res = 0.002  # 米
  angle_vert = chan_angles.vert_angles[chan]   # 单位: 毫度 (0.001°)
  angle_horiz_final = (chan_angles.horiz_angles[chan] + azimuth * 10 + 360000) % 360000  # 毫度
  optcent_2_lidar_arg = 21570  # 毫度
  optcent_2_lidar_l = 2.067e-2  # 米
  optcent_2_lidar_z = 7.95e-3  # 米
  xy = distance * cos(vert)
  x = xy * sin(horiz_final) + L * sin(optcent_2_lidar_angle_hor)
  y = xy * cos(horiz_final) + L * cos(optcent_2_lidar_angle_hor)
  z = distance * sin(vert) + optcent_2_lidar_z
"""


import argparse
from pathlib import Path
import time

import numpy as np

from sensor_tools.lidar import (
    crc32_mpeg2 as crc32_mpeg2_padded,
    extract_sub_packets as extract_sub_packets,
    iter_packet_messages,
    load_angle_calibration as load_angle_calibration,
    parse_vanjee_packet_cdr as parse_vanjee_packet_cdr,
)
if __package__:
    from .src.core import CalibrationManager, FrameExtractor, VanjeeDecoder, decode_point_cloud_packet
else:
    from src.core import CalibrationManager, FrameExtractor, VanjeeDecoder, decode_point_cloud_packet

# Keep the historical Python helpers available alongside both CLI spellings.
init_trig_tables = VanjeeDecoder.init_trig_tables
COS = VanjeeDecoder._cos
SIN = VanjeeDecoder._sin
save_pcd = FrameExtractor.save_pcd_ascii
__all__ = ['crc32_mpeg2_padded', 'decode_point_cloud_packet', 'load_angle_calibration',
           'parse_vanjee_packet_cdr', 'extract_sub_packets', 'init_trig_tables',
           'COS', 'SIN', 'save_pcd', 'save_pcd_binary', 'main', 'cli']


def save_pcd_binary(filepath, points_xyz, intensities):
    """保存为 PCD Binary 格式 (更快)"""
    n = len(points_xyz)
    arr = np.zeros((n, 4), dtype=np.float32)
    arr[:, :3] = points_xyz
    arr[:, 3] = intensities

    with open(filepath, 'wb') as f:
        header = (
            "# .PCD v0.7 - Point Cloud Data file format\n"
            "VERSION 0.7\n"
            "FIELDS x y z intensity\n"
            "SIZE 4 4 4 4\n"
            "TYPE F F F F\n"
            "COUNT 1 1 1 1\n"
            f"WIDTH {n}\n"
            "HEIGHT 1\n"
            "VIEWPOINT 0 0 0 1 0 0 0\n"
            f"POINTS {n}\n"
            "DATA binary\n"
        )
        f.write(header.encode('ascii'))
        f.write(arr.tobytes())


def main():
    parser = argparse.ArgumentParser(description='Extract XYZI PCD by MCAP publish time. Edge scans may be partial.')
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('input', nargs='?', type=Path, help='Input MCAP file')
    source.add_argument('--mcap', type=Path, help='Alternative input file spelling')
    parser.add_argument('--output-dir', '--output', '-o', dest='output', default='pcd_output')
    parser.add_argument('--calibration', type=Path, help='16-channel angle CSV')
    parser.add_argument('--model', choices=['722z', '722', '720_16', '722f', '722h'], default='722z',
                        help='Calibration filename selector. Only 722z is bundled.')
    parser.add_argument('--max-frames', type=int)
    parser.add_argument('--topic', default='/lidar_packets')
    parser.add_argument('--verbose', '-v', action='store_true')
    args = parser.parse_args()
    args.mcap = args.mcap or args.input
    if args.max_frames is not None and args.max_frames < 1:
        parser.error('--max-frames must be positive')
    try:
        extract(args)
    except (OSError, ValueError) as error:
        parser.exit(1, f'error: {error}\n')


def extract(args):
    # 检查 MCAP 文件
    if not args.mcap.is_file():
        raise FileNotFoundError(args.mcap)

    # 加载校准参数
    print("📋 加载校准参数...")
    calib = CalibrationManager()

    if args.calibration:
        calib.load(args.calibration)
    else:
        calib.load_default(args.model)

    is_valid, msg = calib.validate()
    if not is_valid:
        raise ValueError(msg)

    vert_angles, horiz_angles = calib.get_all_angles()
    print(f"✓ 加载了 {calib.num_channels} 通道的校准参数")

    if args.verbose:
        print(f"  校准文件: {calib.csv_path}")
        for i in range(min(5, calib.num_channels)):
            vert = vert_angles[i] / 1000
            horiz = horiz_angles[i] / 1000
            print(f"    CH{i}: vert={vert:.2f}° horiz={horiz:.3f}°")
        if calib.num_channels > 5:
            print(f"    ... ({calib.num_channels - 5} more channels)")

    # 初始化提取器
    print(f"\n🔧 初始化提取器...")
    extractor = FrameExtractor(vert_angles, horiz_angles, args.output)
    print(f"✓ 输出目录: {args.output}")

    # 打开 MCAP 文件并提取
    print(f"\n📂 读取 MCAP 文件: {args.mcap}")
    print(f"📡 主题: {args.topic}\n")

    # 统计信息
    frame_count = 0
    total_packets = 0
    valid_pc_packets = 0
    prev_azimuth = -1
    frame_start_timestamp_ns = None
    frame_points = []

    t_start = time.time()

    for message in iter_packet_messages(args.mcap, args.topic):
        results = extractor.process_message(message)
        total_packets += 1

        for azimuth, points, timestamp_ns in results:
            # IMU, fault and CRC-invalid packets cannot establish a scan's start.
            if frame_start_timestamp_ns is None:
                frame_start_timestamp_ns = timestamp_ns
            valid_pc_packets += 1

            # 检测帧边界
            if prev_azimuth >= 0:
                if extractor.detect_frame_boundary(prev_azimuth, azimuth):
                    # 保存上一帧
                    if len(frame_points) > 0:
                        frame_count += 1
                        filepath = extractor.save_frame(
                            frame_count, frame_points, frame_start_timestamp_ns
                        )
                        print(f"  帧 {frame_count:4d}: {len(frame_points):6d} 个点 -> {Path(filepath).name}")

                        frame_points = []
                        frame_start_timestamp_ns = timestamp_ns

                        if args.max_frames and frame_count >= args.max_frames:
                            print(f"\n已达到最大帧数限制 ({args.max_frames})")
                            break

            prev_azimuth = azimuth
            frame_points.extend(points)

        if args.max_frames and frame_count >= args.max_frames:
            break

        if total_packets % 10000 == 0 and total_packets > 0:
            print(f"  已处理 {total_packets} 个消息...")

    # 保存最后一帧
    if len(frame_points) > 0 and (args.max_frames is None or frame_count < args.max_frames):
        frame_count += 1
        filepath = extractor.save_frame(frame_count, frame_points, frame_start_timestamp_ns)
        print(f"  帧 {frame_count:4d}: {len(frame_points):6d} 个点 -> {Path(filepath).name}")

    t_elapsed = time.time() - t_start

    if not frame_count:
        raise SystemExit("error: no valid point-cloud frames")

    # 打印统计
    print(f"\n{'='*60}")
    print(f"✅ 提取完成!")
    print(f"{'='*60}")
    print(f"  重组硬件包数:       {total_packets}")
    print(f"  有效点云包数:   {valid_pc_packets}")
    print(f"  包校验失败:     {extractor.invalid_packet_count}")
    print(f"  导出帧数:       {frame_count}")
    print(f"  输出目录:       {args.output}")
    print(f"  耗时:           {t_elapsed:.1f} 秒")
    print(f"{'='*60}\n")


cli = main


if __name__ == '__main__':
    main()
