// Runtime client: deliberately never opens SPI while the production driver owns it.
#include "imu_tuning_socket.h"
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <iterator>
#include <poll.h>
#include <set>

namespace {
std::string Exchange(const std::string& endpoint, const std::string& request) {
  auto address = imu_tuning::Address(endpoint);
  char directory[] = "/tmp/imu-reg-XXXXXX";
  if (!mkdtemp(directory)) throw std::runtime_error("cannot create reply directory");
  const std::string reply_path = std::string(directory) + "/reply";
  int fd = -1;
  auto cleanup = [&]() { if (fd >= 0) { close(fd); fd = -1; } unlink(reply_path.c_str()); rmdir(directory); };
  try {
    fd = socket(AF_UNIX, SOCK_DGRAM, 0);
    auto local = imu_tuning::Address(reply_path);
    if (fd < 0 || bind(fd, reinterpret_cast<sockaddr*>(&local), sizeof(local)) < 0)
      throw std::runtime_error("cannot bind reply socket");
    if (connect(fd, reinterpret_cast<sockaddr*>(&address), sizeof(address)) < 0)
      throw std::runtime_error("runtime tuning endpoint unavailable: " + endpoint + "; install/enable the compatible driver first (no SPI writes performed)");
    if (request.size() > 4096 || send(fd, request.data(), request.size(), MSG_DONTWAIT) != static_cast<ssize_t>(request.size()))
      throw std::runtime_error("request not sent");
    pollfd ready{fd, POLLIN, 0};
    int result;
    do { result = poll(&ready, 1, 2000); } while (result < 0 && errno == EINTR);
    if (result <= 0) throw std::runtime_error("driver reply timeout; outcome unknown, run show before retrying");
    char response[8192];
    const auto n = recv(fd, response, sizeof(response), MSG_DONTWAIT);
    if (n <= 0 || n == sizeof(response)) throw std::runtime_error("invalid/truncated reply");
    std::string text(response, n);
    cleanup();
    if (text.rfind("OK\n", 0) != 0) throw std::runtime_error(text);
    return text.substr(3);
  } catch (...) { cleanup(); throw; }
}
std::string LoadConfig(const std::string& path) {
  std::ifstream file(path);
  if (!file) throw std::runtime_error("cannot open config file");
  std::string line, request = "IMU_TUNE_V1 set";
  if (!std::getline(file, line) || line != "IMU_CONFIG_V1") throw std::runtime_error("invalid config version");
  // Require exactly the owned parameters. A partial file must not masquerade as restore.
  imu_tuning::Registers example{{0x48, 0x40, 0, 0, 0, 0}};
  const auto known = imu_tuning::Values(example);
  std::set<std::string> keys;
  while (std::getline(file, line)) {
    if (line.empty()) continue;
    if (line.size() > 100 || (line.find_first_of(" \t\r") != std::string::npos || line.find('\0') != std::string::npos))
      throw std::runtime_error("invalid config line");
    auto eq = line.find('=');
    if (eq == std::string::npos) throw std::runtime_error("invalid config assignment");
    auto key = line.substr(0, eq);
    if (!known.count(key) || !keys.insert(key).second) throw std::runtime_error("unknown/duplicate config key");
    imu_tuning::Set(example, key, line.substr(eq + 1));
    request += ' ' + line;
  }
  if (!file.eof() || keys.size() != known.size()) throw std::runtime_error("incomplete config file");
  imu_tuning::Validate(example);
  return request;
}
void SaveConfig(const std::string& path, const std::string& contents) {
  // Never silently replace the only pre-test backup.
  int fd = open(path.c_str(), O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW, 0600);
  if (fd < 0) throw std::runtime_error("cannot create config (file must not already exist)");
  size_t offset = 0;
  while (offset < contents.size()) {
    const auto n = write(fd, contents.data() + offset, contents.size() - offset);
    if (n < 0 && errno == EINTR) continue;
    if (n <= 0) { close(fd); unlink(path.c_str()); throw std::runtime_error("config write failed"); }
    offset += n;
  }
  if (fsync(fd) < 0) { close(fd); unlink(path.c_str()); throw std::runtime_error("config flush failed"); }
  close(fd);
}
void Usage() {
  std::cout << "Usage: imu_reg_tool [--socket /run/vita-imu-tuning.sock] COMMAND\n"
    "  show                      Read/decode settings and driver/VQF rate\n"
    "  set PARAM VALUE           Change one parameter, verify in driver\n"
    "  odr both 52|104|208|416|833 Change both ODRs together\n"
    "  save FILE                 Save current tuning parameters (new file)\n"
    "  restore FILE              Restore saved parameters without chip reset\n"
    "Parameters:\n"
    "  accel-odr, gyro-odr        52|104|208|416|833 Hz\n"
    "  accel-range               2|4|8|16 g\n"
    "  gyro-range                125|250|500|1000|2000|4000 dps\n"
    "  accel-lpf, gyro-lpf, gyro-hpf   on|off\n"
    "  accel-lpf-div             4|10|20|45|100|200|400|800 (ODR/divisor)\n"
    "  gyro-lpf-ftype            0..7 (bandwidth depends on gyro ODR)\n"
    "  gyro-hpf-hz               0.016|0.065|0.260|1.040 Hz\n"
    "Requires compatible running driver. No direct SPI fallback, service restart or robot motion.\n";
}
}  // namespace
int main(int argc, char** argv) {
  try {
    std::vector<std::string> args(argv + 1, argv + argc);
    if (args.empty() || args[0] == "--help" || args[0] == "-h") { Usage(); return 0; }
    std::string endpoint = "/run/vita-imu-tuning.sock";
    if (args[0] == "--socket") {
      if (args.size() < 3) throw std::runtime_error("missing socket or command");
      endpoint = args[1]; args.erase(args.begin(), args.begin() + 2);
    }
    std::string request;
    if (args.size() == 1 && args[0] == "show") request = "IMU_TUNE_V1 show";
    else if (args.size() == 3 && args[0] == "set") {
      imu_tuning::Registers example{{0x48, 0x40, 0, 0, 0, 0}};
      imu_tuning::Set(example, args[1], args[2]);
      request = "IMU_TUNE_V1 set " + args[1] + '=' + args[2];
    } else if (args.size() == 3 && args[0] == "odr" && args[1] == "both") {
      imu_tuning::Registers example{{0x48, 0x40, 0, 0, 0, 0}};
      imu_tuning::Set(example, "accel-odr", args[2]);
      request = "IMU_TUNE_V1 set accel-odr=" + args[2] + " gyro-odr=" + args[2];
    } else if (args.size() == 2 && args[0] == "save") request = "IMU_TUNE_V1 config";
    else if (args.size() == 2 && args[0] == "restore") request = LoadConfig(args[1]);
    else throw std::runtime_error("invalid command; use --help");
    const auto response = Exchange(endpoint, request);
    if (args[0] == "save") { SaveConfig(args[1], response); std::cout << "Saved " << args[1] << '\n'; }
    else std::cout << response;
    return 0;
  } catch (const std::exception& error) { std::cerr << error.what() << '\n'; return 1; }
}
