# Chalkin Sense · App Android

Aplicación Android nativa para el dinamómetro BLE **Chalkin Sense**. Reproduce y
amplía el laboratorio que ya existe en Chalkin (`/sense`), pero como app
independiente, offline y sin cuenta.

- **Paquete:** `es.chalkin.sense`
- **Nombre:** Chalkin Sense
- **Android mínimo:** 10 (API 29)
- **Tecnología:** Kotlin + Jetpack Compose + Room + DataStore
- **Licencia:** GPL-3.0 (ver `../LICENSE`)

## Capturas

| Medir | Historial | Ajustes |
| :---: | :---: | :---: |
| ![Medir](docs/screenshots/measure.png) | ![Historial](docs/screenshots/history.png) | ![Ajustes](docs/screenshots/settings.png) |

![Onboarding](docs/screenshots/onboarding.png)

## Estado

**Release v0.1.0 publicada:**
[ChalkinSense-0.1.0.apk](https://github.com/mariorht/chalkin_sense/releases/download/app-v0.1.0/ChalkinSense-0.1.0.apk)

Validación actual: emulador Android 15, arranque en Android 10 y móvil real
Android 17. Pendiente: conexión BLE con el sensor físico.

Primera versión publicada:

- Onboarding de 3 pasos (ES/EN).
- Conexión BLE nativa con `ChalkinSense`: escaneo, GATT, MTU, notificaciones y
  reconexión al último sensor.
- Protocolo v1.0.0 portado del SDK JS, con detección de paquetes perdidos.
- Métricas idénticas al SDK: pico, media, RFD, TUT, duración, tasa real.
- Gráfica de 6 s y detección de pull (2,0 kg / 1,0 kg).
- Calibración guiada (`TARA`, `CAL`, `GETCAL`) y panel avanzado (`STATS`, `RESET`).
- Sesión automática desde el primer pull, guardado local y cierre al desconectar.
- Historial con detalle, etiquetas, notas, renombrado y borrado.
- Modo demo oculto (activación: 7 toques en la versión; visible por defecto en debug).
- Pantalla de ajustes, auto-conexión, peso patrón, pantalla encendida y borrado de historial.
- Español e inglés, tema claro con los tokens visuales de Chalkin.

Pendiente / siguiente fase:

- Prueba con el sensor físico y ajuste fino de MTU/reconexión.
- Exportación CSV/JSON (fuera del alcance de la v1).
- Servicio en primer plano (la v1 mantiene la pantalla encendida).

## Instalar en un móvil

Descarga la APK del [release v0.1.0](https://github.com/mariorht/chalkin_sense/releases/tag/app-v0.1.0)
o instálala por ADB:

```bash
adb install -r ChalkinSense-0.1.0.apk
```

Si tenías instalada la build **debug**, desinstálala antes: la APK de release
está firmada con otra clave y Android no permite actualizarla encima.

También puedes conectar el móvil por Wi-Fi con Depuración inalámbrica:

```bash
adb pair IP:PUERTO_EMPAREJAMIENTO CODIGO
adb connect IP:PUERTO_CONEXION
adb install -r ruta/a/ChalkinSense-0.1.0.apk
```

Para desarrollo, la build debug se instala igual desde
`android/app/build/outputs/apk/debug/app-debug.apk`.

## Firma de release

La firma se configura en `android/keystore.properties` (ignorado por git) o con
las variables `CHALKIN_KEYSTORE_FILE`, `CHALKIN_KEYSTORE_PASSWORD`,
`CHALKIN_KEY_ALIAS` y `CHALKIN_KEY_PASSWORD`.

```bash
cp android/keystore.properties.example android/keystore.properties
# edita el archivo con la ruta y las contraseñas del keystore
cd android
./gradlew :app:assembleRelease
```

El APK firmado queda en `android/app/build/outputs/apk/release/app-release.apk`.
Puedes comprobarlo con:

```bash
apksigner verify --print-certs app/build/outputs/apk/release/app-release.apk
```

Conserva el keystore y sus contraseñas: sin ellos no se pueden publicar
actualizaciones con la misma identidad.

## Lanzar el emulador

Desde la raíz del repositorio:

```bash
./scripts/android-emulator.sh
```

El script detecta el SDK y el JDK, arranca el AVD `chalkin_test` si no está en
marcha, compila la APK si hay cambios, la instala, pone la app en español y la
abre. El emulador queda ejecutándose en segundo plano aunque cierres la terminal.

Opciones útiles:

```bash
./scripts/android-emulator.sh --build        # fuerza compilación
./scripts/android-emulator.sh --no-build     # usa la APK existente
./scripts/android-emulator.sh --clear-data   # vuelve a mostrar el onboarding
./scripts/android-emulator.sh --headless     # sin ventana
./scripts/android-emulator.sh --avd chalkin_api29
./scripts/android-emulator.sh --help
```

Si el AVD no existe, el script muestra el comando exacto para crearlo.

## Compilar

Requisitos:

- JDK 21 (el SDK de Android necesita `jlink`; el JRE 17 de algunas distros no lo incluye).
- Android SDK Platform 35 y Build Tools 35.0.0.

```bash
cd android
export ANDROID_HOME=$HOME/Android/Sdk
./gradlew :app:assembleDebug
```

APK de debug:

```
android/app/build/outputs/apk/debug/app-debug.apk
```

Tests y lint:

```bash
./gradlew :app:testDebugUnitTest
./gradlew :app:lintDebug
```

## Probar con el sensor

1. Instala el APK en un móvil Android 10 o superior.
2. Enciende el Chalkin Sense y comprueba que anuncia `ChalkinSense`.
3. Abre la app, concede Bluetooth (y ubicación en Android 10/11) y pulsa
   **Conectar**.
4. La app negocia MTU 247 y activa las notificaciones de fuerza y control.
5. Haz un pull por encima de 2,0 kg y suéltalo por debajo de 1,0 kg: aparecerá el
   resumen y se creará la sesión.
6. Calibra desde **Calibrar**: cero → peso patrón → verificación.

Para desarrollo sin hardware, usa el firmware `esp32-c3-sim` y los comandos
`SIM_PULL` / `SIM_AUTO` desde el panel avanzado (modo desarrollador).

## Arquitectura

```
app/src/main/java/es/chalkin/sense/
├── ble/          SenseProtocol, SenseBleClient, estados y dispositivos
├── domain/       ForceMetrics (port exacto de sdk/js/metrics.js)
├── demo/         Fuente sintética de fuerza
├── data/         Room (sesiones/pulls), repositorio y DataStore
├── ui/           Tema Chalkin, navegación, onboarding, medir, historial, ajustes
└── MainActivity.kt
```

- `SenseProtocol` y `ForceMetrics` son Kotlin puro y tienen tests JVM.
- `SenseBleClient` aísla Android BLE del resto de la app.
- `MeasureViewModel` une BLE, métricas, sesión automática y comandos.
- Room guarda solo el resumen de cada pull (sin curvas), como se decidió para la v1.

## Permisos

- Android 12+: `BLUETOOTH_SCAN` (con `neverForLocation`) y `BLUETOOTH_CONNECT`.
- Android 10–11: `ACCESS_FINE_LOCATION` (el sistema lo exige para escanear BLE).
- `bluetooth_le` es requisito de hardware.
- No se declara `INTERNET`: la app es completamente offline.

## Modo demo y modo desarrollador

- En builds **debug** el modo demo está activo por defecto para poder probar sin sensor.
- En builds **release** está oculto: se activa tocando 7 veces la versión en Ajustes.
- Los pulls de demo **no** se guardan en el historial.

## Tests

```bash
./gradlew :app:testDebugUnitTest
```

Cubren:

- Tramas válidas, vacías, truncadas, `count` inválido y huecos de secuencia.
- Umbrales de pull, TUT, pico, media, RFD, ventana de 6 s, reinicio de timestamp,
  paquetes perdidos y tasa efectiva.

## Licencia y atribución

El protocolo y las métricas son un port del SDK de `chalkin_sense`
(`sdk/js/protocol.js` y `sdk/js/metrics.js`), publicado bajo GPL-3.0.
La app se distribuye bajo la misma licencia.
