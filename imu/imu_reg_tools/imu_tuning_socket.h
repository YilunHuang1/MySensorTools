#pragma once
// A local, owner-only channel. The driver polls it between complete samples.
#include "imu_tuning.h"
#include <cerrno>
#include <cstring>
#include <fcntl.h>
#include <sys/file.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <unistd.h>

namespace imu_tuning {
inline sockaddr_un Address(const std::string& path) {
  sockaddr_un address{}; address.sun_family = AF_UNIX;
  if (path.empty() || path.size() >= sizeof(address.sun_path)) throw std::runtime_error("invalid socket path");
  std::memcpy(address.sun_path, path.c_str(), path.size() + 1);
  return address;
}
class Server {
 public:
  explicit Server(const std::string& path) : path_(path) {
    try {
      auto address = Address(path);
      lock_ = open((path + ".lock").c_str(), O_CREAT | O_RDWR | O_CLOEXEC | O_NOFOLLOW, 0600);
      if (lock_ < 0 || flock(lock_, LOCK_EX | LOCK_NB) < 0) throw std::runtime_error("tuning socket already owned or lock unavailable");
      struct stat info{};
      if (lstat(path.c_str(), &info) == 0) {
        if (!S_ISSOCK(info.st_mode) || info.st_uid != geteuid()) throw std::runtime_error("refusing to replace foreign path");
        if (unlink(path.c_str()) < 0) throw std::runtime_error("cannot remove stale socket");
      } else if (errno != ENOENT) throw std::runtime_error("cannot inspect socket path");
      socket_ = socket(AF_UNIX, SOCK_DGRAM, 0);
      if (socket_ < 0 || fcntl(socket_, F_SETFL, O_NONBLOCK) < 0 || fcntl(socket_, F_SETFD, FD_CLOEXEC) < 0)
        throw std::runtime_error("cannot create nonblocking socket");
      // Put the endpoint under /run (root-owned); chmod before requests are polled.
      if (bind(socket_, reinterpret_cast<sockaddr*>(&address), sizeof(address)) < 0)
        throw std::runtime_error("cannot bind tuning socket");
      bound_ = true;
      if (chmod(path.c_str(), 0600) < 0) throw std::runtime_error("cannot restrict tuning socket");
    } catch (...) { Close(); throw; }
  }
  ~Server() { Close(); }
  Server(const Server&) = delete;
  Server& operator=(const Server&) = delete;
  bool Poll(Controller& controller, const std::function<void()>& synchronize = {}) {
    char data[4097]; sockaddr_un peer{}; socklen_t size = sizeof(peer);
    const ssize_t n = recvfrom(socket_, data, sizeof(data), MSG_DONTWAIT,
                               reinterpret_cast<sockaddr*>(&peer), &size);
    if (n < 0) return false;
    // Check reply socket ownership as well as endpoint permissions, including
    // datagrams queued during bind/chmod. Only the service UID can tune it.
    struct stat info{};
    if (peer.sun_path[0] != '/' || !std::memchr(peer.sun_path, '\0', sizeof(peer.sun_path)) ||
        lstat(peer.sun_path, &info) != 0 || !S_ISSOCK(info.st_mode) || info.st_uid != geteuid())
      return false;
    std::string reply = n >= 4097 ? "ERROR request too large\n" : controller.Execute(std::string(data, n));
    // A successful reply follows scale/cadence synchronization and BDU drain.
    try { if (synchronize) synchronize(); }
    catch (const std::exception& error) { reply = std::string("ERROR acquisition synchronization failed: ") + error.what() + '\n'; }
    // A disappeared client cannot block the acquisition thread or trigger SIGPIPE.
    sendto(socket_, reply.data(), reply.size(), MSG_DONTWAIT, reinterpret_cast<sockaddr*>(&peer), size);
    return true;
  }
 private:
  void Close() {
    if (socket_ >= 0) { close(socket_); socket_ = -1; }
    if (bound_) { unlink(path_.c_str()); bound_ = false; }
    if (lock_ >= 0) { close(lock_); lock_ = -1; }
  }
  std::string path_;
  int socket_ = -1, lock_ = -1;
  bool bound_ = false;
};
}  // namespace imu_tuning
