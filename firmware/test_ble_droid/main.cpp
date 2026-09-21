// Servidor BLE mínimo con la pila integrada del core (bluedroid), para
// comparar con NimBLE en la misma placa.   pio run -e esp32-c3-bledroid -t upload
#include <Arduino.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>

#define SVC "8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e5f"
#define CH_NOTIFY "8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e60"

static BLECharacteristic *s_notify = nullptr;
static volatile bool s_conn = false;

class SrvCB : public BLEServerCallbacks {
  void onConnect(BLEServer *s) override {
    s_conn = true;
    USBSerial.println("BD: connected");
  }
  void onDisconnect(BLEServer *s) override {
    s_conn = false;
    USBSerial.println("BD: disconnected");
    BLEDevice::startAdvertising();
  }
};

void setup() {
  USBSerial.begin(115200);
  delay(400);
  USBSerial.println("BD: init");
  BLEDevice::init("ChalkinSense");
  BLEServer *server = BLEDevice::createServer();
  server->setCallbacks(new SrvCB());
  BLEService *svc = server->createService(SVC);
  s_notify = svc->createCharacteristic(CH_NOTIFY, BLECharacteristic::PROPERTY_NOTIFY);
  svc->start();
  BLEAdvertising *adv = BLEDevice::getAdvertising();
  adv->addServiceUUID(SVC);
  adv->start();
  USBSerial.println("BD: advertising");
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
