// Chalkin Sense - Servidor BLE (NimBLE)
// Licencia: GPL-3.0

#include "ble.h"

#include <Arduino.h>
#include <NimBLEDevice.h>

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>

#include "log.h"

#include "calibration.h"
#include "config.h"
#include "signal.h"
#include "sim_source.h"
#include "source.h"

// Cuando el buffer está lleno (cliente lento), se fuerzan el vaciado si ya
// llevamos este tiempo sin enviar.
#define FLUSH_TIMEOUT_MS 25

static BLEApp *s_instance = nullptr;
static NimBLECharacteristic *s_forceChar = nullptr;
static NimBLECharacteristic *s_ctrlChar = nullptr;

class ServerCallbacks : public NimBLEServerCallbacks {
  void onConnect(NimBLEServer *server, NimBLEConnInfo &connInfo) override {
    if (s_instance) s_instance->onConnect();
  }
  void onDisconnect(NimBLEServer *server, NimBLEConnInfo &connInfo,
                    int reason) override {
    if (s_instance) s_instance->onDisconnect();
    NimBLEDevice::startAdvertising(); // vuelve a anunciarse
  }
};

class ForceCallbacks : public NimBLECharacteristicCallbacks {
  void onSubscribe(NimBLECharacteristic *pCharacteristic, NimBLEConnInfo &connInfo,
                   uint16_t subValue) override {
    if (s_instance) s_instance->onSubscribe(subValue);
  }
};

class CtrlCallbacks : public NimBLECharacteristicCallbacks {
  void onWrite(NimBLECharacteristic *c, NimBLEConnInfo &connInfo) override {
    if (!s_instance) return;
    NimBLEAttValue v = c->getValue();
    s_instance->onControlWrite(
        std::string(reinterpret_cast<const char *>(v.data()), v.length()));
  }
};

// ---------------- BLEApp ----------------

void BLEApp::begin(AppCtx *ctx) {
  ctx_ = ctx;
  s_instance = this;

  NimBLEDevice::init(BLE_DEVICE_NAME);
  NimBLEDevice::setMTU(256);

  NimBLEServer *server = NimBLEDevice::createServer();
  server->setCallbacks(new ServerCallbacks());

  NimBLEService *svc = server->createService(SERVICE_UUID);
  s_forceChar = svc->createCharacteristic(FORCE_CHAR_UUID, NIMBLE_PROPERTY::NOTIFY);
  s_forceChar->setCallbacks(new ForceCallbacks());
  s_ctrlChar = svc->createCharacteristic(
      CTRL_CHAR_UUID,
      NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::WRITE |
          NIMBLE_PROPERTY::WRITE_NR | NIMBLE_PROPERTY::NOTIFY);
  s_ctrlChar->setCallbacks(new CtrlCallbacks());
  s_ctrlChar->setValue("");
  svc->start();

  NimBLEAdvertising *adv = NimBLEDevice::getAdvertising();
  // El nombre va en el scan response (el UUID de 128 bits casi llena el
  // paquete ADV legacy y el nombre no cabría). El filtro por nombre de la web
  // (requestDevice) necesita que el nombre esté anunciado.
  adv->enableScanResponse(true);
  adv->setName(BLE_DEVICE_NAME);
  adv->addServiceUUID(SERVICE_UUID);
  adv->start();

  Log.printf("BLE listo: %s (%s)\n", BLE_DEVICE_NAME, SERVICE_UUID);
}

void BLEApp::pushSample(float kg, uint32_t tsMs) {
  Sample s{tsMs, kg};
  if (!ring_.push(s)) drops_++;
}

void BLEApp::onConnect() {
  connected_ = true;
  subscribed_ = false;
  seq_ = 0;
  drops_ = 0;
  if (ctx_->metrics) ctx_->metrics->reset();
  Log.printf("BLE: conectado (MTU=%u)\n", NimBLEDevice::getMTU());
}

void BLEApp::onDisconnect() {
  connected_ = false;
  subscribed_ = false;
  ring_.clear();
  pendingCount_ = 0;
  Log.println("BLE: desconectado");
}

void BLEApp::onSubscribe(uint16_t subValue) {
  subscribed_ = (subValue != 0);
  Log.printf("BLE: subscription=%s\n", subscribed_ ? "ON" : "OFF");
  if (!subscribed_) {
    pendingCount_ = 0;
    ring_.clear();
  }
}

