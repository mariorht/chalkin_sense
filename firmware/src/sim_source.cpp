// Chalkin Sense - Fuente simulada
// Licencia: GPL-3.0

#include "sim_source.h"

#include <Arduino.h>

#include "config.h"

static float clampKg(float f) { return f < 0.0f ? 0.0f : f; }

bool SimSource::begin() {
  lastUs_ = micros();
  pullStartMs_ = millis();
  return true;
}

uint32_t SimSource::samplePeriodUs() const {
  return 1000000UL / SAMPLE_RATE_HZ;
}

// Dispara un pull con un pico aleatorio dentro del rango configurado.
void SimSource::triggerPull() {
  pullStartMs_ = millis();
  float r = (float)random(0, 10000) / 10000.0f;
  peakKg_ = SIM_MIN_PEAK_KG + r * (SIM_MAX_PEAK_KG - SIM_MIN_PEAK_KG);
}

void SimSource::setAutoPull(bool on) { autoPull_ = on; }
bool SimSource::autoPull() const { return autoPull_; }

// Forma de la señal en kg, en función del tiempo transcurrido desde el inicio
// del pull (ms). Aproximación de una tracción real:
//   0-150ms  subida casi lineal (define el RFD)
//   150-250  sobrepico leve
//   250-2000 sostenimiento con una pequeña ondulación
//   2000-2200 relajación
float SimSource::forceAt(uint32_t nowMs) const {
  uint32_t t = nowMs - pullStartMs_;
  float f = 0.0f;

  if (t < 150) {
    f = peakKg_ * ((float)t / 150.0f);
  } else if (t < 250) {
    f = peakKg_ + ((float)(t - 150)) * 0.02f;
  } else if (t < 2000) {
    f = peakKg_ * 0.98f + 0.3f * sinf(((float)(t - 250)) * 0.02f);
  } else if (t < 2200) {
    f = peakKg_ * 0.98f * (1.0f - ((float)(t - 2000)) / 200.0f);
  }
  return clampKg(f);
}

bool SimSource::readSample(int32_t &raw) {
  uint64_t now = micros();
  if (now - lastUs_ < (uint64_t)samplePeriodUs()) {
    return false;
  }
  lastUs_ = now;

  uint32_t nowMs = millis();
  if (autoPull_ && (nowMs - pullStartMs_ > SIM_PULL_PERIOD_MS)) {
    triggerPull();
  }

  float f = forceAt(nowMs);
  f += (float)random(-50, 51) / 100.0f; // ruido +/-0.5 kg
  raw = (int32_t)(clampKg(f) * SIM_COUNTS_PER_KG);
  return true;
}
