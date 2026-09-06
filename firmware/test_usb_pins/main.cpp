// Test de mapeo real GPIO18/GPIO19 (solo para depurar el USB-C).
// Pone GPIO19 en HIGH fijo y GPIO18 en LOW fijo, sin USB ni BLE.
// Como se flashea por el micro-USB del DevKit (UART0/CP2102), no interfiere.
//
// Procedimiento:
//   1. Flashear: pio run -e esp32-c3-usbtest -t upload
//   2. Medir con polimetro en continua, referencia a GND, en los agujeros
//      del zocalo (DevKit pinchado, placa alimentada):
//        agujero "19" -> debe dar ~3.3 V
//        agujero "18" -> debe dar ~0 V
//   3. Si no coinciden, la serigrafia del clon no es de fiar: busca que
//      agujero da 3.3 V, ese es el verdadero GPIO19. Informa del hallazgo
//      antes de tocar el cableado.
//   4. Al terminar, reflashear el firmware normal: pio run -e esp32-c3 -t upload
#include <Arduino.h>

void setup() {
  Serial.begin(115200); // UART0 -> CP2102, no toca el USB nativo
  pinMode(19, OUTPUT);
  pinMode(18, OUTPUT);
  digitalWrite(19, HIGH);
  digitalWrite(18, LOW);
  Serial.println("USB_PIN_TEST: GPIO19=HIGH GPIO18=LOW");
}

void loop() {
  delay(1000);
}
