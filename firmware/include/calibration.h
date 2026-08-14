// Chalkin Sense - Calibración persistente (NVS)
// Licencia: GPL-3.0
#pragma once

#include <cstdint>

#include "config.h"

// Conversión crudo -> kg:
//   kg = (raw - zero) / scale
// La tara (zero) y el factor de escala (raw por kg) se guardan en NVS.
class Calibration {
public:
  bool begin();                  // carga desde NVS (usa defaults si no hay datos)
  void setZero(int32_t raw);     // comando TARA
  void setScaleFromMass(int32_t raw, float massKg); // comando CAL <masa>
  float toKg(int32_t raw) const;
  float zero() const { return zero_; }
  float scale() const { return scale_; }

private:
  void save();
  float zero_ = DEFAULT_ZERO;
  float scale_ = DEFAULT_SCALE;
};
