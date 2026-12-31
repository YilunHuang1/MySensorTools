"""Numerical regressions for the analysis and export paths, with synthetic data only."""
import csv
import json
from pathlib import Path
import subprocess
import sys

import matplotlib.pyplot as plt
from mcap.writer import Writer
import numpy as np
import pandas as pd
import pytest

from imu.mcap_analysis.analyze_imu_mcap import parse_cst_time
from imu.vibration.analyze_vibration import compute_fft
from lidar.packets_parse.point_cloud_tools import voxel_downsample
from lidar.packets_parse.src.utils import TimestampUtils
from sensor_tools.lidar import crc32_mpeg2, load_angle_calibration
from sensor_tools.pcd import read_pcd
from sensor_tools.uwb import csv_output, detect_version_from_path, parse_truth_from_filename
from uwb.ble_tools.serial_analysis import angle_stats, angular_speed, load_data, plot_grid, rolling_fps
from uwb.truth_value_analysis import uwb_analysis_pipeline as truth


def test_cst_time_keeps_microseconds():
    assert parse_cst_time('2024-01-01 08:00:00.123456') == 1704067200123456000


def test_fft_excludes_display_gaps_and_preserves_single_sided_amplitude():
    times = np.arange(100) / 100
    segments = [dict(time=times + offset, gyro_x=3 + direction * np.sin(2*np.pi*10*times))
                for offset, direction in [(0, 1), (20, -1)]]
    frequency, amplitude, rate = compute_fft(dict(segments=segments), 'gyro', 'x')
    assert rate == pytest.approx(100)
    assert frequency[amplitude.argmax()] == pytest.approx(10)
    assert amplitude.max() == pytest.approx(1, abs=0.001)


@pytest.mark.parametrize('times', [[0, 1, 2], [0, 1, 1, 2]])
def test_invalid_fft_windows_are_rejected(times):
    with pytest.raises(ValueError):
        compute_fft(dict(time=times, gyro_x=times), 'gyro', 'x')


def test_frame_order_exposes_nanosecond_regression(tmp_path):
    for name in ['frame_10_1700000000.000000001s.pcd', 'frame_2_1700000000.000000002.pcd']:
        (tmp_path / name).touch()
    frames = TimestampUtils.list_sorted(tmp_path, by_frame=True)
    assert [f['frame'] for f in frames] == [2, 10]
    assert list(TimestampUtils.intervals_seconds(frames)) == [-1e-9]
    assert TimestampUtils.list_sorted(tmp_path)[0]['frame'] == 10


def test_ascii_pcd_integer_and_vector_precision(tmp_path):
    path = tmp_path / 'example.pcd'
    path.write_text('FIELDS timestamp normal\nSIZE 8 4\nTYPE U F\nCOUNT 1 3\n'
                    'POINTS 1\nDATA ascii\n1700000000000000001 0.5 0 -1\n')
    points = read_pcd(path)
    assert int(points['timestamp'][0]) == 1700000000000000001
    np.testing.assert_array_equal(points['normal'], [[0.5, 0, -1]])


def test_voxel_keeps_first_measurement_in_original_order():
    points = np.array([[2, 0, 0, 5], [0, 0, 0, 6], [2.1, 0, 0, 7], [np.nan, 0, 0, 8]])
    np.testing.assert_array_equal(voxel_downsample(points, 1), points[:2])
    with pytest.raises(ValueError):
        voxel_downsample(points, 0)


@pytest.mark.parametrize('last', ['', 'nan,2\n', '3,4,5\n'])
def test_bad_lidar_calibration_rejected(tmp_path, last):
    path = tmp_path / 'angles.csv'
    path.write_text('1,2\n' * 15 + last)
    with pytest.raises(ValueError):
        load_angle_calibration(path)


