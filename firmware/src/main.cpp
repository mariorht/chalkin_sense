// Chalkin Sense - Dinamómetro BLE de tracción para escalada
// ESP32-C3-MINI-1 + ADS1220 (ADC 24-bit) via SPI + BLE
// Licencia: GPL-3.0

#include <Arduino.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>

#include "pins.h"

const char *DEVICE_NAME = "ChalkinSense";

#define SERVICE_UUID "8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e5f"

static void setupSerial() {
  Serial.begin(115200);
  delay(100);
  Serial.println();
  Serial.printf("Chalkin Sense v%s\n", CHALKIN_SENSE_VERSION);
}

static void setupBle() {
  BLEDevice::init(DEVICE_NAME);
  BLEServer *server = BLEDevice::createServer();

  BLEService *service = server->createService(SERVICE_UUID);
  BLECharacteristic *forceChar = service->createCharacteristic(
      FORCE_CHAR_UUID,
      BLECharacteristic::PROPERTY_NOTIFY);
  BLECharacteristic *ctrlChar = service->createCharacteristic(
      CTRL_CHAR_UUID,
      BLECharacteristic::PROPERTY_WRITE | BLECharacteristic::PROPERTY_READ);

  (void)forceChar;
  (void)ctrlChar;

  service->start();
  BLEDevice::startAdvertising();
  Serial.printf("BLE iniciado: %s\n", DEVICE_NAME);
}

void setup() {
  setupSerial();
  Serial.printf("Pin SPI: SCK=%d MOSI=%d MISO=%d CS=%d DRDY=%d\n",
                PIN_SPI_SCK, PIN_SPI_MOSI, PIN_SPI_MISO, PIN_ADS1220_CS,
                PIN_ADS1220_DRDY);
  setupBle();
}

void loop() {
  delay(1000);
}
