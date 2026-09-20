#include "../imu_config.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <iostream>
int main(int argc, char** argv) {
  assert(argc == 2); const std::string path = argv[1];
  auto test = [&](const std::string& text, bool valid) {
    std::ofstream(path) << text;
    bool accepted = true;
    try { imu_config::Load(path); } catch (const std::exception&) { accepted = false; }
    assert(accepted == valid);
  };
  for (int a : imu_config::kOdr) for (int g : imu_config::kOdr) {
    test("accel-odr=" + std::to_string(a) + "\ngyro-odr=" + std::to_string(g), true);
    const auto r = imu_config::Load(path);
    assert(imu_config::kOdr[imu_config::OdrIndex(r[0])] == a);
    assert(imu_config::kOdr[imu_config::OdrIndex(r[1])] == g);
    assert(imu_config::SampleHz(r) == ((a == 52 || g == 52) ? 50 : 100));
  }
  for (int a : {2,4,8,16}) for (int g : {125,250,500,1000,2000,4000}) {
    test("accel-range=" + std::to_string(a) + "\ngyro-range=" + std::to_string(g), true);
    const auto r = imu_config::Load(path);
    assert(imu_config::AccelRange(r) == a && imu_config::GyroRange(r) == g);
  }
  for (int div : imu_config::kDivisors) for (int f = 0; f < 8; ++f)
    test("accel-lpf=on\ngyro-lpf=on\naccel-lpf-div=" + std::to_string(div) + "\ngyro-lpf-ftype=" + std::to_string(f), true);
  for (auto hp : {"0.016", "0.065", "0.260", "1.040"}) test(std::string("gyro-hpf=on\ngyro-hpf-hz=") + hp, true);
  for (auto bad : {"", "#comment", "accel-odr=0", "gyro-odr=105", "gyro-range=300", "gyro-hpf-hz=nan",
                   "accel-odr=52\naccel-odr=104", "unknown=1", "accel-odr", "gyro-lpf=1"}) test(bad, false);
  test(" # comment\r\n accel-odr = 208 # experiment\r\n", true);
  assert(imu_config::Load("")[0] == 0x48);
  std::remove(path.c_str()); bool missing_rejected = false;
  try { imu_config::Load(path); } catch (...) { missing_rejected = true; }
  assert(missing_rejected);
  std::cout << "Startup configuration parser/settings tests passed\n";
}
