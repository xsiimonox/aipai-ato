#!/usr/bin/env python3
"""Begrenzte HTTP-Lesesuche; keine Herstellerkonten, kein Cloudzugriff."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import ipaddress
import json
import re
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--network", required=True, help="Tatsächlich lokales IPv4-Netz, maximal /24")
    parser.add_argument("--serial", required=True, help="Gesuchte Seriennummer; wird nicht gespeichert")
    args = parser.parse_args()
    network = ipaddress.ip_network(args.network, strict=True)
    if network.version != 4 or not network.is_private or network.num_addresses > 256:
        parser.error("Privates IPv4-Netz mit maximal 256 Adressen erforderlich")
    if not args.serial.isdecimal():
        parser.error("Numerische Seriennummer erforderlich")
    pattern = re.compile(r"(?<![a-zA-Z0-9])" + re.escape(args.serial) + r"(?![a-zA-Z0-9])")

    def probe(host):
        # Bekannt ist dieser ausschließlich lesende Pfad bislang von AiPai-Lampen.
        result = subprocess.run([
            "curl", "--noproxy", "*", "--silent", "--show-error", "--max-time", "2",
            "--max-filesize", "16384", "--request", "GET", f"http://{host}/?read=config",
        ], capture_output=True, timeout=4)
        return str(host), result.returncode, bool(pattern.search(result.stdout.decode("utf-8", errors="replace")))

    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(probe, network.hosts()))
    print(json.dumps({
        "http_antworten": sum(code == 0 for _, code, _ in results),
        "seriennummer_kandidaten": [host for host, code, match in results if code == 0 and match],
        "grenze": "Nur HTTP-Lesesuche. Treffer müssen als ATO identifiziert werden; kein Treffer widerlegt kein MQTT-/Cloudgerät.",
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
