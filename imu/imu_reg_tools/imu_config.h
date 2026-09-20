#pragma once
// ASM330LHH startup settings. No ROS/Aorta dependency; executed by the SPI owner.
// Register fields: ST ASM330LHH datasheet Rev 4, tables 38-58.
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <set>
#include <iomanip>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace imu_config {
using Registers = std::array<uint8_t, 6>;
constexpr std::array<uint8_t, 6> kAddresses{{0x10, 0x11, 0x13, 0x15, 0x16, 0x17}};
constexpr std::array<int, 5> kOdr{{52, 104, 208, 416, 833}};
constexpr std::array<int, 8> kDivisors{{4, 10, 20, 45, 100, 200, 400, 800}};
constexpr std::array<double, 4> kHpf{{0.016, 0.065, 0.260, 1.040}};
constexpr std::array<double, 4> kSettling{{45, 11, 3, 0.7}};
// Datasheet table 53 (not the interpolated values in the historical wiki).
constexpr double kGyroBandwidth[5][8] = {
    {16.7, 16.7, 16.7, 16.7, 16.7, 16.9, 13.4, 9.8},
    {33, 33, 33, 33, 34, 31, 19, 11.6},
    {67, 67, 67, 67, 62, 43, 23, 12.2},
    {133, 128, 112, 134, 86, 48, 24.6, 12.4},
    {222, 186, 140, 260, 96, 49, 25, 12.6}};

inline int OdrIndex(uint8_t ctrl) {
  const int index = (ctrl >> 4) - 3;
  if (index < 0 || index >= 5) throw std::runtime_error("ODR outside supported 52/104/208/416/833 Hz");
  return index;
}
inline int AccelRange(const Registers& r) {
  constexpr int values[] = {2, 16, 4, 8};
  return values[(r[0] >> 2) & 3];
}
inline int GyroRange(const Registers& r) {
  const unsigned fs = r[1] & 15;
  if (fs == 1) return 4000;
  if (fs == 2) return 125;
  if (fs & 3) throw std::runtime_error("conflicting gyro range bits");
  return 250 << (fs >> 2);
}
inline double AccelScale(const Registers& r) { return 0.061 * AccelRange(r) / 2; }
inline double GyroScale(const Registers& r) {
  return GyroRange(r) == 125 ? 4.37 : 8.75 * GyroRange(r) / 250;
}
inline int SampleHz(const Registers& r) {
  // Driver/VQF rate is distinct from chip ODR. Preserve the original 100 Hz
  // readout except when one sensor is 52 Hz, which needs a 50 Hz readout.
  return OdrIndex(r[0]) == 0 || OdrIndex(r[1]) == 0 ? 50 : 100;
}
inline void Validate(const Registers& r) {
  OdrIndex(r[0]); OdrIndex(r[1]); GyroRange(r);
  if (r[0] & 1) throw std::runtime_error("CTRL1_XL reserved bit set");
  if (r[5] & 0x14) throw std::runtime_error("accelerometer HP/reference path active; LPF tuning requires low-pass path");
}
inline std::map<std::string, std::string> Values(const Registers& r) {
  Validate(r);
  std::ostringstream hp; hp << std::fixed << std::setprecision(3) << kHpf[(r[4] >> 4) & 3];
  return {{"accel-odr", std::to_string(kOdr[OdrIndex(r[0])])},
          {"gyro-odr", std::to_string(kOdr[OdrIndex(r[1])])},
          {"accel-range", std::to_string(AccelRange(r))},
          {"gyro-range", std::to_string(GyroRange(r))},
          {"accel-lpf", r[0] & 2 ? "on" : "off"},
          {"accel-lpf-div", std::to_string(kDivisors[r[5] >> 5])},
          {"gyro-lpf", r[2] & 2 ? "on" : "off"},
          {"gyro-lpf-ftype", std::to_string(r[3] & 7)},
          {"gyro-hpf", r[4] & 0x40 ? "on" : "off"},
          {"gyro-hpf-hz", hp.str()}};
}
inline int Integer(const std::string& text) {
  if (text.empty() || text.find_first_not_of("0123456789") != std::string::npos)
    throw std::runtime_error("expected a nonnegative integer: " + text);
  return std::stoi(text);
}
inline bool Enabled(const std::string& value) {
  if (value == "on") return true;
  if (value == "off") return false;
  throw std::runtime_error("expected on or off");
}
inline void Set(Registers& r, const std::string& key, const std::string& value) {
  auto bits = [&](int index, uint8_t mask, uint8_t v) {
    r[index] = (r[index] & ~mask) | v;
  };
  if (key == "accel-odr" || key == "gyro-odr") {
    const int hz = Integer(value);
    for (int i = 0; i < 5; ++i) if (kOdr[i] == hz) {
      bits(key == "accel-odr" ? 0 : 1, 0xf0, (i + 3) << 4); return;
    }
  } else if (key == "accel-range") {
    const int range = Integer(value);
    const int ranges[] = {2, 16, 4, 8};
    for (int i = 0; i < 4; ++i) if (ranges[i] == range) { bits(0, 0x0c, i << 2); return; }
  } else if (key == "gyro-range") {
    const int range = Integer(value);
    const int ranges[] = {125, 250, 500, 1000, 2000, 4000};
    const int codes[] = {2, 0, 4, 8, 12, 1};
    for (int i = 0; i < 6; ++i) if (ranges[i] == range) { bits(1, 15, codes[i]); return; }
  } else if (key == "accel-lpf") { bits(0, 2, Enabled(value) ? 2 : 0); return;
  } else if (key == "gyro-lpf") { bits(2, 2, Enabled(value) ? 2 : 0); return;
  } else if (key == "gyro-hpf") { bits(4, 0x40, Enabled(value) ? 0x40 : 0); return;
  } else if (key == "accel-lpf-div") {
    const int divisor = Integer(value);
    for (int i = 0; i < 8; ++i) if (kDivisors[i] == divisor) { bits(5, 0xe0, i << 5); return; }
  } else if (key == "gyro-lpf-ftype") {
    const int ftype = Integer(value);
    if (ftype < 8) { bits(3, 7, ftype); return; }
  } else if (key == "gyro-hpf-hz") {
    size_t used = 0; const double hz = std::stod(value, &used);
    if (used == value.size() && std::isfinite(hz))
      for (int i = 0; i < 4; ++i) if (std::abs(hz - kHpf[i]) < 1e-9) { bits(4, 0x30, i << 4); return; }
  }
  throw std::runtime_error("unsupported parameter/value: " + key + "=" + value);
}
inline std::string Config(const Registers& r) {
  std::ostringstream out; out << "IMU_CONFIG_V1\n";
  for (const auto& item : Values(r)) out << item.first << '=' << item.second << '\n';
  return out.str();
}
inline std::string Show(const Registers& r) {
  std::ostringstream out; out << Config(r);
  out << "driver-sample-hz=" << SampleHz(r) << "\nvqf-step-s=" << 1.0 / SampleHz(r) << '\n';
  out << "accel-lpf-cutoff-hz=" << double(kOdr[OdrIndex(r[0])]) / ((r[0] & 2) ? kDivisors[r[5] >> 5] : 2) << '\n';
  out << "gyro-lpf1-bandwidth-hz=";
  if (r[2] & 2) out << kGyroBandwidth[OdrIndex(r[1])][r[3] & 7];
  else out << "disabled";
  out << '\n';
  out << "gyro-hpf-settling-s=" << ((r[4] & 0x40) ? kSettling[(r[4] >> 4) & 3] : 0) << '\n';
  for (size_t i = 0; i < r.size(); ++i)
    out << "reg-0x" << std::hex << int(kAddresses[i]) << "=0x" << int(r[i]) << '\n';
  return out.str();
}

