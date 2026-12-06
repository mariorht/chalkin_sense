#!/usr/bin/env bash
# Chalkin Sense — lanza el emulador Android con la app instalada.
# Licencia: GPL-3.0
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
ANDROID_DIR="$REPO_ROOT/android"

APP_ID="es.chalkin.sense"
ACTIVITY="$APP_ID/.MainActivity"
DEFAULT_AVD="chalkin_test"
DEFAULT_APK="$ANDROID_DIR/app/build/outputs/apk/debug/app-debug.apk"

AVD="${ANDROID_AVD:-$DEFAULT_AVD}"
HEADLESS=0
WIPE=0
CLEAR_DATA=0
BUILD_MODE="auto" # auto | force | never
LOCALE="${APP_LOCALE:-es-ES}"
APK_OVERRIDE=""

usage() {
    cat <<EOF
Uso: $(basename "$0") [opciones]

Arranca el emulador de Android (si no está en marcha), compila la app si hay
cambios, instala la APK debug y abre Chalkin Sense.

Opciones:
  --avd NOMBRE       AVD a usar (por defecto: $DEFAULT_AVD)
  --headless         Arranca sin ventana
  --wipe             Borra los datos del emulador al arrancar (destructivo)
  --clear-data       Borra los datos de la app (vuelve a mostrar el onboarding)
  --build            Fuerza la compilación antes de instalar
  --no-build         No compila; usa la APK existente
  --apk RUTA         Usa una APK concreta
  --locale LOCALE    Idioma de la app, p. ej. es-ES, en, none (por defecto: es-ES)
  -h, --help         Muestra esta ayuda

Variables de entorno:
  ANDROID_HOME / ANDROID_SDK_ROOT   SDK de Android
  ANDROID_AVD                       AVD por defecto
  APP_LOCALE                        Idioma por defecto
  JAVA_HOME                         JDK para compilar

Ejemplos:
  ./scripts/android-emulator.sh
  ./scripts/android-emulator.sh --build
  ./scripts/android-emulator.sh --clear-data --build
  ./scripts/android-emulator.sh --avd chalkin_api29
EOF
}

say() { printf '%s\n' "$*"; }
warn() { printf 'Aviso: %s\n' "$*" >&2; }
die() { printf 'Error: %s\n' "$*" >&2; exit 1; }

