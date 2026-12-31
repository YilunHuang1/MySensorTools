"""Shared CSV checks and motion statistics for the UWB bench reports."""
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from sensor_tools.angles import circular_stats as angle_stats

__all__ = ['angle_stats', 'angle_delta', 'angular_speed', 'load_data', 'load_datasets', 'plot_grid', 'rolling_fps']


def load_data(path, columns=()):
    frame = pd.read_csv(path)
    required = ['elapsed_s', 'angle_deg', *columns]
    missing = set(required) - set(frame)
    if missing:
        raise ValueError(f'missing CSV columns: {sorted(missing)}')
    if len(frame) < 2:
        raise ValueError('at least two samples are required')
    for key in required:
        frame[key] = pd.to_numeric(frame[key], errors='raise')
    if not np.isfinite(frame[required].to_numpy(dtype=float)).all():
        raise ValueError('non-finite measurements in CSV')
    elapsed = frame['elapsed_s'].astype(float)
    if not elapsed.is_monotonic_increasing or elapsed.iloc[-1] <= elapsed.iloc[0]:
        raise ValueError('elapsed_s must not decrease and must span a positive duration')
    frame['time_rel'] = elapsed - elapsed.iloc[0]
    return frame


def load_datasets(paths, columns=()):
    datasets = []
    for index, path in enumerate(paths):
        try:
            data = load_data(path, columns)
        except (ValueError, OSError) as error:
            print(f'{path}: {error}', file=sys.stderr)
            continue
        label = Path(path).stem
        if any(item['label'] == label for item in datasets):
            label = f'{label} ({index + 1})'
        datasets.append(dict(df=data, label=label, color=f'C{index % 10}'))
        print(f'{path}: {len(data)} 帧')
    if not datasets:
        raise SystemExit('没有成功加载任何数据')
    return datasets


def plot_grid(count, columns):
    columns = min(count, columns)
    rows = (count + columns - 1) // columns
    _, axes = plt.subplots(rows, columns, figsize=(min(16, columns * 7), 4 * rows), squeeze=False)
    for extra in axes.flat[count:]:
        extra.remove()
    return axes.flat[:count]


def angle_delta(frame):
    return (frame['angle_deg'].astype(float).diff() + 180) % 360 - 180


def angular_speed(frame):
    dt = frame['time_rel'].diff()
    return angle_delta(frame) / dt.where(dt > 0)


def rolling_fps(frame, window='3s'):
    # (N - 1) intervals span the observed time, even in the first partial window.
    elapsed = frame['time_rel'].to_numpy(dtype=float)
    samples = pd.Series(elapsed, index=pd.to_timedelta(elapsed, unit='s'))
    rolling = samples.rolling(window, closed='both')
    duration = samples - rolling.min()
    return (rolling.count() - 1) / duration.where(duration > 0)