// Configuration is opt-in. Missing/invalid explicitly selected files are fatal;
// silently running a baseline instead would invalidate an A/B experiment.
inline Registers Load(const std::string& path) {
  Registers result{{0x48, 0x40, 0, 0, 0, 0}};
  if (path.empty()) return result;
  std::ifstream file(path);
  if (!file) throw std::runtime_error("cannot open IMU config: " + path);
  std::set<std::string> seen;
  std::string line;
  int number = 0;
  while (std::getline(file, line)) {
    if (++number > 100 || line.size() > 256) throw std::runtime_error("IMU config too large");
    line = line.substr(0, line.find('#'));
    const auto begin = line.find_first_not_of(" \t\r");
    if (begin == std::string::npos) continue;
    line = line.substr(begin, line.find_last_not_of(" \t\r") - begin + 1);
    const auto equals = line.find('=');
    if (equals == std::string::npos) throw std::runtime_error("expected IMU parameter=value");
    auto trim = [](const std::string& text) {
      const auto first = text.find_first_not_of(" \t\r");
      return first == std::string::npos ? std::string() : text.substr(first, text.find_last_not_of(" \t\r") - first + 1);
    };
    const auto key = trim(line.substr(0, equals));
    if (!seen.insert(key).second) throw std::runtime_error("duplicate IMU parameter: " + key);
    Set(result, key, trim(line.substr(equals + 1)));
  }
  if (!file.eof() || seen.empty()) throw std::runtime_error("empty or unreadable IMU config");
  Validate(result);
  return result;
}
}  // namespace imu_config
