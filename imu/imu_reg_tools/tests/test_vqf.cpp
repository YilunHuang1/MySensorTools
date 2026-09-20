// Compile with the driver's vendored VQF; does not access hardware.
#include "../imu_tuning_vqf.h"
#include <cassert>
#include <cmath>
#include <iostream>
int main() {
  auto filter = std::make_unique<VQF>(0.01);
  filter->setRestBiasEstEnabled(false);
  filter->setRestBiasEstEnabled(true);
  vqf_real_t gyr[3] = {0, 0, 0.1}, acc[3] = {0, 0, 9.80665};
  for (int i = 0; i < 1000; ++i) filter->update(gyr, acc);
  for (double period : {0.02, 0.01, 0.02, 0.01}) {
    vqf_real_t before[4], after[4], bias_before[3], bias_after[3];
    filter->getQuat6D(before); filter->getBiasEstimate(bias_before);
    imu_tuning::RetimeVqf(filter, period);
    filter->getQuat6D(after); filter->getBiasEstimate(bias_after);
    for (int i = 0; i < 4; ++i) assert(std::abs(before[i] - after[i]) < 1e-10);
    for (int i = 0; i < 3; ++i) assert(std::abs(bias_before[i] - bias_after[i]) < 1e-10);
    for (int i = 0; i < 200; ++i) {
      filter->update(gyr, acc); filter->getQuat6D(after);
      double norm = 0; for (double v : after) { assert(std::isfinite(v)); norm += v * v; }
      assert(std::abs(norm - 1) < 1e-8);
    }
    assert(std::abs(filter->getCoeffs().gyrTs - period) < 1e-12);
    assert(std::abs(filter->getCoeffs().accTs - period) < 1e-12);
  }
  std::cout << "VQF 100/50 Hz transition, quaternion/bias continuity and finite output passed\n";
}
