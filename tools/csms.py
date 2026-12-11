#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Nicolás Müller, PGR Lab (Universidad Andrés Bello)
# SPDX-License-Identifier: GPL-3.0-or-later
"""Configuración del CSMS Hub (solo biblioteca estándar, Python 3.9+).

  python3 tools/csms.py estado              Estado del hub por USB (red, servidor, envíos).
  python3 tools/csms.py wifi                Pide SSID y contraseña aquí (no se muestra) y los guarda en el hub.
  python3 tools/csms.py token [--nuevo]     Crea el token del hub, lo instala en el servidor (config.json
                                            del servicio, clave csms_token) y en el hub por USB. Nunca se imprime.
  python3 tools/csms.py canales 1-4,7       Canales con sensor (o "todos").
  python3 tools/csms.py servidor URL        Cambia la URL de ingesta del hub (y la guarda en .csms.local).
  python3 tools/csms.py config --ssh ALIAS --dir CARPETA
                                            Servidor donde instalar el token: alias de ~/.ssh/config y
                                            carpeta del servicio en su home.

Todo lo propio de tu instalación (token, URL, alias SSH) vive en .csms.local
(permisos 600, ignorado por Git), no en el código.
"""
import argparse
import getpass
import glob
import json
import os
import secrets
import select
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".csms.local"
# Valores por defecto genéricos; los reales se guardan en .csms.local.
DEFAULTS = {"ssh": "servidor", "dir": "fenocam", "url": "http://servidor.local/fenocam/api/suelo/ingest"}


def cfg(key):
    return load_local().get(key) or DEFAULTS[key]
PORTS = ("/dev/cu.usbmodem*", "/dev/ttyACM*")


def load_local():
    try:
        return json.loads(LOCAL.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_local(**values):
    data = load_local()
    data.update(values)
    LOCAL.write_text(json.dumps(data, indent=2) + "\n")
    LOCAL.chmod(0o600)


class Serial:
    """Puerto serie del ESP32-C3 (USB CDC) con la biblioteca estándar."""

    def __init__(self, path):
        import termios
        self.fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        attrs = termios.tcgetattr(self.fd)
        attrs[0] = attrs[1] = attrs[3] = 0
        attrs[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
        attrs[4] = attrs[5] = termios.B115200
        attrs[6][termios.VMIN] = 0
        attrs[6][termios.VTIME] = 0
        termios.tcsetattr(self.fd, termios.TCSANOW, attrs)
        termios.tcflush(self.fd, termios.TCIOFLUSH)
        self.buffer = b""

    def send(self, line):
        os.write(self.fd, (line + "\n").encode())

    def lines(self, timeout):
        deadline = time.monotonic() + timeout
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                return
            if select.select([self.fd], [], [], left)[0]:
                self.buffer += os.read(self.fd, 4096)
                while b"\n" in self.buffer:
                    line, self.buffer = self.buffer.split(b"\n", 1)
                    yield line.decode(errors="replace").strip()

    def close(self):
        os.close(self.fd)


def port():
    found = sorted(p for pattern in PORTS for p in glob.glob(pattern))
    if not found:
        raise RuntimeError("No hay hub conectado por USB (cierra el monitor serie si está abierto).")
    return found[0]


def command(line, wait_ok=True, timeout=12.0, show=True):
    # El hub no lee comandos mientras barre (~5,6 s con 16 canales): hay que esperar.
    """Envía una línea al hub; devuelve la respuesta @ok/@error (o las líneas # de estado)."""
    serial = Serial(port())
    try:
        serial.send("")
        serial.send(line)
        out = []
        for reply in serial.lines(timeout):
            if reply.startswith("@ok") or reply.startswith("@error"):
                if show:
                    print(reply[1:])
                if reply.startswith("@error"):
                    raise RuntimeError("El hub rechazó el comando.")
                return reply
            if not wait_ok and reply.startswith("# ") and not reply[2:3].isdigit():
                out.append(reply)
                if reply.startswith("# envio"):
                    return out
        if wait_ok:
            raise RuntimeError("El hub no respondió (¿firmware ≥ 1.1.0?).")
        return out
    finally:
        serial.close()


def cmd_estado():
    lines = command("red", wait_ok=False)
    keep = [l for l in lines if l.startswith(("# hub", "# red", "# servidor", "# envio"))]
    print("\n".join(keep) or "Sin respuesta del hub.")


def cmd_wifi():
    if not sys.stdin.isatty():
        raise RuntimeError("Ejecuta este comando tú en una terminal: pide la contraseña sin mostrarla.")
    ssid = input("Red WiFi (SSID): ").strip()
    if not ssid:
        raise RuntimeError("El SSID no puede estar vacío.")
    password = getpass.getpass("Contraseña (vacía si la red es abierta; no se muestra): ")
    command("ssid " + ssid)
    command("clave " + (password or "-"))
    print("Conectando… revisa en unos segundos con: python3 tools/csms.py estado")


def cmd_token(new, solo_hub=False):
    token = None if new else load_local().get("token")
    if not token:
        token = secrets.token_urlsafe(24)
        save_local(token=token)
    if solo_hub:
        command("token " + token, show=False)
        return print("Token guardado en el hub (no se muestra).")
    # Servidor: agrega csms_token al config.json del servicio (600), sin tocar sus otras claves.
    ssh_alias, folder = cfg("ssh"), cfg("dir")
    script = ("import json,os,sys;p=os.path.expanduser('~/%s/config.json');"
              "c=json.load(open(p)) if os.path.exists(p) else {};c['csms_token']=sys.stdin.read().strip();"
              "f=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600);os.write(f,json.dumps(c,indent=2).encode());"
              "os.close(f);os.chmod(p,0o600)" % folder)
    subprocess.run(["ssh", "-o", "BatchMode=yes", ssh_alias,
                    f'python3 -c "{script}" && touch ~/{folder}/fenocam_server.py'],
                   input=token, text=True, check=True, capture_output=True)
    print(f"Token guardado en {ssh_alias}:~/{folder}/config.json (csms_token; no se muestra). "
          "El servicio se reinicia solo.")
    command("servidor " + cfg("url"))
    command("token " + token, show=False)
    print("Token guardado en el hub (no se muestra).")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("estado")
    sub.add_parser("wifi")
    tok = sub.add_parser("token")
    tok.add_argument("--nuevo", action="store_true", help="generar un token nuevo")
    tok.add_argument("--solo-hub", action="store_true", help="reenviar al hub el token guardado, sin tocar el servidor")
    can = sub.add_parser("canales")
    can.add_argument("lista", help='p. ej. "1-4,7" o "todos"')
    srv = sub.add_parser("servidor")
    srv.add_argument("url")
    con = sub.add_parser("config", help="servidor donde instalar el token")
    con.add_argument("--ssh", help="alias de ~/.ssh/config")
    con.add_argument("--dir", help="carpeta del servicio en el home remoto")
    args = parser.parse_args()
    if args.cmd == "estado":
        return cmd_estado()
    if args.cmd == "wifi":
        return cmd_wifi()
    if args.cmd == "token":
        return cmd_token(args.nuevo, args.solo_hub)
    if args.cmd == "canales":
        return command("canales " + args.lista)
    if args.cmd == "servidor":
        save_local(url=args.url)
        return command("servidor " + args.url)
    if args.cmd == "config":
        save_local(**{k: v for k, v in (("ssh", args.ssh), ("dir", args.dir)) if v})
        return print("Guardado en .csms.local: " + ", ".join(f"{k}={cfg(k)}" for k in DEFAULTS))


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, subprocess.CalledProcessError) as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(130)
