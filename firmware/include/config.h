// Chalkin Sense - Configuración central del firmware
// Licencia: GPL-3.0
#pragma once

// --- Versión ---
#ifndef CHALKIN_SENSE_VERSION
#define CHALKIN_SENSE_VERSION "1.0.0"
#endif

// --- Pines ---
// El mapeo coincide con el header del ESP32-C3-DevKitM-1: el mismo sirve
// para desarrollo con cables dupont y para la placa final.
#define PIN_SPI_SCK     GPIO_NUM_4
#define PIN_SPI_MOSI    GPIO_NUM_3
#define PIN_SPI_MISO    GPIO_NUM_2
#define PIN_ADS1220_CS  GPIO_NUM_5
#define PIN_ADS1220_DRDY GPIO_NUM_6

// --- Muestreo ---
// Frecuencia de muestreo de la fuente (SIM o real).
#ifndef SAMPLE_RATE_HZ
#define SAMPLE_RATE_HZ 330
#endif

// Registro de datos del ADS1220 (bits DR[2:0], posiciones 7:5 del CONFIG1):
// 175 SPS = 011<<5 = 0x60, 330 SPS = 100<<5 = 0x80 (modo continuo CM=0).
#define ADS1220_SPS_175 0x60U
#define ADS1220_SPS_330 0x80U
#define SAMPLES_PER_SECOND ADS1220_SPS_330

// --- Streaming BLE ---
// Muestras por notificación (frame batched: 3 bytes cabecera + 8*N datos).
#define SAMPLES_PER_BATCH 8

// --- BLE ---
#define BLE_DEVICE_NAME  "ChalkinSense"
#define SERVICE_UUID     "8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e5f"
#define FORCE_CHAR_UUID  "8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e60"
#define CTRL_CHAR_UUID   "8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e61"

// --- NVS (calibración persistente) ---
#define NVS_NAMESPACE "chalkin"
#define NVS_KEY_ZERO  "adc_zero"
#define NVS_KEY_SCALE "adc_scale"

// --- Calibración por defecto ---
// En SIM, 1 raw = 1 g (scale=1000 raw/kg) para que el valor leído sea directo.
#define DEFAULT_ZERO  0.0f
#define DEFAULT_SCALE 1000.0f

// --- Fuente simulada ---
#define SIM_PULL_PERIOD_MS 6000   // cada cuánto se genera un "pull" automático
#define SIM_AUTO_PULL 1           // generar pulls automáticamente
#define SIM_MIN_PEAK_KG 20.0f
#define SIM_MAX_PEAK_KG 50.0f
#define SIM_COUNTS_PER_KG 1000.0f // resolución del sim (1 raw = 1 g)
