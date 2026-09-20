#include "../imu_tuning.h"
#include <cassert>
#include <iostream>
using namespace imu_tuning;
struct Device {
  std::array<uint8_t, 256> bytes{};
  int writes = 0, fail_write = 0, ignore_write = 0;
  bool permanent_failure = false, fail_read = false;
  Device() { bytes[0xf] = 0x6b; bytes[0x10] = 0x48; bytes[0x11] = 0x40; bytes[0x12] = 0x44; }
  Controller controller() {
    return Controller([this](uint8_t r, uint8_t& v) { v = bytes[r]; return !fail_read; },
                      [this](uint8_t r, uint8_t v) {
                        ++writes;
                        if (writes == ignore_write) return true;
                        if (fail_write && (writes == fail_write || (permanent_failure && writes >= fail_write))) return false;
                        bytes[r] = v; return true;
                      });
  }
};
int main() {
  int checked = 0;
  for (int accel : kOdr) for (int gyro : kOdr) {
    Device d; auto c = d.controller();
    auto response = c.Execute("IMU_TUNE_V1 set accel-odr=" + std::to_string(accel) + " gyro-odr=" + std::to_string(gyro));
    assert(response.rfind("OK", 0) == 0);
    auto r = c.ReadAll();
    assert(kOdr[OdrIndex(r[0])] == accel && kOdr[OdrIndex(r[1])] == gyro);
    assert(SampleHz(r) == ((accel == 52 || gyro == 52) ? 50 : 100));
    assert(AccelRange(r) == 4 && GyroRange(r) == 250); ++checked;
  }
  for (int accel : {2, 4, 8, 16}) for (int gyro : {125, 250, 500, 1000, 2000, 4000}) {
    Device d; auto c = d.controller();
    assert(c.Execute("IMU_TUNE_V1 set accel-range=" + std::to_string(accel) + " gyro-range=" + std::to_string(gyro)).rfind("OK", 0) == 0);
    auto r = c.ReadAll();
    assert(AccelRange(r) == accel && GyroRange(r) == gyro);
    assert(OdrIndex(r[0]) == 1 && OdrIndex(r[1]) == 1);
    // ~1g and 100dps must convert consistently under every full scale.
    assert(std::abs(std::round(1000 / AccelScale(r)) * AccelScale(r) / 1000 - 1) < 0.001);
    assert(std::abs(std::round(100000 / GyroScale(r)) * GyroScale(r) / 1000 - 100) < 0.1); ++checked;
  }
  for (int divisor : kDivisors) for (int ftype = 0; ftype < 8; ++ftype) {
    Device d; d.bytes[0x13] = 0x80; d.bytes[0x15] = 8; d.bytes[0x16] = 2; d.bytes[0x17] = 1;
    auto c = d.controller();
    assert(c.Execute("IMU_TUNE_V1 set accel-lpf=on gyro-lpf=on accel-lpf-div=" + std::to_string(divisor) + " gyro-lpf-ftype=" + std::to_string(ftype)).rfind("OK", 0) == 0);
    auto r = c.ReadAll();
    assert(kDivisors[r[5] >> 5] == divisor && (r[3] & 7) == ftype);
    assert((r[2] & 0x80) && (r[3] & 8) && (r[4] & 2) && (r[5] & 1)); ++checked;
  }
  for (const auto& hz : {"0.016", "0.065", "0.260", "1.040"}) {
    Device d; auto c = d.controller();
    assert(c.Execute(std::string("IMU_TUNE_V1 set gyro-hpf=on gyro-hpf-hz=") + hz).rfind("OK", 0) == 0);
    auto r = c.ReadAll(); assert(r[4] & 0x40);
    assert(c.Execute("IMU_TUNE_V1 set gyro-hpf=off").rfind("OK", 0) == 0);
    assert((c.ReadAll()[4] & 0x30) == (r[4] & 0x30)); ++checked;
  }
  for (auto bad : {"accel-odr=0", "gyro-odr=105", "gyro-range=300", "gyro-lpf-ftype=8",
                   "gyro-hpf-hz=nan", "gyro-hpf-hz=0.016junk", "accel-lpf-div=30", "gyro-lpf=maybe",
                   "accel-odr=52 accel-odr=104", "accel-odr=52 unknown=1"}) {
    Device d; auto c = d.controller();
    assert(c.Execute(std::string("IMU_TUNE_V1 set ") + bad).rfind("ERROR", 0) == 0);
    assert(d.writes == 0); ++checked;
  }
  for (int fail = 1; fail <= 6; ++fail) {
    Device d; auto c = d.controller(); auto original = c.ReadAll(); d.fail_write = fail;
    assert(c.Execute("IMU_TUNE_V1 set accel-odr=208 gyro-odr=416 gyro-lpf=on gyro-lpf-ftype=6 gyro-hpf=on accel-lpf=on accel-lpf-div=10").rfind("ERROR", 0) == 0);
    assert(c.ReadAll() == original && c.healthy());
    assert(c.TakeChanged() && !c.TakeChanged()); ++checked;
  }
  {
    Device d; auto c = d.controller(); const auto original = c.ReadAll(); d.ignore_write = 1;
    assert(c.Execute("IMU_TUNE_V1 set accel-range=8").find("write/readback mismatch") != std::string::npos);
    assert(c.ReadAll() == original && c.healthy() && c.TakeChanged()); ++checked;
  }
  for (auto request : {"IMU_TUNE_V0 show", "IMU_TUNE_V1 show extra", "IMU_TUNE_V1 set", "IMU_TUNE_V1 reset"}) {
    Device d; auto c = d.controller();
    assert(c.Execute(request).rfind("ERROR", 0) == 0);
    assert(d.writes == 0 && !c.TakeChanged()); ++checked;
  }
  {
    Device d; auto c = d.controller(); d.fail_write = 2; d.permanent_failure = true;
    assert(c.Execute("IMU_TUNE_V1 set accel-odr=208 gyro-odr=416").find("ROLLBACK FAILED") != std::string::npos);
    assert(!c.healthy()); int writes = d.writes;
    assert(c.Execute("IMU_TUNE_V1 set accel-odr=104").rfind("ERROR", 0) == 0);
    assert(d.writes == writes); ++checked;
  }
  {
    Device d; auto c = d.controller(); d.fail_read = true;
    assert(c.Execute("IMU_TUNE_V1 set accel-odr=208").rfind("ERROR", 0) == 0);
    assert(d.writes == 0); ++checked;
  }
  {
    Device d; d.bytes[0xf] = 0; auto c = d.controller();
    assert(c.Execute("IMU_TUNE_V1 set accel-odr=208").rfind("ERROR", 0) == 0);
    assert(d.writes == 0); ++checked;
  }
  std::cout << checked << " configuration/failure cases passed\n";
}
