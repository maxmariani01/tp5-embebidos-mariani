#!/usr/bin/env python3
"""
TP5 - Prueba del protocolo serie contra la Blue Pill.

Manda cada comando del TP como una trama cruda @LL:TTT:PAYLOAD:CC\\n y muestra
la respuesta de la placa (ACK / STS / ERR), filtrando la telemetria periodica
(DAT) para que la captura de pantalla quede limpia y legible.

Los checksums se calculan solos (funcion encode()), asi no hay riesgo de
tipear mal un CC a mano.

Uso:
    python tp5_serial_test.py COM5          (Windows)
    python3 tp5_serial_test.py /dev/ttyUSB0 (Linux / WSL con usbipd)

Requiere pyserial:
    pip install pyserial
"""
import sys
import time

try:
    import serial
except ImportError:
    print("Falta pyserial. Instalalo con:  pip install pyserial")
    sys.exit(1)


def xor_checksum(text):
    cc = 0
    for b in text.encode():
        cc ^= b
    return cc


def encode(msg_type, payload):
    """Arma una trama valida igual que el firmware: @LL:TTT:PAYLOAD:CC\\n."""
    body = "%s:%s" % (msg_type, payload)
    ll = "%02X" % len(body)
    cs_input = "%s:%s" % (ll, body)
    cc = xor_checksum(cs_input)
    return "@%s:%02X\n" % (cs_input, cc)


def visible(s):
    return s.replace("\r", "\\r").replace("\n", "\\n")


def read_responses(ser, wait_s=0.6):
    """Lee bytes durante wait_s y devuelve las tramas completas recibidas."""
    deadline = time.time() + wait_s
    buf = b""
    while time.time() < deadline:
        chunk = ser.read(256)
        if chunk:
            buf += chunk
            deadline = time.time() + 0.2  # extiende un poco si sigue llegando
    frames = []
    for line in buf.split(b"\n"):
        line = line.strip(b"\r")
        if line.startswith(b"@"):
            frames.append(line.decode("ascii", "replace") + "\\n")
    return frames


def send_and_show(ser, label, raw_frame, show_dat=False):
    ser.reset_input_buffer()
    ser.write(raw_frame.encode())
    ser.flush()
    frames = read_responses(ser)
    print("  > %-22s TX %s" % (label, visible(raw_frame)))
    shown = [f for f in frames if show_dat or ":DAT:" not in f]
    if shown:
        for f in frames:
            tag = "DAT(telemetria)" if ":DAT:" in f else "RX"
            if show_dat or ":DAT:" not in f:
                print("                           %s %s" % (tag, f))
    else:
        print("                           RX (sin respuesta no-DAT)")
    print()


def main():
    if len(sys.argv) < 2:
        print("Uso: python tp5_serial_test.py <puerto>   (ej: COM5 o /dev/ttyUSB0)")
        sys.exit(1)
    port = sys.argv[1]

    ser = serial.Serial(port, 115200, timeout=0.2)
    time.sleep(0.3)
    ser.reset_input_buffer()

    print("=== TP5: prueba del protocolo contra la Blue Pill (%s, 115200 8N1) ===\n" % port)

    print("--- Comandos normales (esperan ACK) ---")
    send_and_show(ser, "ping",       encode("CMD", "ping"))
    send_and_show(ser, "led=on",     encode("CMD", "led=on"))
    send_and_show(ser, "led=off",    encode("CMD", "led=off"))
    send_and_show(ser, "led=toggle", encode("CMD", "led=toggle"))

    print("--- Estado (espera STS con contadores) ---")
    send_and_show(ser, "status?",    encode("CMD", "status?"))

    print("--- Errores (esperan ERR) ---")
    send_and_show(ser, "comando desconocido", encode("CMD", "frobnicate"))
    send_and_show(ser, "tipo inesperado",     encode("ACK", "hola"))

    print("--- Resincronizacion: ruido con @ en el medio (caso B del TP) ---")
    # @0@08:CMD:ping:52\n  -> el @ del medio rompe, se reutiliza, y igual responde pong
    send_and_show(ser, "resync @0@...", "@0@" + encode("CMD", "ping")[1:])

    print("--- Resincronizacion: basura adelante ---")
    send_and_show(ser, "basura xyz@...", "xyz" + encode("CMD", "ping"))

    ser.close()
    print("=== Fin de la prueba ===")


if __name__ == "__main__":
    main()
