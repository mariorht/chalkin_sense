// Chalkin Sense - Calibración persistente (NVS)
// Licencia: GPL-3.0

#include "calibration.h"

#include <Preferences.h>

bool Calibration::begin() {
  Preferences p;
  p.begin(NVS_NAMESPACE, true);
  zero_ = p.getFloat(NVS_KEY_ZERO, DEFAULT_ZERO);
  scale_ = p.getFloat(NVS_KEY_SCALE, DEFAULT_SCALE);
  p.end();
  if (scale_ <= 0.0f) scale_ = DEFAULT_SCALE;
  return true;
}

void Calibration::setZero(int32_t raw) {
  zero_ = (float)raw;
  save();
}

void Calibration::setScaleFromMass(int32_t raw, float massKg) {
  if (massKg <= 0.0f) return;
  float scale = ((float)raw - zero_) / massKg;
  if (scale <= 0.0f) return;
  scale_ = scale;
  save();
}

float Calibration::toKg(int32_t raw) const {
  return ((float)raw - zero_) / scale_;
}

void Calibration::save() {
  Preferences p;
  p.begin(NVS_NAMESPACE, false);
  p.putFloat(NVS_KEY_ZERO, zero_);
  p.putFloat(NVS_KEY_SCALE, scale_);
  p.end();
}
