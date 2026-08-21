// Chalkin Sense - Driver ADS1220 (ADC de 24 bits, SPI)
// Licencia: GPL-3.0
//
// IMPORTANTE: este módulo NO se compila en el entorno de simulación
// (CHALKIN_SIM). Está pendiente de prueba con el hardware real.
#pragma once

#include "source.h"

// Fuente real: ADS1220 en modo continuo, entrada diferencial AIN0/AIN1,
// referencia externa (REF3333), lectura de 24 bits disparada por DRDY.
class Ads1220Source : public ISampleSource {
public:
  bool begin() override;
  bool readSample(int32_t &raw) override;
  uint32_t samplePeriodUs() const override;
  void debugInfo(); // imprime los registros CONFIG0-3 leídos del chip
  void restart() override;

private:
  void writeRegister(uint8_t reg, uint8_t val);
  uint8_t readRegister(uint8_t reg);
  void sendCommand(uint8_t cmd);
};
