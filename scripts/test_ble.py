#!/usr/bin/env python3
"""Test BLE del Chalkin Sense.

Escanea, conecta, suscribe al streaming de fuerza y prueba los comandos de
control. Uso (requiere `pip install bleak`):

    python3 scripts/test_ble.py [segundos_streaming]

Devuelve estadísticas de frames, secuencias, muestras y respuestas de comandos.
"""
import argparse
import asyncio
import struct
import sys

from bleak import BleakClient, BleakScanner

SERVICE = "8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e5f"
FORCE = "8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e60"
CTRL = "8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e61"

NAME = "ChalkinSense"


def parse_frame(f):
    seq = f[0] | (f[1] << 8)
    count = f[2]
    samples = []
    for i in range(count):
        o = 3 + i * 8
        ts, kg = struct.unpack_from("<If", f, o)
        samples.append((ts, kg))
    return seq, samples


async def run(duration):
    dev = await BleakScanner.find_device_by_name(NAME, timeout=10)
    if not dev:
        print(f"No se encontró {NAME} (¿está flasheada y encendida?)")
        return 1

    frames = []
    responses = []

    def on_force(_, data):
        frames.append(bytes(data))

    def on_ctrl(_, data):
        responses.append(bytes(data).decode("utf-8", "replace"))

    async with BleakClient(dev, timeout=15) as c:
        print(f"Conectado a {dev.address} · MTU reportado {c.mtu_size}")
        await c.start_notify(FORCE, on_force)
        await c.start_notify(CTRL, on_ctrl)

        print(f"Recogiendo {duration} s de streaming...")
        await asyncio.sleep(duration)

        print("\n-- Comandos de control --")
        for cmd in ["GETCAL", "STATS", "SIM_PULL"]:
            await c.write_gatt_char(CTRL, (cmd + "\n").encode())
            await asyncio.sleep(0.6)
        print()

        seqs, total, peaks = [], 0, []
        for f in frames:
            seq, samples = parse_frame(f)
            seqs.append(seq)
            total += len(samples)
            peaks.extend(kg for _, kg in samples)

        print(f"Frames: {len(frames)} · Muestras: {total} (~{total / max(duration, 1):.0f}/s)")
        if seqs:
            gaps = sum(1 for a, b in zip(seqs, seqs[1:]) if (b - a) & 0xFFFF != 1)
            print(f"Secuencia {seqs[0]}..{seqs[-1]} · huecos de frame: {gaps}")
        if peaks:
            print(f"Fuerza: max={max(peaks):.1f} kg · min={min(peaks):.2f} kg")
        print("Respuestas:", responses)
        return 0


def main():
    ap = argparse.ArgumentParser(description="Test BLE Chalkin Sense")
    ap.add_argument("segundos", nargs="?", type=int, default=8)
    args = ap.parse_args()
    try:
        sys.exit(asyncio.run(run(args.segundos)))
    except Exception as e:  # noqa: BLE001
        print(f"ERROR: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
