#!/usr/bin/env bash
# Only simulated devices are used. Never run the SPI clients against /dev/spidev* here.
set -euo pipefail
cd "$(dirname -- "$0")/.."
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
compiler=("${CXX:-c++}" -std=c++17 -Wall -Wextra -Werror -O2)
for target in imu_read imu_diag imu_config_check imu_reg_tool; do
    "${compiler[@]}" "$target.cpp" -o "$build/$target"
done
"$build/imu_config_check" imu_startup.conf
"${compiler[@]}" tests/test_startup_config.cpp -o "$build/config"
"$build/config" "$build/example.conf"
"${compiler[@]}" tests/test_diag_odr.cpp -Wl,--wrap=ioctl -o "$build/odr"
"$build/odr"
python3 tests/test_cli.py
if [[ -n "${VQF_ROOT:-}" ]]; then
    "${compiler[@]}" -I"$VQF_ROOT" tests/test_vqf.cpp "$VQF_ROOT/vqf/vqf/cpp/vqf.cpp" -o "$build/vqf"
    "$build/vqf"
else
    echo "VQF_ROOT unset, skipping external VQF integration test."
fi
