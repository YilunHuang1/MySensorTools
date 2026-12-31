#!/usr/bin/env python3
"""
MCAP UWB 处理工具（简洁版）

功能概述：
- 读取与现有格式一致的 MCAP（ROS2 CDR 序列化）UWB 消息
- 转换为 CSV，包含：时间戳、设备ID、X/Y/Z坐标、信号强度、常用UWB指标
- 支持基础的数据清洗（异常与缺失处理）与大文件的流式写入
- 提供简单CLI与日志输出，遵循PEP8与文档字符串规范

依赖：mcap pandas numpy
"""

from __future__ import annotations

import argparse
import configparser
import csv
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
from sensor_tools.uwb import (
    csv_output, detect_version_from_path, iter_uwb_rows, normalize_angle_for_version as normalize_angle,
)


# ---------------------- 日志配置 ----------------------

logger = logging.getLogger("mcap_to_csv")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)


# ---------------------- 角度与设备ID ----------------------

detect_device_id = detect_version_from_path


# ---------------------- 清洗配置 ----------------------

@dataclass
class CleanConfig:
    min_distance_m: float = 0.0
    max_distance_m: float = 50.0
    pos_confidence_min: int = 0
    drop_zero_distance: bool = False
    angle_normalize: bool = True
    rssi_clip_min: int = -100
    rssi_clip_max: int = 0
    topic: str = '/uwb/data'

    def __post_init__(self):
        if not np.isfinite([self.min_distance_m, self.max_distance_m]).all() or self.min_distance_m > self.max_distance_m:
            raise ValueError('invalid distance limits')
        if self.rssi_clip_min > self.rssi_clip_max or self.pos_confidence_min < 0:
            raise ValueError('invalid RSSI or confidence limits')
        if not self.topic.strip():
            raise ValueError('empty topic in [parse]')


def load_clean_config(cfg_path: Optional[Path]) -> CleanConfig:
    if cfg_path is None:
        return CleanConfig()
    cp = configparser.ConfigParser()
    with Path(cfg_path).open(encoding='utf-8-sig') as stream:
        cp.read_file(stream)
    section = cp["clean"] if "clean" in cp else {}
    return CleanConfig(
        topic=cp.get("parse", "topic", fallback="/uwb/data"),
        min_distance_m=float(section.get("min_distance_m", 0.0)),
        max_distance_m=float(section.get("max_distance_m", 50.0)),
        pos_confidence_min=int(section.get("pos_confidence_min", 0)),
        drop_zero_distance=cp.getboolean("clean", "drop_zero_distance", fallback=False),
        angle_normalize=cp.getboolean("clean", "angle_normalize", fallback=True),
        rssi_clip_min=int(section.get("rssi_clip_min", -100)),
        rssi_clip_max=int(section.get("rssi_clip_max", 0)),
    )


def _to_float(x: Any, default: float = float("nan")) -> float:
    """安全将任意值转换为 float；失败则返回默认值。"""
    try:
        return float(x)  # type: ignore[arg-type]
    except (ValueError, TypeError):
        return default


def clean_and_augment(rec: Dict[str, object], version: str, cfg: CleanConfig) -> Optional[Dict[str, object]]:
    """基础清洗与增强：
    - 角度统一与坐标计算
    - 距离范围与零值过滤
    - RSSI裁剪与聚合
    - 估计Z坐标：distance * sin(pitch)
    - 填补 distance/angle 缺失：优先使用 filtered
    返回 None 表示该记录被丢弃。
    """
    if cfg.pos_confidence_min > 0:
        confidence = _to_float(rec.get('pos_confidence'))
        if not np.isfinite(confidence) or confidence < cfg.pos_confidence_min:
            return None
    # 距离/角度填充
    dist = _to_float(rec.get("distance", np.nan))
    dist_f = _to_float(rec.get("distance_filtered", np.nan))
    ang = _to_float(rec.get("angle", np.nan))
    ang_f = _to_float(rec.get("angle_filtered", np.nan))
    pitch = _to_float(rec.get("pitch", 0.0), default=0.0)

    if np.isnan(dist) and not np.isnan(dist_f):
        dist = dist_f
    if np.isnan(ang) and not np.isnan(ang_f):
        ang = ang_f

    if cfg.angle_normalize:
        ang = normalize_angle(ang, version)
        ang_f = normalize_angle(ang_f, version)

    # 距离过滤
    if not np.isfinite(dist) or not np.isfinite(ang):
        return None
    if dist < cfg.min_distance_m:
        return None
    if dist > cfg.max_distance_m:
        return None
    if cfg.drop_zero_distance and abs(dist) < 1e-6:
        return None

    # 坐标（原始/滤波）
    ang_rad = np.radians(ang)
    raw_x = dist * np.cos(ang_rad)
    raw_y = dist * np.sin(ang_rad)

    filt_x = np.nan
    filt_y = np.nan
    if np.isfinite(dist_f) and np.isfinite(ang_f):
        ang_f_rad = np.radians(ang_f)
        filt_x = dist_f * np.cos(ang_f_rad)
        filt_y = dist_f * np.sin(ang_f_rad)

    # Z估计
    z_est = dist * np.sin(np.radians(pitch))

    # RSSI聚合
    rssi_val = rec.get("rssi", [])
    rssi_list: List[int] = []
    if isinstance(rssi_val, (list, tuple, bytes)):
        try:
            rssi_list = [int(v) for v in rssi_val]
        except (TypeError, ValueError):
            rssi_list = []
    rssi_list = [int(max(cfg.rssi_clip_min, min(cfg.rssi_clip_max, v))) for v in rssi_list]
    rssi_mean = float(np.mean(rssi_list)) if rssi_list else np.nan
    rssi_min = float(np.min(rssi_list)) if rssi_list else np.nan
    rssi_max = float(np.max(rssi_list)) if rssi_list else np.nan

    # 组合输出记录
    out = dict(rec)  # 保留原始字段
    out.update(
        {
            "distance": dist,
            "angle": ang,
            "angle_filtered": ang_f,
            "raw_x_m": raw_x,
            "raw_y_m": raw_y,
            "filtered_x_m": filt_x,
            "filtered_y_m": filt_y,
            "z_m_est": z_est,
            "rssi_mean": rssi_mean,
            "rssi_min": rssi_min,
            "rssi_max": rssi_max,
        }
    )
    return out


