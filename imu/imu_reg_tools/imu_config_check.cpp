// Offline validation: does not access SPI, sockets or robot services.
#include "imu_config.h"
#include <iostream>
int main(int argc, char** argv) {
  if (argc != 2) { std::cerr << "Usage: imu_config_check FILE\n"; return 2; }
  try {
    std::cout << imu_config::Show(imu_config::Load(argv[1]));
    return 0;
  } catch (const std::exception& error) { std::cerr << error.what() << '\n'; return 1; }
}
