from pathlib import Path
import sys

import pytest
from sensor_tools import aorta

SMOKE = Path(__file__).resolve().parents[1] / 'uwb/smoke_test'
sys.path.insert(0, str(SMOKE))
import checks_online as online
from report import CheckResult, CheckStatus, SmokeTestReport


def test_cli_flow_text_preserves_types_and_nested_braces():
    data = list(aorta.objects('banner\n--- Message 1 ---\n{state: IDLE, is_charging: false, value: 42, message: "brace } and \\" quote", versions: [{sw_version: "5.2.4"}]}'))[0]
    assert data['state'] == 'IDLE'
    assert data['is_charging'] is False
    assert data['versions'][0]['sw_version'] == '5.2.4'
    with pytest.raises(ValueError):
        list(aorta.objects('{broken: [1]'))


@pytest.mark.parametrize('status,expected,code', [(CheckStatus.PASS, 'PASS', 0), (CheckStatus.WARN, 'INCOMPLETE', 2), (CheckStatus.SKIP, 'INCOMPLETE', 2), (CheckStatus.FAIL, 'FAIL', 1)])
def test_report_does_not_pass_missing_coverage(status, expected, code):
    report = SmokeTestReport(results=[CheckResult('sample', status)])
    assert report.overall == expected
    assert report.exit_code == code
    assert SmokeTestReport().overall == 'INCOMPLETE'


def test_fault_query_requires_success(monkeypatch):
    monkeypatch.setattr(aorta, 'call', lambda *args: {'status': 'REJECTED', 'error_code': 0})
    assert online.check_error_status_online().status == CheckStatus.WARN
    monkeypatch.setattr(aorta, 'call', lambda *args: {'status': 'SUCCESS', 'error_code': 0})
    assert online.check_error_status_online().status == CheckStatus.PASS


def test_bad_version_does_not_pass(monkeypatch):
    monkeypatch.setattr(aorta, 'call', lambda *args: {'status': 'SUCCESS', 'versions': [{'name': 'uwb_anchor', 'sw_version': 'broken'}]})
    assert online.check_anchor_version_online()[0].status == CheckStatus.WARN


@pytest.mark.parametrize('fault_id,stamp,passed,expected', [
    (0x40060102, 99, True, CheckStatus.PASS),
    (0x40060102, 100, True, CheckStatus.WARN),
    (0x40060102, 101, True, CheckStatus.WARN),
    (0x40060102, None, True, CheckStatus.WARN),
    (0x40060102, True, True, CheckStatus.WARN),
    (0x40060102, 0, True, CheckStatus.WARN),
    (0x40060102, 99, False, CheckStatus.WARN),
    (0x40060101, 99, True, CheckStatus.WARN),
])
def test_only_old_timeout_with_passing_sample_is_non_blocking(monkeypatch, fault_id, stamp, passed, expected):
    fault = dict(fault_id=fault_id, timestamp_ns=stamp, status=0)
    monkeypatch.setattr(aorta, 'call', lambda *args: {'status': 'SUCCESS', 'error_code': 0, 'fault_info_array': [fault]})
    result = online.check_error_status_online(capture_started_ns=100, ranging_passed=passed)
    assert result.status == expected
    assert result.data['faults'] == [fault]
    assert result.data['non_blocking_faults'] == ([fault] if expected == CheckStatus.PASS else [])


def test_old_timeout_does_not_hide_other_faults(monkeypatch):
    old = dict(fault_id=0x40060102, timestamp_ns=99)
    other = dict(fault_id=0x40060101, timestamp_ns=99)
    monkeypatch.setattr(aorta, 'call', lambda *args: {'status': 'SUCCESS', 'error_code': 0, 'fault_info_array': [old, other]})
    result = online.check_error_status_online(capture_started_ns=100, ranging_passed=True)
    assert result.status == CheckStatus.WARN
    assert result.data['blocking_faults'] == [other]
    assert result.data['non_blocking_faults'] == [old]