while [[ $# -gt 0 ]]; do
    case "$1" in
        --avd)
            [[ $# -ge 2 ]] || die "--avd necesita un nombre"
            AVD="$2"
            shift 2
            ;;
        --headless)
            HEADLESS=1
            shift
            ;;
        --wipe)
            WIPE=1
            shift
            ;;
        --clear-data)
            CLEAR_DATA=1
            shift
            ;;
        --build)
            BUILD_MODE="force"
            shift
            ;;
        --no-build)
            BUILD_MODE="never"
            shift
            ;;
        --apk)
            [[ $# -ge 2 ]] || die "--apk necesita una ruta"
            APK_OVERRIDE="$2"
            shift 2
            ;;
        --locale)
            [[ $# -ge 2 ]] || die "--locale necesita un valor"
            LOCALE="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            die "Opción desconocida: $1 (usa --help)"
            ;;
    esac
done

APK="${APK_OVERRIDE:-$DEFAULT_APK}"

detect_sdk() {
    local candidates=()
    local sdkline

    [[ -n "${ANDROID_HOME:-}" ]] && candidates+=("$ANDROID_HOME")
    [[ -n "${ANDROID_SDK_ROOT:-}" ]] && candidates+=("$ANDROID_SDK_ROOT")

    if [[ -f "$ANDROID_DIR/local.properties" ]]; then
        sdkline="$(sed -n 's/^sdk\.dir=//p' "$ANDROID_DIR/local.properties" | head -1)"
        [[ -n "$sdkline" ]] && candidates+=("$sdkline")
    fi

    candidates+=(
        "$HOME/Android/Sdk"
        "$HOME/Android/sdk"
        "/opt/android-sdk"
        "/usr/lib/android-sdk"
    )

    local candidate
    for candidate in "${candidates[@]}"; do
        if [[ -x "$candidate/platform-tools/adb" ]]; then
            printf '%s\n' "$candidate"
            return 0
        fi
    done
    return 1
}

pick_java() {
    local candidate
    for candidate in \
        "${JAVA_HOME:-}" \
        "/usr/lib/jvm/java-21-openjdk-amd64" \
        "/usr/lib/jvm/java-17-openjdk-amd64"; do
        if [[ -x "$candidate/bin/java" && -x "$candidate/bin/jlink" ]]; then
            printf '%s\n' "$candidate"
            return 0
        fi
    done

    if command -v java >/dev/null 2>&1; then
        candidate="$(dirname "$(dirname "$(readlink -f "$(command -v java)")")")"
        if [[ -x "$candidate/bin/java" ]]; then
            printf '%s\n' "$candidate"
            return 0
        fi
    fi
    return 1
}

find_running_avd() {
    local serial state avd
    while read -r serial state; do
        [[ "$state" == "device" ]] || continue
        avd="$("$ADB" -s "$serial" emu avd name 2>/dev/null | head -1 | tr -d '\r' || true)"
        if [[ "$avd" == "$AVD" ]]; then
            printf '%s\n' "$serial"
            return 0
        fi
    done < <("$ADB" devices | awk 'NR > 1 && $1 ~ /^emulator-/ { print $1, $2 }')
    return 1
}

wait_for_boot() {
    local serial="$1"
    local boot=""
    local i

    say "Esperando a que Android termine de arrancar…"
    for i in $(seq 1 120); do
        boot="$("$ADB" -s "$serial" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
        if [[ "$boot" == "1" ]]; then
            break
        fi
        sleep 2
    done

    [[ "$boot" == "1" ]] || die "Android no terminó de arrancar en el tiempo esperado."

    for i in $(seq 1 30); do
        if "$ADB" -s "$serial" shell pm path android >/dev/null 2>&1; then
            return 0
        fi
        sleep 1
    done
    die "El gestor de paquetes del emulador no está disponible."
}

focus_window() {
    [[ "$HEADLESS" -eq 1 ]] && return 0
    if command -v wmctrl >/dev/null 2>&1; then
        wmctrl -a "$AVD" 2>/dev/null || true
    elif command -v xdotool >/dev/null 2>&1; then
        xdotool search --name "$AVD" windowactivate 2>/dev/null || true
    fi
}

# ---------------------------------------------------------------- SDK y JDK

SDK="$(detect_sdk)" || die "No se encontró el SDK de Android. Define ANDROID_HOME."
ADB="$SDK/platform-tools/adb"
EMULATOR="$SDK/emulator/emulator"
SDKMANAGER="$SDK/cmdline-tools/latest/bin/sdkmanager"
AVDMANAGER="$SDK/cmdline-tools/latest/bin/avdmanager"

[[ -x "$ADB" ]] || die "No existe adb en $ADB"
[[ -x "$EMULATOR" ]] || die "No existe el emulador en $EMULATOR. Instálalo con: sdkmanager \"emulator\""

if ! "$EMULATOR" -list-avds | grep -Fxq "$AVD"; then
    cat >&2 <<EOF
Error: no existe el AVD '$AVD'.

Créalo una vez con:
  ${SDKMANAGER:-sdkmanager} "system-images;android-35;default;x86_64"
  ${AVDMANAGER:-avdmanager} create avd -n $AVD -k "system-images;android-35;default;x86_64" -d pixel_6

O usa otro AVD con --avd NOMBRE.
EOF
    exit 1
fi

# Si no hay entorno gráfico, forzamos headless.
if [[ "$HEADLESS" -eq 0 && -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]]; then
    HEADLESS=1
    warn "No hay DISPLAY/WAYLAND_DISPLAY; se arranca en modo headless."
fi

# ---------------------------------------------------------------- build APK

needs_build=0
case "$BUILD_MODE" in
    force)
        needs_build=1
        ;;
    never)
        needs_build=0
        ;;
    auto)
        if [[ ! -f "$APK" ]]; then
            needs_build=1
        else
            newer="$(
                find \
                    "$ANDROID_DIR/app/src" \
                    "$ANDROID_DIR/app/build.gradle.kts" \
                    "$ANDROID_DIR/build.gradle.kts" \
                    "$ANDROID_DIR/settings.gradle.kts" \
                    "$ANDROID_DIR/gradle/libs.versions.toml" \
                    -newer "$APK" -print -quit 2>/dev/null || true
            )"
            [[ -n "$newer" ]] && needs_build=1
        fi
        ;;
    *)
        die "Modo de build desconocido: $BUILD_MODE"
        ;;
