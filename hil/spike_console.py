#!/usr/bin/env python3
"""Poke a leased bench console through the bench-broker TLS relay.

Usage: spike_console.py lease.json

Reads the broker lease response, connects to the per-run TLS proxy,
authenticates with the lease token, interrupts the target (Ctrl-C),
and prints whatever the console returns. Exit code 0 = relay mechanics
proven; a quiet console prints a note but still exits 0 (the device may
legitimately have nothing to say; the spike tests the infrastructure).
"""
import json
import socket
import ssl
import sys
import time


def main():
    lease = json.load(open(sys.argv[1]))
    p = lease["proxy"]
    ctx = ssl.create_default_context(cafile="/etc/bench-broker/ca.pem")
    with socket.create_connection((p["host"], p["port"]), 15) as s:
        with ctx.wrap_socket(s, server_hostname=p["host"]) as t:
            t.sendall(f"TOKEN {p['token']}\n".encode())
            ok = t.recv(8)
            if not ok.startswith(b"OK"):
                print(f"relay refused: {ok!r}")
                return 1
            print("relay: authenticated, console attached")
            t.sendall(b"\r\n\x03")
            time.sleep(1.0)
            t.settimeout(3)
            out = b""
            try:
                while True:
                    chunk = t.recv(4096)
                    if not chunk:
                        break
                    out += chunk
            except socket.timeout:
                pass
            text = out.decode(errors="replace")
            print("--- console output ---")
            print(text[:1000] if text.strip()
                  else "(console quiet — lease mechanics proven, device silent)")
            print("----------------------")
    return 0


if __name__ == "__main__":
    sys.exit(main())