def test_rate_no_data_no_threshold_and_rollback():
    assert online.check_ranging_online(rows=[])[0].status == CheckStatus.WARN
    rows = [{'publish_time_ns': 1}, {'publish_time_ns': 50_000_001}]
    assert online.check_ranging_online(rows=rows)[1] == 20
    assert online.check_ranging_online(rows=rows)[0].status == CheckStatus.PASS
    assert online.check_ranging_online(rows=rows, min_frame_rate=None)[0].status == CheckStatus.WARN
    assert online.check_ranging_online(rows=rows, min_frame_rate=12)[0].status == CheckStatus.PASS
    assert online.check_ranging_online(rows=rows[::-1])[0].status == CheckStatus.FAIL


@pytest.mark.parametrize('rate,expected', [(17, CheckStatus.FAIL), (18, CheckStatus.PASS), (20.84, CheckStatus.PASS)])
def test_default_rate_threshold_is_18_hz(rate, expected):
    rows = [{'publish_time_ns': round(i * 1e9 / rate)} for i in range(19)]
    result, _ = online.check_ranging_online(rows=rows)
    assert result.status == expected
    assert result.data['min_frame_rate'] == 18


@pytest.mark.parametrize('before,after,expected', [
    ('CONNECTED', 'CONNECTED', CheckStatus.SKIP),
    (1, 1, CheckStatus.SKIP),
    ('RANGING', 'RANGING', CheckStatus.FAIL),
    ('CONNECTED', 'RANGING', CheckStatus.WARN),
    (None, None, CheckStatus.WARN),
    (True, True, CheckStatus.WARN),
])
def test_zero_frames_distinguishes_precondition_from_missing_stream(before, after, expected):
    result, _ = online.check_ranging_online(rows=[], state_before=before, state_after=after)
    assert result.status == expected


def test_quality_counts_invalid_and_uses_circular_mean():
    rows = [dict(distance=1., distance_filtered=1., angle=a, angle_filtered=a, pitch=0, pos_confidence=90) for a in [179, -179]]
    result = online.check_data_quality_online(rows=rows)
    assert abs(result.data['circular_mean_angle']) == 180
    rows[0]['distance_filtered'] = float('nan')
    assert online.check_data_quality_online(rows=rows).status == CheckStatus.FAIL


@pytest.mark.parametrize('state', ['UNKNOWN', 99, True, None])
def test_unknown_connection_state_is_not_pass(monkeypatch, state):
    monkeypatch.setattr(online.aorta, 'echo', lambda *_: [{'state': state, 'battery_percentage': 50}])
    assert online.check_uwb_status_online().status == CheckStatus.WARN


def test_record_exact_topic_uses_group_and_suffix(monkeypatch, tmp_path):
    observed = []
    monkeypatch.setattr(aorta, 'command', lambda name, args: [name, *args])
    class Recorder:
        returncode = 0
        def __init__(self, args, **kwargs):
            observed.extend(args)
            Path(args[args.index('--output') + 1]).write_bytes(b'fixture')
        def communicate(self, timeout):
            return '', ''
    monkeypatch.setattr(aorta.subprocess, 'Popen', Recorder)
    aorta.capture(tmp_path/'out.mcap', ['aorta/bench/pub/imu_raw'], .5)
    assert observed[observed.index('--include') + 1] == 'imu_raw'
    assert observed[observed.index('--group') + 1] == 'bench'
    assert observed[observed.index('--duration') + 1] == '1'
    with pytest.raises(ValueError, match='mix Aorta groups'):
        aorta.capture(tmp_path/'mixed.mcap', ['aorta/a/pub/imu_raw', 'aorta/b/pub/imu_raw'])


@pytest.mark.parametrize('invalid', ['', {}, ['bad']])
def test_malformed_success_payload_cannot_pass(monkeypatch, invalid):
    response = dict(status='SUCCESS', error_code=0, fault_info_array=invalid, versions=invalid)
    monkeypatch.setattr(aorta, 'call', lambda *args: response)
    assert online.check_error_status_online().status == CheckStatus.WARN
    assert online.check_anchor_version_online()[0].status == CheckStatus.WARN