def test_foxglove_angles_match_shared_calibration():
    import re
    root = Path(__file__).resolve().parents[1] / 'lidar/packets_parse'
    script = (root / 'foxglove/vanjee_722z_converter.ts').read_text()
    angles = script.split('const CHANNEL_ANGLES:', 1)[1].split('=', 1)[1].split('];', 1)[0]
    pairs = re.findall(r'\[\s*(-?[\d.]+),\s*(-?[\d.]+)\s*\]', angles)
    expected = np.loadtxt(root / 'config/calibration/Vanjee_722z_VA.csv', delimiter=',')
    np.testing.assert_array_equal(np.array(pairs, dtype=float), expected)


def test_lidar_crc_reference_vector():
    assert crc32_mpeg2(b'123456789', 9) == 0x0376E6E7


def test_serial_circular_statistics_and_frequency(tmp_path):
    path = tmp_path / 'serial.csv'
    pd.DataFrame(dict(elapsed_s=np.arange(100)/20, angle_deg=[359, 1] * 50)).to_csv(path, index=False)
    frame = load_data(path)
    assert angle_stats(frame.angle_deg)[0] == pytest.approx(0, abs=1e-10)
    assert angular_speed(frame).iloc[1] == pytest.approx(40)
    np.testing.assert_allclose(rolling_fps(frame).iloc[1:], 20)
    axes = plot_grid(7, 3)
    try:
        assert len(axes) == len(axes[0].figure.axes) == 7
    finally:
        plt.close(axes[0].figure)


@pytest.mark.parametrize('name,expected', [('record-20260621.mcap', 'unknown'), ('uwb_b1_07/A', '007'),
                                           ('close_62/B', '062'), ('007/062', 'unknown')])
def test_version_labels(name, expected):
    assert detect_version_from_path(name) == expected


def test_truth_uses_only_bench_names():
    assert parse_truth_from_filename('50_-10_25.5_0.mcap') == (50, -10, 25.5)
    assert truth.parse_truth_from_filename(Path('50_-10_25.5_0.mcap'))['truth_angle_deg'] == 350
    assert np.isnan(truth.parse_truth_from_filename(Path('run-20260101-120000.mcap'))['truth_angle_deg'])


@pytest.mark.parametrize('problem', ['missing', 'overlap', 'collision', 'symlink'])
def test_invalid_sources_never_clean_previous_raw_data(tmp_path, monkeypatch, problem):
    raw = tmp_path / 'raw_data'
    raw.mkdir()
    monkeypatch.setattr(truth, 'RAW_DIR', raw)
    previous = raw / 'previous.mcap'
    previous.write_bytes(b'keep')
    source = tmp_path / 'source'
    source.mkdir()
    if problem == 'overlap':
        source = tmp_path
    elif problem == 'collision':
        for name in ('a', 'b'):
            (source / name).mkdir()
            (source / name / 'same.mcap').touch()
    elif problem == 'symlink':
        (source / 'link.mcap').symlink_to(previous)
    with pytest.raises(ValueError):
        truth.copy_mcap_to_raw([source], recursive=True, clean=True)
    assert previous.read_bytes() == b'keep'


def test_uwb_clean_config_and_atomic_export(tmp_path):
    source = tmp_path / 'input.mcap'
    with source.open('wb') as stream:
        writer = Writer(stream)
        writer.start()
        schema = writer.register_schema('example.Range', 'jsonschema', b'{}')
        channel = writer.register_channel('/custom', 'json', schema)
        for i, confidence in enumerate([None, 79, 80]):
            row = dict(distance=2., distance_filtered=1.9, angle=-10., angle_filtered=-9., pitch=0.)
            if confidence is not None:
                row['pos_confidence'] = confidence
            writer.add_message(channel, i, json.dumps(row).encode(), i)
        writer.finish()
    config = tmp_path / 'clean.ini'
    config.write_text('[parse]\ntopic=/custom\n[clean]\npos_confidence_min=80\n')
    output = tmp_path / 'out.csv'
    launcher = Path(__file__).resolve().parents[1] / 'tools.py'
    cmd = [sys.executable, launcher, 'run', 'uwb-clean', source, '-o', output, '-c', config]
    subprocess.run(cmd, check=True, cwd=tmp_path)
    before = output.read_bytes()
    with output.open() as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 1 and float(rows[0]['angle']) == 350
    subprocess.run([*cmd, '--stream'], check=True, cwd=tmp_path)
    assert output.read_bytes() == before
    assert subprocess.run([*cmd, '--topic', '/missing'], cwd=tmp_path).returncode == 1
    assert output.read_bytes() == before
    with pytest.raises(ValueError):
        with csv_output(source, source):
            pytest.fail('same-file output was opened')


