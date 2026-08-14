// Chalkin Sense - Métricas de señal (peak, RFD, TUT)
// Licencia: GPL-3.0
#pragma once

#include <cstdint>

#define PULL_THRESHOLD_KG 2.0f // fuerza que inicia un "pull" (sesión)
#define PULL_RELEASE_KG   1.0f // histéresis para cerrar la sesión
#define RFD_WINDOW_MS     200  // ventana del RFD (primeros ms del pull)

struct Metrics {
  float peakKg = 0.0f;  // fuerza máxima del pull actual
  float rfdKgS = 0.0f;  // pendiente máxima (kg/s) en los primeros 200 ms
  float tutS = 0.0f;    // tiempo bajo tensión del pull actual
  bool active = false;  // hay un pull en curso
  uint32_t sessionStartMs = 0;
};

// Detecta pulls (fuerza por encima del umbral) y va acumulando métricas
// de la sesión en curso. Se reinician con reset() (p. ej. al conectar BLE).
class SignalMetrics {
public:
  void feed(float kg, uint32_t nowMs);
  void reset();
  const Metrics &get() const { return m_; }

private:
  Metrics m_;
  float lastKg_ = 0.0f;
  uint32_t lastMs_ = 0;
};
