#!/usr/bin/env python3
"""Analyze ROS CDR and Aorta FlatBuffers IMU/log topics in MCAP.

Values retain producer units. Four-legged /imu_raw uses g and degrees/s;
other topics must be checked against their producer before choosing thresholds.
"""

from __future__ import annotations

import argparse
import math
import heapq
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Iterable

from sensor_tools.mcap import iter_records, imu_fields, log_entries, log_level_name, open_messages


CST = timezone(timedelta(hours=8))


@dataclass(frozen=True)
class ImuSample:
    topic: str
    log_time_ns: int
    header_time_ns: int
    frame_id: str
    acceleration: tuple[float, float, float]
    angular_velocity: tuple[float, float, float]

    @property
    def acc_norm(self) -> float:
        return math.sqrt(sum(axis * axis for axis in self.acceleration))


@dataclass(frozen=True)
class LogRecord:
    topic: str
    log_time_ns: int
    stamp_ns: int
    level: int
    name: str
    message: str
    file: str
    function: str
    line: int


def parse_cst_time(value: str) -> int:
    normalized = value.strip()
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y%m%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y%m%d %H:%M:%S"):
        try:
            stamp = datetime.strptime(normalized, fmt).replace(tzinfo=CST)
            return int(stamp.replace(microsecond=0).timestamp()) * 1_000_000_000 + stamp.microsecond * 1000
        except ValueError:
            pass
    raise ValueError(f"unsupported time format: {value!r}")


def format_cst(ns: int) -> str:
    sec, nanos = divmod(ns, 1_000_000_000)
    return datetime.fromtimestamp(sec, tz=CST).strftime("%Y-%m-%d %H:%M:%S") + f".{nanos // 1_000_000:03d}"


def time_range(args):
    if args.center:
        if not math.isfinite(args.window_seconds) or args.window_seconds <= 0:
            raise ValueError('window-seconds must be finite and positive')
        center = parse_cst_time(args.center)
        window = int(args.window_seconds * 1e9)
        return center - window, center + window
    start = parse_cst_time(args.start) if args.start else None
    end = parse_cst_time(args.end) if args.end else None
    if start is not None and end is not None and start >= end:
        raise ValueError('start must be earlier than end')
    return start, end


def topic_names(value):
    names = list(dict.fromkeys(part.strip() for part in value.split(',') if part.strip()))
    if not names:
        raise ValueError('at least one topic is required')
    return names


def iter_imu_samples(
    mcap_path: Path,
    topics: Iterable[str] | None = None,
    start_time_ns: int | None = None,
    end_time_ns: int | None = None,
) -> Iterable[ImuSample]:
    for record in iter_records(mcap_path, topics, start_time_ns, end_time_ns):
        header_ns, frame_id, angular_velocity, acceleration = imu_fields(record)
        yield ImuSample(record.topic, record.log_time_ns, header_ns, frame_id,
                        acceleration, angular_velocity)


def iter_log_records(
    mcap_path: Path,
    topics: Iterable[str] | None = None,
    start_time_ns: int | None = None,
    end_time_ns: int | None = None,
) -> Iterable[LogRecord]:
    for record in iter_records(mcap_path, topics, start_time_ns, end_time_ns):
        for stamp_ns, level, name, message, file, function, line in log_entries(record):
            yield LogRecord(record.topic, record.log_time_ns, stamp_ns, level,
                            name, message, file, function, line)


def list_topics(mcap_path: Path) -> int:
    with open_messages(mcap_path) as (reader, summary):
        names = {}
        counts = Counter()
        start = end = None
        if summary:
            for channel in summary.channels.values():
                schema = summary.schemas.get(channel.schema_id)
                names[channel.id] = (channel.topic, schema.name if schema else str(channel.schema_id))
        if names and summary.statistics:
            counts.update(summary.statistics.channel_message_counts)
            start, end = summary.statistics.message_start_time, summary.statistics.message_end_time
        else:
            for schema, channel, message in reader.iter_messages(log_time_order=False):
                names[channel.id] = (channel.topic, schema.name if schema else str(channel.schema_id))
                counts[channel.id] += 1
                start = message.log_time if start is None else min(start, message.log_time)
                end = message.log_time if end is None else max(end, message.log_time)
        print("Channels:")
        for channel_id, (topic, schema_name) in sorted(names.items()):
            print(f"{channel_id:3d} {topic:36s} {schema_name:28s} {counts[channel_id]}")
        if start is not None and sum(counts.values()):
            print(f"\nRange CST: {format_cst(start)} -> {format_cst(end)}")
        print(f"Messages: {sum(counts.values())}")
    return 0 if names else 1


