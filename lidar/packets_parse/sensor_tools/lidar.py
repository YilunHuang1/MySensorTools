"""Transport adapter for raw LiDAR packets; protocol decoding stays in the tools."""
from dataclasses import dataclass
import struct
from .mcap import iter_records, source_time_ns
from .flatbuffer import DecodeError


def _build_crc32_mpeg2_table():
    table = []
    for i in range(256):
        crc = i << 24
        for _ in range(8):
            if crc & 0x80000000:
                crc = ((crc << 1) ^ 0x04C11DB7) & 0xFFFFFFFF
            else:
                crc = (crc << 1) & 0xFFFFFFFF
        table.append(crc)
    return table


_CRC32_MPEG2_TABLE = _build_crc32_mpeg2_table()


def crc32_mpeg2(data: bytes, length: int) -> int:
    crc = 0xFFFFFFFF
    table = _CRC32_MPEG2_TABLE
    for i in range(length):
        crc = ((crc << 8) ^ table[((crc >> 24) ^ data[i]) & 0xFF]) & 0xFFFFFFFF
    return crc


def calibration_degrees(path):
    # Realtime packet diagnostics do not require NumPy.
    import numpy as np

    angles = np.loadtxt(path, delimiter=',', ndmin=2)
    if angles.shape != (16, 2) or not np.isfinite(angles).all():
        raise ValueError('WLR-722Z calibration requires 16 finite vertical/horizontal pairs')
    return angles[:, 0], angles[:, 1]


def load_angle_calibration(path):
    """Preserve the decoder's truncation to integer millidegrees."""
    vertical, horizontal = calibration_degrees(path)
    return [int(v * 1000) for v in vertical], [int(h * 1000) for h in horizontal]


def parse_vanjee_packet_cdr(raw_data):
    """Legacy helper for a little-endian ROS Header followed by uint8[] data."""
    if len(raw_data) < 20:
        return None
    frame_id_size = struct.unpack_from('<I', raw_data, 12)[0]
    offset = (16 + frame_id_size + 3) & ~3
    if offset + 4 > len(raw_data):
        return None
    length = struct.unpack_from('<I', raw_data, offset)[0]
    start = offset + 4
    if start + length > len(raw_data):
        return None
    return raw_data[start:start + length]


@dataclass(frozen=True)
class PacketMessage:
    data: bytes
    publish_time: int
    log_time: int
    source_time: int
    topic: str


class PacketStream:
    """Reassemble serial hardware packets across MCAP/Aorta message boundaries.

    A transport message is an arbitrary serial read (often 1024 bytes), not a
    hardware packet boundary. A final incomplete packet is retained in pending.
    """
    def __init__(self):
        self.pending = bytearray()
        self.discarded_bytes = 0

    def feed(self, chunk):
        self.pending.extend(chunk)
        output = []
        while len(self.pending) >= 2:
            if self.pending[:2] == b'\xee\xdd':
                kind, length = 'fault', 41
            elif self.pending[:2] == b'\xee\xff':
                if len(self.pending) < 6:
                    break
                dtype = self.pending[5]
                if dtype not in (0, 1):
                    self.discarded_bytes += 1
                    del self.pending[0]
                    continue
                kind, length = ('pointcloud', 80) if dtype == 0 else ('imu', 34)
            else:
                self.discarded_bytes += 1
                del self.pending[0]
                continue
            if len(self.pending) < length:
                break
            output.append((kind, bytes(self.pending[:length])))
            del self.pending[:length]
        return output


def extract_sub_packets(data):
    """Return point packets from one complete buffer, or use PacketStream for fragments."""
    # The MCAP adapter usually supplies exactly one reassembled packet.
    if len(data) == 80 and data[:2] == b'\xee\xff' and data[5] == 0:
        return [('pointcloud', bytes(data))]
    return [(kind, packet) for kind, packet in PacketStream().feed(data) if kind == 'pointcloud']


def iter_packet_messages(path, topic='/lidar_packets'):
    streams = {}
    for record in iter_records(path, [topic]):
        value = record.data.get('data')
        if not isinstance(value, (bytes, bytearray, list, tuple)):
            raise DecodeError(f'{record.topic}: schema {record.schema_name} has no byte data field')
        try:
            data = bytes(value)
        except (ValueError, TypeError) as error:
            raise DecodeError('invalid LiDAR byte sequence') from error
        if not data:
            raise DecodeError(f'{record.topic}: empty LiDAR packet')
        if record.topic not in streams:
            streams[record.topic] = PacketStream()
        stream = streams[record.topic]
        for _, packet in stream.feed(data):
            yield PacketMessage(packet, record.publish_time_ns, record.log_time_ns,
                                source_time_ns(record.data, record.publish_time_ns), record.topic)


class ResolutionTracker:
    """Require 300 consecutive packets before locking/changing angular resolution."""
    def __init__(self, stable_packets=300):
        if stable_packets < 1:
            raise ValueError('stable_packets must be positive')
        self.threshold = stable_packets
        self.candidate = None
        self.count = 0
        self.locked = None

    def update(self, resolution):
        if resolution not in (60, 120):
            raise ValueError('expected 60 or 120 hundredths of a degree')
        if resolution == self.candidate:
            self.count += 1
        else:
            self.candidate, self.count = resolution, 1
        if self.count >= self.threshold:
            self.locked = resolution
        return self.locked if self.locked is not None else resolution
