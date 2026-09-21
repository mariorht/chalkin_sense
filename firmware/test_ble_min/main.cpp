// Servidor BLE mínimo (NimBLE) para aislar problemas de descubrimiento GATT.
// Misma librería y core que el firmware real, pero sin tareas ni ADC.
//   pio run -e esp32-c3-blemin -t upload
#include <Arduino.h>
#include <NimBLEDevice.h>

#define SVC "8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e5f"
#define CH_NOTIFY "8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e60"
#define CH_WRITE "8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e61"

static NimBLECharacteristic *s_notify = nullptr;
static volatile bool s_conn = false;

class SrvCB : public NimBLEServerCallbacks {
  void onConnect(NimBLEServer *s) override {
    s_conn = true;
    USBSerial.println("MIN: connected");
  }
  void onDisconnect(NimBLEServer *s) override {
    s_conn = false;
    USBSerial.println("MIN: disconnected");
    NimBLEDevice::startAdvertising();
  }
};

void setup() {
  USBSerial.begin(115200);
  delay(400);
  USBSerial.println("MIN: init");
  NimBLEDevice::init("ChalkinSense");
  NimBLEServer *server = NimBLEDevice::createServer();
  server->setCallbacks(new SrvCB());
  NimBLEService *svc = server->createService(SVC);
  s_notify = svc->createCharacteristic(CH_NOTIFY, NIMBLE_PROPERTY::NOTIFY);
  svc->createCharacteristic(CH_WRITE, NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::WRITE);
  svc->start();
  NimBLEAdvertising *adv = NimBLEDevice::getAdvertising();
  adv->addServiceUUID(SVC);
  adv->setScanResponse(true);
  adv->setName("ChalkinSense");
  adv->start();
  USBSerial.println("MIN: advertising");
}

void loop() {
  static uint32_t t = 0;
  if (s_conn && millis() - t > 500) {
    t = millis();
    uint8_t b[4] = {1, 2, 3, 4};
    s_notify->setValue(b, sizeof(b));
    s_notify->notify();
  }
  delay(10);
}