def analyze(args: argparse.Namespace) -> int:
    mcap_path = Path(args.mcap)
    topics = topic_names(args.topics)
    start_ns, end_ns = time_range(args)
    if not (0 <= args.min_norm <= args.max_norm < math.inf):
        raise ValueError('expected finite ordered nonnegative norm limits')
    if args.nearest < 0 or args.bad_limit < 0:
        raise ValueError('nearest and bad-limit must be nonnegative')

    total_samples = 0
    print("Units: unchanged from producer; norm thresholds use those same units.")
    for topic in topics:
        samples = list(iter_imu_samples(mcap_path, [topic], start_ns, end_ns))
        if not samples:
            print(f"\n{topic}: no samples")
            continue

        total_samples += len(samples)
        norms = [sample.acc_norm for sample in samples]
        if not all(map(math.isfinite, norms)):
            raise ValueError(f'{topic}: non-finite acceleration norm')
        low, high = min(range(len(samples)), key=norms.__getitem__), max(range(len(samples)), key=norms.__getitem__)
        bad = [sample for sample, norm in zip(samples, norms) if not args.min_norm <= norm <= args.max_norm]
        norms.sort()
        percentiles = ' '.join(f'p{pct}={norms[round((len(norms) - 1) * pct / 100)]:.6f}'
                               for pct in (1, 5, 50, 95, 99))
        print(f"\n{topic}")
        print(f"  samples: {len(samples)}")
        print(f"  norm: min={norms[0]:.6f} {percentiles} max={norms[-1]:.6f}")
        print(f"  bad_count: {len(bad)} using [{args.min_norm}, {args.max_norm}]")
        print_sample("  min", samples[low])
        print_sample("  max", samples[high])

        if args.center:
            center_ns = parse_cst_time(args.center)
            nearest = heapq.nsmallest(args.nearest, samples, key=lambda item: abs(item.log_time_ns - center_ns))
            print(f"  nearest_to_center:")
            for sample in nearest:
                print_sample("   ", sample)

        if bad:
            print(f"  first_bad:")
            for sample in bad[: args.bad_limit]:
                print_sample("   ", sample)

    if args.include_logs:
        print_logs(args, mcap_path, start_ns, end_ns)

    return 0 if total_samples else 1


def logs(args: argparse.Namespace) -> int:
    mcap_path = Path(args.mcap)
    start_ns, end_ns = time_range(args)
    return 0 if print_logs(args, mcap_path, start_ns, end_ns) else 1


def print_logs(
    args: argparse.Namespace,
    mcap_path: Path,
    start_ns: int | None,
    end_ns: int | None,
) -> int:
    log_topics = topic_names(args.log_topics)
    keywords = [item.strip() for item in args.log_keywords.split(",") if item.strip()]
    records = iter_log_records(mcap_path, log_topics, start_ns, end_ns)
    if keywords:
        lowered = [item.lower() for item in keywords]
        records = (record for record in records
                   if any(k in record.message.lower() or k in record.name.lower() for k in lowered))

    def order(record):
        return record.stamp_ns, record.topic, record.log_time_ns

    # A limited log preview need not keep every matching batch in memory.
    records = heapq.nsmallest(args.log_limit, records, key=order) if args.log_limit else sorted(records, key=order)

    print("\nlogs")
    print(f"  topics: {','.join(log_topics)}")
    print(f"  records: {len(records)}")
    if keywords:
        print(f"  keywords: {','.join(keywords)}")

    for record in records:
        print_log_record("   ", record)
    return len(records)


def print_sample(prefix: str, sample: ImuSample) -> None:
    ax, ay, az = sample.acceleration
    gx, gy, gz = sample.angular_velocity
    print(
        f"{prefix} log={format_cst(sample.log_time_ns)} "
        f"header={format_cst(sample.header_time_ns)} frame={sample.frame_id} "
        f"acc=({ax:.6f},{ay:.6f},{az:.6f}) norm={sample.acc_norm:.6f} "
        f"gyr=({gx:.6f},{gy:.6f},{gz:.6f})"
    )


def print_log_record(prefix: str, record: LogRecord) -> None:
    location = ""
    if record.file:
        location = f" {record.file}:{record.line}"
    print(
        f"{prefix}{record.topic} stamp={format_cst(record.stamp_ns)} "
        f"log={format_cst(record.log_time_ns)} [{log_level_name(record.level)}] "
        f"[{record.name}]{location} {record.message}"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    topics_parser = subparsers.add_parser("topics", help="List MCAP channels and message counts")
    topics_parser.add_argument("mcap")
    topics_parser.set_defaults(func=lambda args: list_topics(Path(args.mcap)))

    analyze_parser = subparsers.add_parser("analyze", help="Analyze sensor_msgs/Imu topics")
    analyze_parser.add_argument("mcap")
    analyze_parser.add_argument("--topics", default="/imu_raw,/imu_raw_x5,/lidar_imu")
    analyze_parser.add_argument("--min-norm", type=float, default=0.1)
    analyze_parser.add_argument("--max-norm", type=float, default=50.0)
    analyze_parser.add_argument("--nearest", type=int, default=12)
    analyze_parser.add_argument("--bad-limit", type=int, default=20)
    analyze_parser.add_argument("--include-logs", action=argparse.BooleanOptionalAction, default=True)
    analyze_parser.set_defaults(func=analyze)

    logs_parser = subparsers.add_parser("logs", help="Decode rcl_interfaces/msg/Log topics")
    logs_parser.add_argument("mcap")
    logs_parser.set_defaults(func=logs)

    for command, limit in [(analyze_parser, 80), (logs_parser, 120)]:
        command.add_argument("--start", help="CST start, inclusive, e.g. 2026-05-13 14:24:52.240")
        command.add_argument("--end", help="CST end, exclusive")
        command.add_argument("--center", help="CST center, overrides --start/--end")
        command.add_argument("--window-seconds", type=float, default=2.0)
        command.add_argument("--log-topics", default="/x5/vlog,/s100/vlog")
        command.add_argument("--log-keywords", default="")
        command.add_argument("--log-limit", type=int, default=limit, help="0 prints all matching logs")

    args = parser.parse_args()
    if getattr(args, "log_limit", 0) < 0:
        parser.error("log-limit must be nonnegative")
    try:
        return args.func(args)
    except (OSError, ValueError) as error:
        parser.exit(1, f"error: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
