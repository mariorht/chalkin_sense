// Chalkin Sense - Dinamómetro BLE de tracción para escalada
// ESP32-C3 + fuente de muestras (SimSource | ADS1220) + NimBLE
// Licencia: GPL-3.0

#include <Arduino.h>

#include "ads1220.h"
#include "ble.h"
#include "calibration.h"
#include "config.h"
#include "ringbuffer.h"
#include "signal.h"
#include "sim_source.h"

// --- Estado global de la aplicación ---
Calibration g_cal;
SignalMetrics g_metrics;
BLEApp g_ble;

#ifdef CHALKIN_SIM
SimSource g_source;
#else
Ads1220Source g_source;
#endif

volatile int32_t g_lastRaw = 0;

AppCtx g_ctx;

// Tarea de muestreo: lee la fuente, convierte a kg y alimenta métricas + BLE.
void samplerTask(void *arg) {
  int32_t raw;
  for (;;) {
    if (g_source.readSample(raw)) {
      g_lastRaw = raw;
      uint32_t ts = millis();
      float kg = g_cal.toKg(raw);
      g_metrics.feed(kg, ts);
      g_ble.pushSample(kg, ts);
    }
    vTaskDelay(1);
  }
}

void setup() {
  Serial.begin(115200);
  delay(100);
  Serial.println();
  Serial.printf("Chalkin Sense v%s\n", CHALKIN_SENSE_VERSION);
#ifdef CHALKIN_SIM
  Serial.println("Modo SIMULACION (fuente sintetica)");
#else
  Serial.println("Modo REAL (ADS1220)");
#endif

  g_cal.begin();
  Serial.printf("Calibracion: zero=%.1f scale=%.1f\n", g_cal.zero(), g_cal.scale());

  g_ctx.cal = &g_cal;
  g_ctx.metrics = &g_metrics;
  g_ctx.source = &g_source;
  g_ctx.lastRaw = &g_lastRaw;
#ifdef CHALKIN_SIM
  g_ctx.sim = &g_source;
#endif

  g_source.begin();
  g_ble.begin(&g_ctx);

  xTaskCreate(samplerTask, "sampler", 4096, nullptr, 2, nullptr);
  Serial.println("Listo.");
}

void loop() {
  g_ble.update();
  delay(1);
}
