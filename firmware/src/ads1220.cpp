// Chalkin Sense - Driver ADS1220
// Licencia: GPL-3.0

#include "ads1220.h"

#include <Arduino.h>
#include <SPI.h>

#include "log.h"

#include "config.h"

// Opcodes y registros (ver hoja de datos ADS1220).
#define ADS1220_CMD_START 0x08U
#define ADS1220_CMD_STOP  0x0AU
#define ADS1220_WREG_BASE 0x40U  // 0x40 | (reg << 1) | R/W

// CONFIG0: diagnóstico: MUX AIN0-AIN1 (00), ganancia 1 (000) para no saturar.
// Normal de operación: ganancia 128 (0111) → 0x1E; de prueba: ganancia 1 → 0x00.
#define ADS1220_CFG0 0x00U
// CONFIG1: SAMPLES_PER_SECOND (DR[2:0] + modo continuo CM=00).
#define ADS1220_CFG1 SAMPLES_PER_SECOND
// CONFIG2: diagnóstico: referencia interna 2.048V (VREF=0 → 0x00).
// Normal: externa REFP0/REFN0 → 0x80. Prueba: interna → 0x00.
#define ADS1220_CFG2 0x00U
// CONFIG3: sensor de temperatura desactivado, IDAC off.
#define ADS1220_CFG3 0x00U

// Velocidad SPI del ADS1220: hasta ~10 MHz según datasheet.
#define ADS1220_SPI_FREQ 4000000UL

bool Ads1220Source::begin() {
  SPI.begin(PIN_SPI_SCK, PIN_SPI_MISO, PIN_SPI_MOSI, PIN_ADS1220_CS);
  pinMode(PIN_ADS1220_DRDY, INPUT_PULLUP);
  digitalWrite(PIN_ADS1220_CS, HIGH);

  writeRegister(0, ADS1220_CFG0);
  writeRegister(1, ADS1220_CFG1);
  writeRegister(2, ADS1220_CFG2);
  writeRegister(3, ADS1220_CFG3);
  sendCommand(ADS1220_CMD_START); // inicia la conversión continua
  return true;
}

uint32_t Ads1220Source::samplePeriodUs() const {
  return 1000000UL / SAMPLE_RATE_HZ;
}

void Ads1220Source::restart() { sendCommand(ADS1220_CMD_START); }

void Ads1220Source::debugInfo() {
  Log.printf("ADS1220 regs: CFG0=%02X CFG1=%02X CFG2=%02X CFG3=%02X\n",
                readRegister(0), readRegister(1), readRegister(2), readRegister(3));
  Log.printf("  esperados:     CFG0=%02X CFG1=%02X CFG2=%02X CFG3=%02X\n",
                ADS1220_CFG0, ADS1220_CFG1, ADS1220_CFG2, ADS1220_CFG3);
}

void Ads1220Source::writeRegister(uint8_t reg, uint8_t val) {
  // ADS1220: 1.er byte = 0100 rrr 000 (WREG), rrr en bits 5:3, nnn=000 (1 registro).
  SPI.beginTransaction(SPISettings(ADS1220_SPI_FREQ, MSBFIRST, SPI_MODE1));
  digitalWrite(PIN_ADS1220_CS, LOW);
  SPI.transfer(0x40U | (reg << 2));
  SPI.transfer(val);
  digitalWrite(PIN_ADS1220_CS, HIGH);
  SPI.endTransaction();
  delayMicroseconds(10);
}

uint8_t Ads1220Source::readRegister(uint8_t reg) {
  // ADS1220: 1.er byte = 0010 rrr 000 (RREG), rrr en bits 5:3.
  SPI.beginTransaction(SPISettings(ADS1220_SPI_FREQ, MSBFIRST, SPI_MODE1));
  digitalWrite(PIN_ADS1220_CS, LOW);
  SPI.transfer(0x20U | (reg << 2)); // opcode RREG
  uint8_t val = SPI.transfer(0x00);
  digitalWrite(PIN_ADS1220_CS, HIGH);
  SPI.endTransaction();
  delayMicroseconds(10);
  return val;
}

void Ads1220Source::sendCommand(uint8_t cmd) {
  SPI.beginTransaction(SPISettings(ADS1220_SPI_FREQ, MSBFIRST, SPI_MODE1));
  digitalWrite(PIN_ADS1220_CS, LOW);
  SPI.transfer(cmd);
  digitalWrite(PIN_ADS1220_CS, HIGH);
  SPI.endTransaction();
  delayMicroseconds(10);
}

bool Ads1220Source::readSample(int32_t &raw) {
  // DRDY es activo bajo: en modo continuo marca cada nueva conversión.
  if (digitalRead(PIN_ADS1220_DRDY) != LOW) {
    return false;
  }

  SPI.beginTransaction(SPISettings(ADS1220_SPI_FREQ, MSBFIRST, SPI_MODE1));
  digitalWrite(PIN_ADS1220_CS, LOW);
  int32_t data = 0;
  for (int i = 0; i < 3; i++) {
    data = (data << 8) | SPI.transfer(0x00);
  }
  digitalWrite(PIN_ADS1220_CS, HIGH);
  SPI.endTransaction();

  raw = (data << 8) >> 8; // extiende el signo de 24 a 32 bits
  return true;
}
