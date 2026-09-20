// Linux: simulated SPI only. Link with -Wl,--wrap=ioctl.
#define main imu_diag_main
#include "../imu_diag.cpp"
#undef main
#include <array>
#include <cassert>
#include <cstdarg>
#include <vector>

static std::array<uint8_t, 256> registers;
static int writes, fail_write, ignore_write;
static bool fail_read, permanent;
extern "C" int __wrap_ioctl(int, unsigned long request, ...) {
    if (request != SPI_IOC_MESSAGE(1)) return 0;
    va_list args; va_start(args, request);
    auto* tr = va_arg(args, spi_ioc_transfer*); va_end(args);
    auto* tx = reinterpret_cast<uint8_t*>(tr->tx_buf);
    auto* rx = reinterpret_cast<uint8_t*>(tr->rx_buf);
    if (tx[0] & 0x80) {
        if (fail_read) return 1; // A short transfer must not look successful.
        rx[1] = registers[tx[0] & 0x7f];
    } else {
        ++writes;
        if (fail_write && (writes == fail_write || (permanent && writes >= fail_write))) return -1;
        if (writes != ignore_write) registers[tx[0]] = tx[1];
    }
    return 2;
}
static void Reset() {
    registers.fill(0); registers[0xf] = 0x6b;
    registers[0x10] = 0x4e; // ±8g and LPF2 enabled: both must survive ODR edits.
    registers[0x11] = 0x48; // ±1000dps must survive.
    writes = fail_write = ignore_write = 0; fail_read = permanent = false;
}
static int Cli(std::initializer_list<const char*> words) {
    std::vector<char*> args;
    for (auto word : words) args.push_back(const_cast<char*>(word));
    return imu_diag_main(args.size(), args.data());
}
int main() {
    const int rates[] = {52, 104, 208, 416, 833};
    const int codes[] = {0x30, 0x40, 0x50, 0x60, 0x70};
    for (int i = 0; i < 5; ++i) for (auto target : {"accel", "gyro", "both"}) {
        Reset(); assert(set_odr(target, rates[i]));
        assert(registers[0x10] == (std::string(target) == "gyro" ? 0x4e : codes[i] | 0x0e));
        assert(registers[0x11] == (std::string(target) == "accel" ? 0x48 : codes[i] | 0x08));
    }
    for (int hz : {0, 53, 100, 1667}) { Reset(); assert(!set_odr("both", hz)); assert(writes == 0); }
    Reset(); assert(!set_odr("unknown", 208)); assert(writes == 0);
    Reset(); fail_read = true; assert(!set_odr("both", 208)); assert(writes == 0);
    Reset(); registers[0x10] = 0xff; assert(!set_odr("both", 208)); assert(writes == 0);
    for (int fail : {1, 2}) {
        Reset(); fail_write = fail; assert(!set_odr("both", 208));
        assert(registers[0x10] == 0x4e && registers[0x11] == 0x48);
    }
    Reset(); ignore_write = 2; assert(!set_odr("both", 208));
    assert(registers[0x10] == 0x4e && registers[0x11] == 0x48);
    Reset(); fail_write = 2; permanent = true; assert(!set_odr("both", 208));
    Reset(); assert(Cli({"imu_diag", "/dev/null", "odr", "both", "416"}) == 0);
    assert(registers[0x10] == 0x6e && registers[0x11] == 0x68);
    assert(Cli({"imu_diag", "/dev/null", "odr", "show"}) == 0);
    for (auto value : {"0", "208junk", "nan"}) {
        Reset(); assert(Cli({"imu_diag", "/dev/null", "odr", "both", value}) == 2); assert(writes == 0);
    }
    Reset(); assert(Cli({"imu_diag", "/dev/null", "odr"}) == 2); assert(writes == 0);
    Reset(); registers[0xf] = 0; assert(Cli({"imu_diag", "/dev/null", "odr", "both", "208"}) == 1); assert(writes == 0);
    puts("ODR tests passed: all targets/rates, preserved range/filter, SPI failures, rollback and CLI.");
}
