"""Read text/YAML calibration and visualize the remapped valid pixel area."""
import argparse
from pathlib import Path
import re

import cv2
import numpy as np
import yaml

from sensor_tools.calibration import cameras, load
from sensor_tools.images import save_image

COEFFICIENTS = {
    'radial_tangential': ('k1', 'k2', 'p1', 'p2', 'k3', 'k4', 'k5', 'k6'),
    'equidistant': ('k1', 'k2', 'k3', 'k4'),
}


def parse_calibration(path, model):
    path = Path(path)
    result = {'common': {}, 'cams': {}}
    if path.suffix.lower() in ('.yaml', '.yml'):
        for label, camera in cameras(load(path)).items():
            if camera['model'] != model:
                raise ValueError(f"{label}: expected {model}, got {camera['model']}")
            matrix = camera['K']
            values = dict(zip(COEFFICIENTS[model], camera['D']))
            values.update(fx=matrix[0, 0], fy=matrix[1, 1], cx=matrix[0, 2], cy=matrix[1, 2],
                          imageWidth=camera['width'], imageHeight=camera['height'])
            result['cams'][label] = values
        return result

    number = re.compile(r'[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?')
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        key, _, raw = line.partition('=')
        key = key.strip()
        match = number.search(raw)
        if not match:
            continue
        value = float(match[0])
        if key.startswith('CAM'):
            label, _, name = key.partition('_')
            if not name:
                raise ValueError(f'invalid camera field: {key}')
            result['cams'].setdefault(label, {})[name] = value
        else:
            result['common'][key] = value
    return result


def visualize(label, params, common, output_dir, model):
    if not isinstance(label, str) or not label or '/' in label or '\\' in label:
        raise ValueError('camera label must be a simple file name')
    width, height = (int(params.get(key, common.get(key, 0))) for key in ('imageWidth', 'imageHeight'))
    if width <= 0 or height <= 0:
        raise ValueError('calibration must contain explicit image dimensions')
    try:
        fx, fy, cx, cy = (params[key] for key in ('fx', 'fy', 'cx', 'cy'))
    except KeyError as error:
        raise ValueError(f'{label}: missing intrinsic {error}') from error
    matrix = np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1]], dtype=float)
    distortion = np.array([params.get(key, 0) for key in COEFFICIENTS[model]], dtype=float)
    if not np.isfinite(matrix).all() or not np.isfinite(distortion).all() or min(fx, fy) <= 0:
        raise ValueError(f'{label}: invalid intrinsics or distortion')
    size = (width, height)
    if model == 'equidistant':
        rotation = np.eye(3)
        adjusted = cv2.fisheye.estimateNewCameraMatrixForUndistortRectify(
            matrix, distortion, size, rotation, balance=1.0, new_size=size)
        maps = cv2.fisheye.initUndistortRectifyMap(matrix, distortion, rotation, adjusted, size, cv2.CV_16SC2)
        suffix = 'Fisheye_Distortion_Ring'
    else:
        adjusted, _ = cv2.getOptimalNewCameraMatrix(matrix, distortion, size, alpha=1, newImgSize=size)
        maps = cv2.initUndistortRectifyMap(matrix, distortion, None, adjusted, size, cv2.CV_16SC2)
        suffix = 'Distortion_Ring'
    white = np.full((height, width), 255, dtype=np.uint8)
    output = Path(output_dir) / f'{label}_{suffix}.png'
    save_image(output, cv2.remap(white, *maps, interpolation=cv2.INTER_LINEAR))
    print(f'{label} ({model}, {width}x{height}) -> {output}')


def run(model):
    parser = argparse.ArgumentParser(description=f'Visualize {model} distortion rings')
    parser.add_argument('input_file', type=Path, help='Calibration text or YAML')
    parser.add_argument('-o', '--output-dir', type=Path, default=Path('.'))
    args = parser.parse_args()
    try:
        data = parse_calibration(args.input_file, model)
        if not data['cams']:
            raise ValueError('no camera parameters found')
        for label, camera in data['cams'].items():
            visualize(label, camera, data['common'], args.output_dir, model)
    except (OSError, ValueError, KeyError, TypeError, cv2.error, yaml.YAMLError) as error:
        parser.exit(1, f'error: {error}\n')
