// Test double only. Models registers; never accesses SPI or robot services.
#include "../imu_tuning_socket.h"
#include <chrono>
#include <iostream>
#include <thread>
int main(int argc, char** argv) {
  if (argc != 2) return 2;
  std::array<uint8_t, 256> registers{};
  registers[0xf] = 0x6b; registers[0x10] = 0x48; registers[0x11] = 0x40; registers[0x12] = 0x44;
  imu_tuning::Controller controller(
    [&](uint8_t address, uint8_t& value) { value = registers[address]; return true; },
    [&](uint8_t address, uint8_t value) { registers[address] = value; return true; });
  try {
    imu_tuning::Server server(argv[1]);
    while (true) { server.Poll(controller); std::this_thread::sleep_for(std::chrono::milliseconds(2)); }
  } catch (const std::exception& e) { std::cerr << e.what() << '\n'; return 1; }
}
