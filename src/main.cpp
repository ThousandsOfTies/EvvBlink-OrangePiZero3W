#include <chrono>
#include <cstdio>
#include <cstring>
#include <system_error>
#include <thread>

#include <fcntl.h>
#include <linux/gpio.h>
#include <sys/ioctl.h>
#include <unistd.h>

#include "blink.h"
#include "pins.h"

namespace {
int checked(int result, const char* operation) {
  if (result < 0) throw std::system_error(errno, std::generic_category(), operation);
  return result;
}

class File {
 public:
  explicit File(int fd) : fd(fd) {}
  ~File() { close(fd); }
  File(const File&) = delete;
  File& operator=(const File&) = delete;
  const int fd;
};

File gpio_line(int chip, unsigned int offset, std::uint64_t flags) {
  gpio_v2_line_request request{};
  request.offsets[0] = offset;
  request.num_lines = 1;
  request.config.flags = flags;
  std::snprintf(request.consumer, sizeof(request.consumer), "evv-blink");
  checked(ioctl(chip, GPIO_V2_GET_LINE_IOCTL, &request), "request GPIO line");
  return File(request.fd);
}

bool read(const File& line) {
  gpio_v2_line_values values{};
  values.mask = 1;
  checked(ioctl(line.fd, GPIO_V2_LINE_GET_VALUES_IOCTL, &values), "read button");
  return values.bits != 0;
}

void write(const File& line, bool high) {
  gpio_v2_line_values values{};
  values.mask = 1;
  values.bits = high;
  checked(ioctl(line.fd, GPIO_V2_LINE_SET_VALUES_IOCTL, &values), "write LED");
}

void log(const char* text) {
  std::puts(text);
  std::fflush(stdout);
}
}

int main(int argc, char** argv) {
  const bool override_chip = argc == 3 && std::strcmp(argv[1], "--gpiochip") == 0;
  if (argc != 1 && !override_chip) {
    const bool help = argc == 2 && std::strcmp(argv[1], "--help") == 0;
    std::fputs("Usage: blink [--gpiochip /dev/gpiochipN]\n", help ? stdout : stderr);
    return help ? 0 : 2;
  }

  try {
    const char* device = override_chip ? argv[2] : pins::device;
    const File chip(checked(open(device, O_RDONLY | O_CLOEXEC), device));
    gpiochip_info info{};
    checked(ioctl(chip.fd, GPIO_GET_CHIPINFO_IOCTL, &info), "read GPIO chip identity");
    unsigned button_offset = pins::button, led_offset = pins::led;
    if (!(override_chip && std::strcmp(info.label, "evv-sim") == 0)) {
      // Manual GPIO numbers need not equal the Linux chip-relative offsets.
      unsigned buttons = 0, leds = 0;
      for (unsigned i = 0; i < info.lines; ++i) {
        gpio_v2_line_info line{};
        line.offset = i;
        checked(ioctl(chip.fd, GPIO_V2_GET_LINEINFO_IOCTL, &line), "inspect GPIO line");
        if (std::strcmp(line.name, pins::button_name) == 0) { ++buttons; button_offset = i; }
        if (std::strcmp(line.name, pins::led_name) == 0) { ++leds; led_offset = i; }
      }
      if (buttons != 1 || leds != 1) {
        std::fprintf(stderr, "%s: expected unique PE12 and PE13 lines. Check gpioinfo and --gpiochip.\n", device);
        return 1;
      }
    }

    const File button = gpio_line(chip.fd, button_offset, GPIO_V2_LINE_FLAG_INPUT | GPIO_V2_LINE_FLAG_BIAS_PULL_UP);
    const File led = gpio_line(chip.fd, led_offset, GPIO_V2_LINE_FLAG_OUTPUT);
    Blink app;
    using Clock = std::chrono::steady_clock;
    const auto start = Clock::now();
    app.log_interval_if_changed(log);
    for (;;) {
      const auto elapsed = std::chrono::duration_cast<std::chrono::milliseconds>(Clock::now() - start).count();
      if (app.update(!read(button), static_cast<std::uint32_t>(elapsed))) {
        write(led, app.led_on());
      }
      app.log_interval_if_changed(log);
      std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
  } catch (const std::system_error& error) {
    std::fprintf(stderr, "%s\n", error.what());
    return 1;
  }
}
