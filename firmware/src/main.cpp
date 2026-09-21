// Chalkin Sense - Dinamómetro BLE de tracción para escalada
// ESP32-C3 + fuente de muestras (SimSource | ADS1220) + NimBLE
// Licencia: GPL-3.0

#include <Arduino.h>

#include "ads1220.h"
#include "ble.h"
#include "calibration.h"
#include "config.h"
#include "log.h"
#include "ringbuffer.h"
#include "signal.h"
#include "sim_source.h"

DualPrint Log;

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
volatile uint32_t g_sampleCount = 0;
volatile uint32_t g_drdySeen = 0;

AppCtx g_ctx;

// Tarea de muestreo: lee la fuente, convierte a kg y alimenta métricas + BLE.
void samplerTask(void *arg) {
  int32_t raw;
  for (;;) {
#ifndef CHALKIN_SIM
    if (digitalRead(PIN_ADS1220_DRDY) == LOW) g_drdySeen++;
#endif
    if (g_source.readSample(raw)) {
      g_lastRaw = raw;
      g_sampleCount++;
      uint32_t ts = millis();
      float kg = g_cal.toKg(raw);
      g_metrics.feed(kg, ts);
      g_ble.pushSample(kg, ts);
#ifndef CHALKIN_SIM
      g_source.restart(); // re-lanza la siguiente conversión (single-shot polling)
#endif
    }
    vTaskDelay(1);
  }
}

void setup() {
  Log.begin(115200);
  delay(100);
  Log.println();
  Log.printf("Chalkin Sense v%s\n", CHALKIN_SENSE_VERSION);
#ifdef CHALKIN_SIM
  Log.println("Modo SIMULACION (fuente sintetica)");
#else
  Log.println("Modo REAL (ADS1220)");
#endif

  g_cal.begin();
  Log.printf("Calibracion: zero=%.1f scale=%.1f\n", g_cal.zero(), g_cal.scale());

  g_ctx.cal = &g_cal;
  g_ctx.metrics = &g_metrics;
  g_ctx.source = &g_source;
  g_ctx.lastRaw = &g_lastRaw;
  g_ctx.sampleCount = &g_sampleCount;
#ifdef CHALKIN_SIM
  g_ctx.sim = &g_source;
#endif

  g_source.begin();
#ifndef CHALKIN_SIM
  g_source.debugInfo();
#endif
  g_ble.begin(&g_ctx);

  xTaskCreate(samplerTask, "sampler", 4096, nullptr, 2, nullptr);
  Log.println("Listo.");
}

void loop() {
  g_ble.update();
#ifndef CHALKIN_SIM
  // Diagnóstico en modo REAL: imprime raw/kg/muestras/pulsos DRDY cada segundo.
  static uint32_t lastPrint = 0;
  static uint32_t lastSampleCount = 0;
  if (millis() - lastPrint >= 1000) {
    lastPrint = millis();
    Log.printf("raw=%ld kg=%.2f muestras=%lu drdy=%lu ble_conn=%d ble_sub=%d ble_frames=%lu\n",
                  (long)g_lastRaw, g_cal.toKg(g_lastRaw),
                  (unsigned long)g_sampleCount, (unsigned long)g_drdySeen,
                  g_ble.clientConnected() ? 1 : 0, g_ble.isSubscribed() ? 1 : 0,
                  (unsigned long)g_ble.framesSent());
    if (g_sampleCount == lastSampleCount && g_sampleCount != 0) {
      Log.println("ADS1220 watchdog: sin datos, reenviando START");
      g_source.restart();
    }
    lastSampleCount = g_sampleCount;
    g_source.debugInfo();
  }
#endif
  delay(1);
}
