#!/usr/bin/env python3
"""UWB BLE bench for iPhone Qorvo Nearby Interaction (Linux BlueZ)."""
import argparse
import math


def main():
    parser = argparse.ArgumentParser(description='UWB BLE Ranging - Connect with iPhone Qorvo App')
    parser.add_argument('--port', type=str, default='/dev/ttyS7',
                        help='Serial port for UWB module (default: /dev/ttyS7)')
    parser.add_argument('--baudrate', type=int, default=115200,
                        help='Serial baudrate (default: 115200)')
    parser.add_argument('--no-csv', action='store_true',
                        help='Disable CSV logging (default: enabled)')
    parser.add_argument('--csv-path', type=str, default=None,
                        help='Custom CSV output path (default: uwb_log_<timestamp>.csv)')
    parser.add_argument('--summary-interval', type=float, default=3.0,
                        help='Periodic summary interval in seconds (default: 3.0)')
    parser.add_argument('--allow-device-control', action='store_true',
                        help='Allow BLE advertising and serial configuration on an isolated bench device')
    args = parser.parse_args()
    if not args.allow_device_control:
        parser.error('BLE advertising and serial configuration require --allow-device-control; isolate production services first')
    if not math.isfinite(args.summary_interval) or args.summary_interval <= 0 or args.baudrate <= 0:
        parser.error('summary-interval and baudrate must be positive')

    try:
        from ble_peripheral import run
    except ImportError as error:
        parser.exit(1, f'BLE requires Linux BlueZ, dbus-python, PyGObject and pyserial: {error}\n')
    run(args)


if __name__ == "__main__":
    main()
