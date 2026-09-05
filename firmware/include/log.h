// Chalkin Sense - Logger dual: UART0 (CP2102 del DevKit) + USB CDC nativo
// (USB-C de la placa, GPIO18/19). Escribe en ambas consolas a la vez.
// Licencia: GPL-3.0

#pragma once

#include <Arduino.h>

class DualPrint : public Print {
 public:
  void begin(unsigned long baud = 115200) {
    Serial.begin(baud);
#if ARDUINO_USB_MODE
    USBSerial.begin(baud);
#endif
  }

  size_t write(uint8_t c) override {
    size_t n = Serial.write(c);
#if ARDUINO_USB_MODE
    USBSerial.write(c);
#endif
    return n;
  }

  size_t write(const uint8_t *buf, size_t size) override {
    size_t n = Serial.write(buf, size);
#if ARDUINO_USB_MODE
    USBSerial.write(buf, size);
#endif
    return n;
  }

  using Print::print;
  using Print::println;
  using Print::printf;
};

extern DualPrint Log;
