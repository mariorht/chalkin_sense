// Chalkin Sense - Fuente de datos sintética (desarrollo sin hardware)
// Licencia: GPL-3.0
#pragma once

#include "config.h"
#include "source.h"

// Genera una señal de fuerza sintética a SAMPLE_RATE_HZ: ruido en reposo y,
// de forma automática o mediante el comando SIM_PULL, un "pull" con forma
// realista (subida rápida, sostenimiento y caída).
class SimSource : public ISampleSource {
public:
  bool begin() override;
  bool readSample(int32_t &raw) override;
  uint32_t samplePeriodUs() const override;

  void triggerPull();        // comando SIM_PULL
  void setAutoPull(bool on); // comando SIM_AUTO <0|1>
  bool autoPull() const;

private:
  float forceAt(uint32_t nowMs) const;

  uint64_t lastUs_ = 0;
  uint32_t pullStartMs_ = 0;
  float peakKg_ = SIM_MIN_PEAK_KG;
  bool autoPull_ = (SIM_AUTO_PULL != 0);
};
