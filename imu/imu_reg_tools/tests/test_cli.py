#!/usr/bin/env python3
"""Compile and test a copied tool folder without a robot or repository install."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='imu-test-', dir='/tmp') as directory:
    folder = Path(directory)
    for path in ROOT.glob('*.h'):
        shutil.copyfile(path, folder / path.name)
    shutil.copyfile(ROOT / 'imu_reg_tool.cpp', folder / 'imu_reg_tool.cpp')
    shutil.copytree(ROOT / 'tests', folder / 'tests')
    compiler = os.environ.get('CXX', 'c++')
    for source, target in [('imu_reg_tool.cpp', 'client'), ('tests/test_tuning.cpp', 'unit'), ('tests/fake_driver.cpp', 'server')]:
        subprocess.run([compiler, '-std=c++17', '-Wall', '-Wextra', '-Werror', '-O2', source, '-o', target], cwd=folder, check=True)
    subprocess.run([str(folder / 'unit')], check=True)
    endpoint = str(folder / 'tuning.sock')
    def call(*args, success=True):
        result = subprocess.run([str(folder / 'client'), '--socket', endpoint, *args], capture_output=True, text=True, timeout=5)
        assert (result.returncode == 0) == success, (args, result.stdout, result.stderr)
        return result.stdout
    call('show', success=False)  # Old/unavailable driver must never fall back to SPI.
    server = subprocess.Popen([str(folder / 'server'), endpoint])
    try:
        for _ in range(100):
            if Path(endpoint).exists(): break
            time.sleep(.01)
        assert 'accel-odr=104' in call('show')
        baseline = str(folder / 'baseline.conf')
        call('save', baseline)
        call('save', baseline, success=False)
        assert 'driver-sample-hz=50' in call('odr', 'both', '52')
        assert 'gyro-range=1000' in call('set', 'gyro-range', '1000')
        assert 'accel-range=8' in call('set', 'accel-range', '8')
        call('set', 'gyro-hpf', 'on')
        assert 'gyro-hpf-settling-s=45' in call('show')
        call('restore', baseline)
        assert 'driver-sample-hz=100' in call('show')
        restored = str(folder / 'restored.conf'); call('save', restored)
        assert Path(baseline).read_bytes() == Path(restored).read_bytes()
        Path(restored).write_text('IMU_CONFIG_V1\naccel-odr=52\n')
        call('restore', restored, success=False)
        call('set', 'gyro-lpf-ftype', '8', success=False)
        assert 'accel-odr=104' in call('show')
        conflict = subprocess.run([str(folder / 'server'), endpoint], capture_output=True, timeout=5)
        assert conflict.returncode != 0
        assert 'accel-odr=104' in call('show')
    finally:
        server.terminate(); server.wait(timeout=5)
    # A terminated owner's stale endpoint can be safely reclaimed.
    server = subprocess.Popen([str(folder / 'server'), endpoint])
    try:
        time.sleep(.05)
        assert 'gyro-range=250' in call('show')
    finally:
        server.terminate(); server.wait(timeout=5)
print('Copied-folder CLI, save/restore, unavailable driver and socket lifecycle passed')
