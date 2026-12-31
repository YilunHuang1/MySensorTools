#pragma once
#include <algorithm>
#include <iterator>
#include <memory>
#include "vqf/vqf/cpp/vqf.hpp"

namespace imu_tuning {
inline void RetimeVqf(std::unique_ptr<VQF>& filter, double seconds) {
  const auto old = filter->getState();
  auto next = std::make_unique<VQF>(filter->getParams(), seconds);
  auto state = next->getState();
  // Preserve attitude and learned bias. IIR delay states depend on coefficients
  // and cannot be copied across sample periods; let those settle again.
  std::copy(std::begin(old.gyrQuat), std::end(old.gyrQuat), state.gyrQuat);
  std::copy(std::begin(old.accQuat), std::end(old.accQuat), state.accQuat);
  state.delta = old.delta;
  std::copy(std::begin(old.bias), std::end(old.bias), state.bias);
#ifndef VQF_NO_MOTION_BIAS_ESTIMATION
  std::copy(std::begin(old.biasP), std::end(old.biasP), state.biasP);
#else
  state.biasP = old.biasP;
#endif
  next->setState(state);
  filter = std::move(next);
}
}  // namespace imu_tuning
