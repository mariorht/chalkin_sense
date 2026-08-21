// Chalkin Sense - Interfaz de fuente de muestras (SIM o ADS1220)
// Licencia: GPL-3.0
#pragma once

#include <cstdint>

// Cualquier fuente de muestras (simulada o el ADC real) debe implementar
// esta interfaz. El resto del firmware no sabe de dónde vienen los datos.
class ISampleSource {
public:
  virtual ~ISampleSource() = default;

  // Inicializa el hardware (o la línea de base temporal en simulación).
  virtual bool begin() = 0;

  // No bloqueante: devuelve true si hay una muestra nueva, y la escribe en raw.
  virtual bool readSample(int32_t &raw) = 0;

  // Periodo nominal entre muestras, en microsegundos.
  virtual uint32_t samplePeriodUs() const = 0;
  virtual void restart() {} // para ADS1220: relanza START (no hace nada en sim)
};