esac

if [[ "$needs_build" -eq 1 ]]; then
    JAVA_DIR="$(pick_java)" || die "No se encontró un JDK con jlink. Instala JDK 21 o define JAVA_HOME."
    say "Compilando APK debug…"
    (
        cd "$ANDROID_DIR"
        JAVA_HOME="$JAVA_DIR" \
        ANDROID_HOME="$SDK" \
        ANDROID_SDK_ROOT="$SDK" \
        ./gradlew :app:assembleDebug --console=plain
    )
fi

[[ -f "$APK" ]] || die "No existe la APK: $APK"

# ---------------------------------------------------------------- emulador

SERIAL="$(find_running_avd || true)"

if [[ -n "$SERIAL" ]]; then
    say "El AVD '$AVD' ya está en marcha ($SERIAL)."
    if [[ "$WIPE" -eq 1 ]]; then
        warn "--wipe se ignora porque el AVD ya está en marcha."
    fi
else
    before="$("$ADB" devices | awk '$1 ~ /^emulator-/ { print $1 }')"
    emulator_args=(
        -avd "$AVD"
        -no-audio
        -no-boot-anim
        -netdelay none
        -netspeed full
        -gpu swiftshader_indirect
    )
    [[ "$HEADLESS" -eq 1 ]] && emulator_args+=(-no-window)
    [[ "$WIPE" -eq 1 ]] && emulator_args+=(-wipe-data)

    emulator_log="${TMPDIR:-/tmp}/chalkin-emulator-$AVD.log"
    say "Arrancando el AVD '$AVD'…"
    # setsid + disown: el emulador sobrevive al cierre de la terminal.
    setsid "$EMULATOR" "${emulator_args[@]}" \
        </dev/null >"$emulator_log" 2>&1 &
    emulator_pid=$!
    disown "$emulator_pid" 2>/dev/null || true
    say "Emulador PID $emulator_pid · log: $emulator_log"

    SERIAL=""
    for _ in $(seq 1 90); do
        sleep 2
        while read -r candidate state; do
            [[ "$state" == "device" ]] || continue
            if ! grep -qx "$candidate" <<<"$before"; then
                SERIAL="$candidate"
                break
            fi
        done < <("$ADB" devices | awk 'NR > 1 && $1 ~ /^emulator-/ { print $1, $2 }')
        [[ -n "$SERIAL" ]] && break
        kill -0 "$emulator_pid" 2>/dev/null ||
            die "El emulador terminó inesperadamente. Revisa $emulator_log"
    done

    [[ -n "$SERIAL" ]] || die "No se detectó el emulador. Revisa $emulator_log"
    say "Emulador detectado: $SERIAL"
fi

wait_for_boot "$SERIAL"

# Desbloquea la pantalla si el emulador arrancó bloqueado.
"$ADB" -s "$SERIAL" shell input keyevent KEYCODE_WAKEUP >/dev/null 2>&1 || true
"$ADB" -s "$SERIAL" shell wm dismiss-keyguard >/dev/null 2>&1 || true

# ---------------------------------------------------------------- app

say "Instalando $(basename "$APK")…"
"$ADB" -s "$SERIAL" install -r "$APK" >/dev/null

if [[ "$CLEAR_DATA" -eq 1 ]]; then
    say "Borrando datos de $APP_ID…"
    "$ADB" -s "$SERIAL" shell pm clear "$APP_ID" >/dev/null 2>&1 || true
fi

if [[ -n "$LOCALE" && "$LOCALE" != "none" ]]; then
    "$ADB" -s "$SERIAL" shell cmd locale set-app-locales \
        "$APP_ID" --user 0 --locales "$LOCALE" >/dev/null 2>&1 || true
fi

"$ADB" -s "$SERIAL" shell am force-stop "$APP_ID" >/dev/null 2>&1 || true
"$ADB" -s "$SERIAL" shell am start -n "$ACTIVITY" >/dev/null

focus_window

say ""
say "Chalkin Sense lanzada en $SERIAL ($AVD)."
if [[ "$HEADLESS" -eq 1 ]]; then
    say "Modo headless: ejecuta el script sin --headless para ver la ventana."
else
    say "La ventana del emulador debería estar abierta."
fi
