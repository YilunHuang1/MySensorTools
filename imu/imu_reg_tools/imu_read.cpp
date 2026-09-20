// Read live ASM330LHH control registers without changing SPI settings or IMU state.
#include "imu_config.h"
#include <fcntl.h>
#include <linux/spi/spidev.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <cerrno>
#include <cstring>
#include <iostream>

int main(int argc, char** argv) {
  if (argc > 2) { std::cerr << "Usage: imu_read [/dev/spidev0.0]\n"; return 2; }
  const char* device = argc == 2 ? argv[1] : "/dev/spidev0.0";
  int fd = open(device, O_RDWR | O_CLOEXEC);
  if (fd < 0) { std::cerr << std::strerror(errno) << '\n'; return 1; }
  try {
    uint32_t mode = 0;
    // Never use SPI_IOC_WR_*: spidev settings are shared with the running owner.
    if (ioctl(fd, SPI_IOC_RD_MODE32, &mode) < 0 || mode != SPI_MODE_3)
      throw std::runtime_error("SPI mode is not mode 3; refusing to change it");
    auto read = [&](uint8_t address) {
      uint8_t tx[2] = {static_cast<uint8_t>(address | 0x80), 0}, rx[2] = {};
      spi_ioc_transfer transfer{};
      transfer.tx_buf = reinterpret_cast<uintptr_t>(tx);
      transfer.rx_buf = reinterpret_cast<uintptr_t>(rx);
      transfer.len = 2; transfer.speed_hz = 1000000; transfer.bits_per_word = 8;
      // Only WHO_AM_I and control registers: do not consume sample/status data.
      if (ioctl(fd, SPI_IOC_MESSAGE(1), &transfer) != 2)
        throw std::runtime_error("SPI read failed");
      return rx[1];
    };
    if (read(0x0f) != 0x6b) throw std::runtime_error("Unexpected WHO_AM_I");
    std::array<uint8_t, 8> regs{}, repeated{};
    for (size_t i = 0; i < regs.size(); ++i) regs[i] = read(0x10 + i);
    for (size_t i = 0; i < regs.size(); ++i) repeated[i] = read(0x10 + i);
    if (regs != repeated) throw std::runtime_error("Registers changed during read; retry when configuration is stable");
    std::cout << "LIVE SPI " << device << " WHO_AM_I=0x6b\n";
    for (size_t i = 0; i < regs.size(); ++i)
      std::cout << "reg-0x" << std::hex << 0x10+i << "=0x" << unsigned(regs[i]) << '\n';
    imu_config::Registers decoded{{regs[0], regs[1], regs[3], regs[5], regs[6], regs[7]}};
    for (const auto& value : imu_config::Values(decoded))
      std::cout << value.first << '=' << value.second << '\n';
    close(fd); return 0;
  } catch (const std::exception& error) {
    close(fd); std::cerr << error.what() << '\n'; return 1;
  }
}
