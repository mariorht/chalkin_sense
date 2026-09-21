// Chalkin Sense - Servidor BLE (NimBLE)
// Licencia: GPL-3.0
#pragma once

#include <cstdint>
#include <string>

#include "config.h"
#include "ringbuffer.h"

class Calibration;
class SignalMetrics;
class ISampleSource;
class SimSource;

// Contexto de la aplicación, cableado en main.cpp y consumido por BLEApp.
struct AppCtx {
  Calibration *cal = nullptr;
  SignalMetrics *metrics = nullptr;
  ISampleSource *source = nullptr;
  SimSource *sim = nullptr;               // solo disponible en modo simulación
  volatile int32_t *lastRaw = nullptr;    // último valor crudo leído
  volatile uint32_t *sampleCount = nullptr; // nº total de muestras leídas
};

// RingBuffer interno del streaming BLE.
using SampleRing = RingBuffer<64>;

// Servidor BLE: característica de fuerza (NOTIFY, frames batched) y
// característica de control (READ/WRITE/NOTIFY, comandos ASCII).
class BLEApp {
public:
  void begin(AppCtx *ctx);
  void update();                    // drena el buffer y notifica (llamar en loop)
  void pushSample(float kg, uint32_t tsMs); // desde la tarea de muestreo
  bool clientConnected() const { return connected_; }
  uint32_t framesSent() const { return framesSent_; }
  bool isSubscribed() const { return subscribed_; }
  uint32_t droppedSamples() const { return drops_; }

  void onConnect();
  void onDisconnect();
  void onSubscribe(uint16_t subValue);
  void onControlWrite(const std::string &cmd);

private:
  struct Pending {
    uint32_t tsMs;
    float kg;
  };
  void sendFrame();

  AppCtx *ctx_ = nullptr;
  SampleRing ring_;
  Pending pending_[SAMPLES_PER_BATCH];
  uint8_t pendingCount_ = 0;
  uint32_t pendingStartMs_ = 0;
  uint32_t lastFlushMs_ = 0;
  uint16_t seq_ = 0;
  uint32_t drops_ = 0;
  uint32_t framesSent_ = 0;
  bool connected_ = false;
  bool subscribed_ = false;
};