def test_frame_selection_matches_numbers_and_short_captures(tmp_path):
    from lidar.packets_parse.visualize_pcd import select_frame
    for name in ['frame_00010_5.0.pcd', 'frame_2.pcd', 'frame_10000.pcd', 'frame_1000_6.0.pcd']:
        (tmp_path / name).touch()
    assert select_frame(tmp_path, None)[0] == 2
    assert select_frame(tmp_path, 1000)[1].name == 'frame_1000_6.0.pcd'
    with pytest.raises(ValueError, match='missing'):
        select_frame(tmp_path, 1)
    (tmp_path / 'frame_02_7.0.pcd').touch()
    with pytest.raises(ValueError, match='multiple'):
        select_frame(tmp_path, 2)


def test_version_report_handles_wraparound_and_indeterminate_direction(tmp_path):
    from sensor_tools.angles import circular_span, circular_stats
    from uwb.mcap_tools.uwb_data_b1_b2_compare.uwb_analysis_visualization_latest import generate_analysis_report
    assert circular_span([359, 1]) == pytest.approx(2)
    assert np.isnan(circular_stats([0, 180])).all()
    frame = pd.DataFrame(dict(distance=[1., 2.], distance_filtered=[1., 2.], angle=[359, 1],
                              angle_filtered=[1, 359], message_count=[1, 2]))
    report = generate_analysis_report({'sample': frame}, tmp_path)
    assert 'unknown' in report and '180.0 ±' not in report
    assert '最短角度绝对差 2.0' in report


def test_animation_propagates_write_errors(tmp_path, monkeypatch):
    from uwb.mcap_tools.vis_ansys import visualization
    frame = pd.DataFrame({col: [1., 2.] for col in ['raw_x_m', 'raw_y_m', 'filtered_x_m', 'filtered_y_m']})

    def refuse_save(*args, **kwargs):
        raise OSError('storage full')

    monkeypatch.setattr(visualization.FuncAnimation, 'save', refuse_save)
    try:
        with pytest.raises(OSError, match='storage full'):
            visualization.animate_raw_vs_filtered(frame, save_gif=tmp_path / 'trajectory.gif')
    finally:
        plt.close('all')


def test_frame_alignment_rejects_ambiguity_in_both_directions():
    from lidar.packets_parse.compare_timestamp_modes import compare
    first = dict(frame_idx=1, first=0.0, last=0.2, points=100, partial=False)
    second = dict(first, frame_idx=2, last=0.22)
    one, two = [first], [first, second]
    assert compare(one, two, 50)['matched'] == []
    assert compare(two, one, 50)['matched'] == []
    assert len(compare(one, two, 10)['matched']) == 1


def test_truth_config_example_and_invalid_thresholds(tmp_path, monkeypatch):
    example = Path(truth.__file__).with_name('config_example.json')
    monkeypatch.setattr(truth, 'ANALYSIS_ROOT', tmp_path)
    config = tmp_path / 'config.json'
    config.write_text(example.read_text())
    assert truth.load_config()['thresholds'] == truth.DEFAULT_CONFIG['thresholds']
    config.write_text('{"thresholds":{"eps_angle":0}}')
    with pytest.raises(ValueError, match='eps_angle'):
        truth.load_config()
