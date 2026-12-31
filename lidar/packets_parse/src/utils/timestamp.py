"""Frame filenames support both frame_N_SECONDS.pcd and the historical 's' suffix."""
from datetime import datetime, timezone
from pathlib import Path
import re
import statistics


class TimestampUtils:
    PATTERN = r'frame_(\d+)_(\d+\.\d+)s?\.pcd'

    @staticmethod
    def extract_from_filename(filename):
        match = re.fullmatch(TimestampUtils.PATTERN, Path(filename).name)
        if match:
            return int(match[1]), float(match[2]), filename
        return None

    @staticmethod
    def list_sorted(directory, *, by_frame=False):
        frames = []
        for path in Path(directory).glob('frame_*.pcd'):
            match = re.fullmatch(TimestampUtils.PATTERN, path.name)
            if not match or not path.is_file():
                continue
            whole, fraction = match[2].split('.')
            nanos = int(whole) * 1_000_000_000 + int(fraction[:9].ljust(9, '0'))
            frames.append(dict(frame=int(match[1]), timestamp_ns=nanos,
                               timestamp_sec=float(match[2]), filename=path.name, path=str(path)))
        # Sorting by time would conceal regressions during quality analysis.
        if by_frame:
            return sorted(frames, key=lambda f: (f['frame'], f['filename']))
        return sorted(frames, key=lambda f: (f['timestamp_ns'], f['frame']))

    @staticmethod
    def intervals_seconds(frames):
        for left, right in zip(frames, frames[1:]):
            if 'timestamp_ns' in left and 'timestamp_ns' in right:
                yield (right['timestamp_ns'] - left['timestamp_ns']) / 1e9
            else:
                yield right['timestamp_sec'] - left['timestamp_sec']

    @staticmethod
    def calculate_intervals(pcd_files):
        intervals = [delta * 1000 for delta in TimestampUtils.intervals_seconds(pcd_files)]
        if not intervals:
            return None
        mean = statistics.mean(intervals)
        return dict(intervals_ms=intervals, mean_interval_ms=mean,
                    min_interval_ms=min(intervals), max_interval_ms=max(intervals),
                    std_dev_ms=statistics.stdev(intervals) if len(intervals) > 1 else 0.0,
                    sampling_freq_hz=1000 / mean if mean > 0 else 0.0)

    @staticmethod
    def timestamp_to_datetime(timestamp_sec):
        return datetime.fromtimestamp(timestamp_sec, tz=timezone.utc).replace(tzinfo=None)

    @staticmethod
    def format_time_range(pcd_files):
        if not pcd_files:
            return None
        first, last = pcd_files[0], pcd_files[-1]
        start, end = first['timestamp_sec'], last['timestamp_sec']
        return dict(start_ts=start, end_ts=end,
                    start_time=str(TimestampUtils.timestamp_to_datetime(start).isoformat(' ', timespec='microseconds')),
                    end_time=str(TimestampUtils.timestamp_to_datetime(end).isoformat(' ', timespec='microseconds')),
                    duration_sec=next(TimestampUtils.intervals_seconds([first, last])),
                    num_frames=len(pcd_files))