# ---------------------- MCAP -> CSV ----------------------

def iter_clean_records(mcap_file, topic_name, cfg):
    version = detect_version_from_path(mcap_file)
    for parsed in iter_uwb_rows(mcap_file, topic_name):
        parsed["device_id"] = version
        out = clean_and_augment(parsed, version, cfg)
        if out is not None:
            out["rssi"] = json.dumps(list(out.get("rssi") or []), ensure_ascii=False)
            yield out


def mcap_to_records(mcap_file: Path, topic_name="/uwb/data", cfg=None) -> List[Dict[str, Any]]:
    """Keep the list API for analysis callers. Both CLI spellings stream the same rows."""
    return list(iter_clean_records(mcap_file, topic_name, cfg or CleanConfig()))


def mcap_to_csv_stream(
    mcap_file: Path,
    output_csv: Path,
    topic_name: str = "/uwb/data",
    cfg: Optional[CleanConfig] = None,
    flush_every: int = 2000,
) -> None:
    """流式写出大文件，避免占用过多内存。"""
    cfg = cfg or CleanConfig()

    fieldnames = [
        # header & meta
        "stamp_sec",
        "stamp_nsec",
        "frame_id",
        "timestamp_sec",
        "device_id",
        # raw metrics
        "rssi_len",
        "pitch",
        "angle",
        "distance",
        "rssi",
        "angle_filtered",
        "distance_filtered",
        "pos_confidence",
        "has_living_body",
        "has_head_touch",
        # derived
        "raw_x_m",
        "raw_y_m",
        "filtered_x_m",
        "filtered_y_m",
        "z_m_est",
        "rssi_mean",
        "rssi_min",
        "rssi_max",
        # misc
        "message_count",
        "channel_topic",
        "timestamp_ns", "sync_cnt", "source_schema", "source_encoding",
        "log_time_ns", "publish_time_ns",
    ]

    if flush_every <= 0:
        raise ValueError("flush_every must be positive")
    written = 0
    with csv_output(mcap_file, output_csv) as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        for written, row in enumerate(iter_clean_records(mcap_file, topic_name, cfg), 1):
            writer.writerow(row)
            if written % flush_every == 0:
                stream.flush()
        if not written:
            raise ValueError("no valid ranging messages after filtering")
    logger.info("%d 条消息已保存到 %s", written, output_csv)


# ---------------------- CLI ----------------------

def main() -> int:
    parser = argparse.ArgumentParser(description="MCAP UWB 解析为CSV（含清洗与坐标）")
    parser.add_argument("mcap", help="输入MCAP文件路径")
    parser.add_argument("-o", "--output", help="输出CSV路径，省略则与输入同名")
    parser.add_argument("-t", "--topic", help="覆盖 [parse] topic，默认 /uwb/data")
    parser.add_argument("-c", "--config", help="配置文件路径config.ini")
    parser.add_argument("--stream", action="store_true", help="保留旧参数，现已默认流式写出")
    parser.add_argument("--flush-every", type=int, default=2000, help="流式模式下批量写出条数")

    args = parser.parse_args()
    mcap_path = Path(args.mcap)
    if not mcap_path.exists():
        logger.error("MCAP 文件不存在：%s", mcap_path)
        return 1

    cfg = load_clean_config(Path(args.config)) if args.config else CleanConfig()

    output = Path(args.output) if args.output else mcap_path.with_suffix(".csv")
    mcap_to_csv_stream(mcap_path, output, args.topic or cfg.topic, cfg, args.flush_every)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, configparser.Error) as error:
        logger.error("%s", error)
        raise SystemExit(1)
