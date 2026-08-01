// Chalkin Sense - Definición de pines y constantes del proyecto
// Licencia: GPL-3.0

#pragma once

// --- Versión ---
#ifndef CHALKIN_SENSE_VERSION
#define CHALKIN_SENSE_VERSION "0.1.0"
#endif

// --- SPI (ADS1220) ---
// ESP32-C3 default SPI (FSPI / SPI2_HOST)
#define PIN_SPI_SCK GPIO_NUM_4
#define PIN_SPI_MOSI GPIO_NUM_3
#define PIN_SPI_MISO GPIO_NUM_2
#define PIN_ADS1220_CS GPIO_NUM_5
#define PIN_ADS1220_DRDY GPIO_NUM_6

// --- Configuración ADC ---
// Modos de muestreo del ADS1220 (seleccionables)
#define ADS1220_SPS_175 0x14U
#define ADS1220_SPS_330 0x1CU

#define SAMPLES_PER_SECOND ADS1220_SPS_330

// --- BLE ---
#define FORCE_CHAR_UUID "8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e60"
#define CTRL_CHAR_UUID  "8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e61"

// --- Calibración (NVS) ---
#define NVS_NAMESPACE "chalkin"
#define NVS_KEY_ZERO "adc_zero"
#define NVS_KEY_SCALE "adc_scale"
