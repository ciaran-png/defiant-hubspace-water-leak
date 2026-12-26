// A simulated I2C bus for test_takeover_config.py. The once-a-second lambda of the ESPHome config is included as it
// is (LAMBDA_FILE) and run for 60 simulated seconds against two simulated chips. The register values after power-on
// come from docs/03. This checks the logic only, not how the real chips answer or how fast.
//
// Usage: takeover_bus SCENARIO. Prints one line, "<second> <entity> <value>", each time an entity changes.
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <string>

namespace esphome::i2c {
enum ErrorCode { ERROR_OK = 0, ERROR_NOT_ACKNOWLEDGED = 2 };
}
using esphome::i2c::ErrorCode;

static int now = 0;

#define id(x) x
#define ESP_LOGI(tag, format, ...) std::printf("%d log.%s " format "\n", now, tag, ##__VA_ARGS__)
#define ESP_LOGW(tag, format, ...) std::printf("%d warning.%s " format "\n", now, tag, ##__VA_ARGS__)

struct Accelerometer {
  uint8_t reg[256];
  bool absent = false;            // answers nothing
  bool status_unreadable = false; // answers everything but a read of 0x09
  bool mode_stuck = false;        // acknowledges a write to 0x11 and does not keep it

  Accelerometer() { this->power_on(); }
  void power_on() {
    for (auto &value : this->reg)
      value = 0;
    this->reg[0x00] = 0x23;
    this->reg[0x0F] = 0x03;
    this->reg[0x28] = 0x14;
    this->reg[0x2A] = 0x02;
  }
  void move() {
    const bool enabled = (this->reg[0x16] & 0x07) != 0 && (this->reg[0x2A] & 0x04) != 0;
    if (enabled)
      this->reg[0x09] |= 0x04;
  }
  void write(uint8_t address, uint8_t value) {
    if (address == 0x21) {
      if ((value & 0x80) != 0)
        this->reg[0x09] = 0;
      value &= 0x7F;
    }
    if (address == 0x11 && this->mode_stuck)
      return;
    this->reg[address] = value;
  }
} accelerometer;

struct Climate {
  uint16_t humidity = 0x4BE9;
  bool absent = false;
  uint16_t read(uint8_t address) const {
    switch (address) {
      case 0x00: return 0x17A0;
      case 0x01: return this->humidity;
      case 0xFE: return 0x5959;
      case 0xFF: return 0x8315;
      default: return 0;
    }
  }
} climate;

struct Bus {
  ErrorCode write_readv(uint8_t chip, const uint8_t *out, size_t, uint8_t *in, size_t length) {
    if (chip == 0x0F) {
      if (accelerometer.absent || (accelerometer.status_unreadable && out[0] == 0x09))
        return esphome::i2c::ERROR_NOT_ACKNOWLEDGED;
      in[0] = accelerometer.reg[out[0]];
      return esphome::i2c::ERROR_OK;
    }
    if (climate.absent)
      return esphome::i2c::ERROR_NOT_ACKNOWLEDGED;
    const uint16_t value = climate.read(out[0]);
    in[0] = value >> 8;
    if (length > 1)
      in[1] = value & 0xFF;
    return esphome::i2c::ERROR_OK;
  }
  ErrorCode write(uint8_t chip, const uint8_t *out, size_t) {
    if (chip == 0x0F ? accelerometer.absent : climate.absent)
      return esphome::i2c::ERROR_NOT_ACKNOWLEDGED;
    if (chip == 0x0F)
      accelerometer.write(out[0], out[1]);
    return esphome::i2c::ERROR_OK;
  }
} bus_a;

static std::string text(bool value) { return value ? "on" : "off"; }
static std::string text(float value) {
  char out[32];
  std::snprintf(out, sizeof(out), "%.3f", value);
  return std::isnan(value) ? "unknown" : out;
}
static std::string text(const std::string &value) { return value; }

template<typename T> struct Entity {
  const char *name;
  std::string last;
  explicit Entity(const char *entity_name) : name(entity_name) {}
  void publish_state(const T &value) {
    const std::string state = text(value);
    if (state != this->last)
      std::printf("%d %s %s\n", now, this->name, state.c_str());
    this->last = state;
  }
};
static Entity<bool> stk_motion("tamper"), sensor_fault("fault");
static Entity<float> cht_temperature("temperature"), cht_humidity("humidity");
static Entity<std::string> bus_diag("bus");
static bool stk_ready = false, cht_ready = false;

static void poll() {
#include LAMBDA_FILE
}

int main(int argc, char **argv) {
  const std::string scenario = argc > 1 ? argv[1] : "";
  accelerometer.status_unreadable = scenario == "status_unreadable";
  accelerometer.mode_stuck = scenario == "mode_stuck";
  if (scenario == "humidity_full_scale")
    climate.humidity = 0x8000;
  if (scenario == "humidity_just_below")
    climate.humidity = 0x7FFF;
  for (now = 1; now <= 60; now++) {
    if (scenario == "motion" && now == 20)
      accelerometer.move();
    if (scenario == "short_power_loss") {
      if (now == 10)
        accelerometer.power_on();
      if (now == 20 || now == 40)
        accelerometer.move();
    }
    if (scenario == "missed_poll") {
      accelerometer.absent = now == 20;
    }
    if (scenario == "motion_then_missed_poll") {
      if (now == 20)
        accelerometer.move();
      accelerometer.absent = now == 20;
    }
    if (scenario == "motion_during_fault") {
      // A loose wire: from 10 on the chip answers in second 21 only, enough for a set-up and no more.
      if (now == 20)
        accelerometer.move();
      accelerometer.absent = now >= 10 && now != 21;
    }
    if (scenario == "mode_stuck_later") {
      // From 10 on the power mode reads back wrong: a set-up every other second, and never a good read.
      if (now == 10)
        accelerometer.reg[0x11] = 0;
      accelerometer.mode_stuck = now >= 10;
      if (now == 25)
        accelerometer.move();
    }
    if (scenario == "motion_then_cell_out") {
      if (now == 9)
        accelerometer.move();
      accelerometer.absent = climate.absent = now >= 10;
    }
    if (scenario == "cell_out") {
      if (now == 10)
        accelerometer.power_on();
      accelerometer.absent = climate.absent = now >= 10 && now < 30;
    }
    poll();
  }
  return 0;
}
