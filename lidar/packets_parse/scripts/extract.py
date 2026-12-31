#!/usr/bin/env python3
"""Compatibility entry for extract_lidar_pcd.py --mcap FILE --output DIR."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from extract_lidar_pcd import main


if __name__ == '__main__':
    main()