void BLEApp::update() {
  uint32_t now = millis();

  if (!connected_ || !subscribed_) {
    ring_.clear();
    pendingCount_ = 0;
    return;
  }

  // Acumula muestras del buffer hasta completar un frame.
  Sample s;
  while (pendingCount_ < SAMPLES_PER_BATCH && ring_.available() > 0) {
    if (!ring_.pop(s)) break;
    if (pendingCount_ == 0) pendingStartMs_ = now;
    pending_[pendingCount_++] = {s.tsMs, s.kg};
  }

  // Envía cuando el frame está completo o tras un timeout de flujo.
  if (pendingCount_ >= SAMPLES_PER_BATCH ||
      (pendingCount_ > 0 && now - pendingStartMs_ >= FLUSH_TIMEOUT_MS)) {
    sendFrame();
  }
}

void BLEApp::sendFrame() {
  // Frame batched (little-endian):
  //   [0..1] uint16 secuencia
  //   [2]    uint8  nº de muestras (count)
  //   [3..]  count * (uint32 ts_ms + float kg)
  uint8_t frame[3 + 8 * SAMPLES_PER_BATCH];

  frame[0] = (uint8_t)(seq_ & 0xFF);
  frame[1] = (uint8_t)((seq_ >> 8) & 0xFF);
  frame[2] = pendingCount_;

  for (uint8_t i = 0; i < pendingCount_; i++) {
    uint32_t ts = pending_[i].tsMs;
    float kg = pending_[i].kg;
    memcpy(&frame[3 + i * 8 + 0], &ts, 4);
    memcpy(&frame[3 + i * 8 + 4], &kg, 4);
  }

  s_forceChar->setValue(frame, 3 + 8 * pendingCount_);
  s_forceChar->notify();
  seq_++;
  pendingCount_ = 0;
}

void BLEApp::onControlWrite(const std::string &cmd) {
  std::string c = cmd;
  // Normaliza: recorta espacios y final de línea.
  c.erase(c.find_last_not_of(" \t\r\n") + 1);

  char resp[128] = {0};
  if (c == "TARA") {
    if (ctx_->lastRaw) {
      int32_t raw = *ctx_->lastRaw;
      ctx_->cal->setZero(raw);
      snprintf(resp, sizeof(resp), "OK tara=%ld", (long)raw);
    } else {
      snprintf(resp, sizeof(resp), "ERR sin datos");
    }
  } else if (c.rfind("CAL ", 0) == 0) {
    float mass = atof(c.c_str() + 4);
    if (mass > 0.0f && ctx_->lastRaw) {
      ctx_->cal->setScaleFromMass(*ctx_->lastRaw, mass);
      snprintf(resp, sizeof(resp), "OK scale=%.1f", ctx_->cal->scale());
    } else {
      snprintf(resp, sizeof(resp), "ERR CAL <masa_kg>");
    }
  } else if (c == "GETCAL") {
    snprintf(resp, sizeof(resp), "zero=%.1f scale=%.1f",
             ctx_->cal->zero(), ctx_->cal->scale());
  } else if (c == "RAW") {
    int32_t raw = ctx_->lastRaw ? *ctx_->lastRaw : 0;
    uint32_t n = ctx_->sampleCount ? *ctx_->sampleCount : 0;
    float kg = ctx_->cal->toKg(raw);
    snprintf(resp, sizeof(resp), "raw=%ld kg=%.2f muestras=%lu",
             (long)raw, kg, (unsigned long)n);
  } else if (c == "STATS") {
    const Metrics &m = ctx_->metrics->get();
    snprintf(resp, sizeof(resp),
             "active=%d peak=%.1f rfd=%.1f tut=%.1f drops=%lu",
             m.active ? 1 : 0, m.peakKg, m.rfdKgS, m.tutS,
             (unsigned long)drops_);
  } else if (c == "RESET") {
    snprintf(resp, sizeof(resp), "OK reiniciando");
    s_ctrlChar->setValue(resp);
    if (connected_) s_ctrlChar->notify();
    delay(100);
    ESP.restart();
    return;
  } else if (c == "SIM_PULL" && ctx_->sim) {
    ctx_->sim->triggerPull();
    snprintf(resp, sizeof(resp), "OK pull");
  } else if (c.rfind("SIM_AUTO", 0) == 0 && ctx_->sim) {
    bool on = (c == "SIM_AUTO" || c == "SIM_AUTO 1");
    ctx_->sim->setAutoPull(on);
    snprintf(resp, sizeof(resp), "OK auto=%d", on ? 1 : 0);
  } else if (c.rfind("SIM_AUTO", 0) == 0) {
    snprintf(resp, sizeof(resp), "ERR no sim");
  } else {
    snprintf(resp, sizeof(resp), "ERR comando desconocido");
  }

  s_ctrlChar->setValue(resp);
  if (connected_) s_ctrlChar->notify();
}
