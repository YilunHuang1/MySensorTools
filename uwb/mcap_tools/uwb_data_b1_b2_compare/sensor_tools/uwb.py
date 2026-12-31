"""Shared UWB MCAP-to-CSV contract for historical and current recordings."""
import argparse
from contextlib import contextmanager
import os
import re
import tempfile
from pathlib import Path


def parse_truth_from_filename(filename):
    """Read cm, degrees and cm only from the four-field test-bench convention."""
    name = Path(filename).name
    number = r'(-?\d+(?:\.\d+)?)'
    match = re.fullmatch(rf'{number}_{number}_{number}_-?\d+\.mcap', name)
    if not match:
        raise ValueError(f'expected distance_angle_height_index.mcap: {name}')
    return tuple(float(value) if '.' in value else int(value) for value in match.groups())


def angle_signed_diff_vec(measured_deg, truth_deg):
    """Shortest signed difference in degrees, in [-180, 180)."""
    import numpy as np
    return (np.asarray(measured_deg, dtype=float) - truth_deg + 180.0) % 360.0 - 180.0


def detect_version_from_path(path):
    """Use explicit dataset labels only. Dates and counters are not firmware versions."""
    name = str(path).lower()
    labels = {
        '007': ('007', 'uwb_b1_07'),
        '062': ('062', 'close_62', 'uwb_b2_62'),
    }
    matches = [key for key, tags in labels.items()
               if any(re.search(r'(?<![a-z0-9])' + tag + r'(?![a-z0-9])', name) for tag in tags)]
    return matches[0] if len(matches) == 1 else 'unknown'


@contextmanager
def csv_output(source, output):
    """Leave the recording and last good export intact on conversion errors."""
    source, output = Path(source), Path(output)
    if output.resolve() == source.resolve() or (output.exists() and output.samefile(source)):
        raise ValueError('CSV output must differ from the input recording')
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.uwb-', dir=output.parent)
    try:
        with os.fdopen(fd, 'w', newline='', encoding='utf-8') as stream:
            yield stream
        Path(name).replace(output)
    finally:
        Path(name).unlink(missing_ok=True)


def normalize_angle_for_version(angle_deg, version='unknown'):
    # Both signed and unsigned degree conventions share the same circular domain.
    return float(angle_deg) % 360.0


def iter_uwb_rows(path, topic='/uwb/data'):
    from .mcap import iter_records, uwb_fields
    for count, record in enumerate(iter_records(path, [topic]), 1):
        result = uwb_fields(record)
        result.update(message_count=count, channel_topic=record.topic)
        yield result


def mcap_to_dataframe(mcap_file, topic_name='/uwb/data'):
    import numpy as np
    import pandas as pd
    frame = pd.DataFrame.from_records(iter_uwb_rows(mcap_file, topic_name))
    if frame.empty:
        return frame
    for prefix, angle, distance in [('raw', 'angle', 'distance'),
                                    ('filtered', 'angle_filtered', 'distance_filtered')]:
        frame[angle] = frame[angle].astype(float) % 360.0
        radians = np.radians(frame[angle].to_numpy())
        frame[f'{prefix}_x_m'] = frame[distance] * np.cos(radians)
        frame[f'{prefix}_y_m'] = frame[distance] * np.sin(radians)
    return frame


def main():
    parser = argparse.ArgumentParser(description='Convert ROS CDR or Aorta UWB MCAP to CSV')
    parser.add_argument('mcap_file')
    parser.add_argument('-o', '--output')
    parser.add_argument('-t', '--topic', default='/uwb/data', help='logical topic or exact recorded channel')
    args = parser.parse_args()
    try:
        frame = mcap_to_dataframe(Path(args.mcap_file), args.topic)
        if frame.empty:
            raise ValueError('no matching UWB messages')
        output = Path(args.output) if args.output else Path(args.mcap_file).with_suffix('.csv')
        with csv_output(args.mcap_file, output) as stream:
            frame.to_csv(stream, index=False)
        print(f'{len(frame)} messages -> {output}')
    except (OSError, ValueError) as error:
        parser.exit(1, f'error: {error}\n')
    return 0
