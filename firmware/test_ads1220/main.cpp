// Diagnóstico analógico del ADS1220: mide AIN0 y AIN1 por separado contra AVSS
// y el diferencial AIN0-AIN1, imprimiendo el valor en voltios. Sirve para ver
// si la célula está realmente polarizada o si las entradas están al aire.
//   pio run -e esp32-c3-adctest -t upload
#include <Arduino.h>
#include <SPI.h>

static const int PIN_SCK = 4, PIN_MOSI = 3, PIN_MISO = 2, PIN_CS = 5;

static void slowReset() {
  pinMode(PIN_CS, OUTPUT);   digitalWrite(PIN_CS, HIGH);
  pinMode(PIN_SCK, OUTPUT);  digitalWrite(PIN_SCK, LOW);
  pinMode(PIN_MOSI, OUTPUT); digitalWrite(PIN_MOSI, LOW);
  delay(2);
  digitalWrite(PIN_CS, LOW); delayMicroseconds(5);
  for (int i = 7; i >= 0; i--) {
    digitalWrite(PIN_MOSI, (0x06 >> i) & 1);
    delayMicroseconds(5);
    digitalWrite(PIN_SCK, HIGH); delayMicroseconds(5);
    digitalWrite(PIN_SCK, LOW);  delayMicroseconds(5);
  }
  digitalWrite(PIN_CS, HIGH); delay(10);
}

static void wreg(uint8_t reg, uint8_t val) {
  SPI.beginTransaction(SPISettings(4000000, MSBFIRST, SPI_MODE1));
  digitalWrite(PIN_CS, LOW);
  SPI.transfer(0x40 | (reg << 2));
  SPI.transfer(val);
  digitalWrite(PIN_CS, HIGH);
  SPI.endTransaction();
  delayMicroseconds(20);
}

static int32_t readConv() {
  SPI.beginTransaction(SPISettings(4000000, MSBFIRST, SPI_MODE1));
  digitalWrite(PIN_CS, LOW);
  uint32_t t0 = millis();
  while (digitalRead(6) != LOW) {      // espera a DRDY bajo
    if (millis() - t0 > 100) break;    // timeout de seguridad
  }
  int32_t d = 0;
  for (int i = 0; i < 3; i++) d = (d << 8) | SPI.transfer(0x00);
  digitalWrite(PIN_CS, HIGH);
  SPI.endTransaction();
  d = (d << 8) >> 8;                    // signo 24->32
  return d;
}

// Mide una config dada y devuelve el valor crudo medio de N lecturas.
static int32_t measure(uint8_t cfg0, const char *name) {
  wreg(0, cfg0);
  wreg(1, 0x80); // 330 SPS continuo
  wreg(2, 0x40); // referencia externa REFP0/REFN0 (3.3 V)
  wreg(3, 0x00);
  // arranca
  SPI.beginTransaction(SPISettings(4000000, MSBFIRST, SPI_MODE1));
  digitalWrite(PIN_CS, LOW); SPI.transfer(0x08); digitalWrite(PIN_CS, HIGH);
  SPI.endTransaction();
  delay(50);
  int64_t acc = 0; int n = 8;
  for (int i = 0; i < n; i++) acc += readConv();
  int32_t mean = (int32_t)(acc / n);
  float vref = 3.3f;
  float gain = 1.0f;
  uint8_t g = (cfg0 >> 1) & 0x07;
  if (g == 7) gain = 128; else if (g == 6) gain = 64; else if (g == 5) gain = 32;
  else if (g == 4) gain = 16; else if (g == 3) gain = 8; else if (g == 2) gain = 4;
  else if (g == 1) gain = 2;
  float volts = (float)mean / 8388608.0f * vref / gain;
  USBSerial.printf("%-22s cfg0=%02X raw=%ld  ~%.4f V\n", name, cfg0, (long)mean, volts);
  // para
  SPI.beginTransaction(SPISettings(4000000, MSBFIRST, SPI_MODE1));
  digitalWrite(PIN_CS, LOW); SPI.transfer(0x0A); digitalWrite(PIN_CS, HIGH);
  SPI.endTransaction();
  delay(5);
  return mean;
}

void setup() {
  USBSerial.begin(115200);
  delay(300);
  slowReset();
  SPI.begin(PIN_SCK, PIN_MISO, PIN_MOSI, PIN_CS);

  USBSerial.println();
  USBSerial.println("==== ADS1220 MEDIDAS (Vref=3.3V) ====");
  // Single-ended contra AVSS: MUX=1000/1001, gain 1, PGA bypass (0x81/0x91)
  measure(0x81, "AIN0 vs AVSS");
  measure(0x91, "AIN1 vs AVSS");
  // Diferencial AIN0-AIN1 (MUX=0000). gain 1 (PGA bypass -> 0x01) y 128 (0x0E)
  measure(0x01, "AIN0-AIN1 gain 1");
  measure(0x0E, "AIN0-AIN1 gain 128");
  USBSerial.println("=====================================");
}

void loop() {
  USBSerial.println();
  USBSerial.println("==== ADS1220 MEDIDAS (Vref=3.3V) ====");
  measure(0x81, "AIN0 vs AVSS");
  measure(0x91, "AIN1 vs AVSS");
  measure(0x01, "AIN0-AIN1 gain 1");
  measure(0x0E, "AIN0-AIN1 gain 128");
  USBSerial.println("=====================================");
  delay(3000);
}
