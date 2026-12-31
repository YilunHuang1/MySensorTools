#!/usr/bin/env python3
"""Summarize PCD filename times. Use frame order to expose backward jumps."""
import argparse
from pathlib import Path

if __package__:
    from .src.utils import TimestampUtils
else:
    from src.utils import TimestampUtils

extract_timestamp_from_pcd_filename = TimestampUtils.extract_from_filename
list_pcd_files_sorted = TimestampUtils.list_sorted


def calculate_frame_intervals(pcd_files):
    """Compatibility API returning seconds, except for mean_interval_ms."""
    stats = TimestampUtils.calculate_intervals(pcd_files)
    if not stats:
        return None
    return dict(intervals=[dt / 1000 for dt in stats['intervals_ms']],
                mean_interval_sec=stats['mean_interval_ms'] / 1000,
                mean_interval_ms=stats['mean_interval_ms'],
                min_interval_sec=stats['min_interval_ms'] / 1000,
                max_interval_sec=stats['max_interval_ms'] / 1000,
                std_dev=stats['std_dev_ms'] / 1000,
                frequency_hz=stats['sampling_freq_hz'])


def print_frame_info(pcd_files):
    print(f"{'Frame':<8} {'Timestamp (sec)':<25} {'Interval (ms)':<16} Filename")
    deltas = [0.0, *TimestampUtils.intervals_seconds(pcd_files[:50])]
    for frame, delta in zip(pcd_files[:50], deltas):
        stamp = frame['timestamp_sec']
        if 'timestamp_ns' in frame:
            sec, ns = divmod(frame['timestamp_ns'], 1_000_000_000)
            stamp = f'{sec}.{ns:09d}'
        print(f"{frame['frame']:<8} {stamp!s:<25} {delta * 1000:<16.6f} {frame['filename']}")
    if len(pcd_files) > 50:
        print(f'... ({len(pcd_files) - 50} more)')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, nargs='?', default=Path('pcd_output'))
    parser.add_argument('--order', choices=['frame', 'time'], default='frame')
    args = parser.parse_args()
    if not args.directory.is_dir():
        parser.error(f'not a directory: {args.directory}')
    frames = list_pcd_files_sorted(args.directory, by_frame=args.order == 'frame')
    if not frames:
        parser.exit(1, 'error: no timestamped PCD files\n')
    print_frame_info(frames)
    print(f"UTC ({args.order} order): {TimestampUtils.format_time_range(frames)}")
    stats = TimestampUtils.calculate_intervals(frames)
    if stats:
        intervals = stats.pop('intervals_ms')
        for key, value in stats.items():
            print(f'{key}: {value:.9g}')
        print(f'backward_intervals: {sum(delta < 0 for delta in intervals)}')


if __name__ == '__main__':
    main()
