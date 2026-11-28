#!/usr/bin/env python3
"""Lokale Pakete erstellen; kein Publish, kein Flash und keine privaten Daten."""
import hashlib
import argparse
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source-only", action="store_true", help="Öffentliche Quellpakete ohne Firmware-Binärdateien")
args = parser.parse_args()
ha = json.loads((ROOT / "custom_components/aipai_ato/manifest.json").read_text())
bridge = json.loads((ROOT / "esp-bridge/manifest.json").read_text())
assert ha["version"] == bridge["version"], "HA-/Bridge-Version abweichend"
version = ha["version"]
out = ROOT / "dist"
out.mkdir(exist_ok=True)
ha_zip = out / f"aipai-ato-ha-{version}.zip"
with zipfile.ZipFile(ha_zip, "w", zipfile.ZIP_DEFLATED) as archive:
    for file in sorted((ROOT / "custom_components/aipai_ato").rglob("*")):
        if file.is_file() and file.suffix in {".py", ".json", ".js", ".png", ".svg"}:
            archive.write(file, file.relative_to(ROOT))
    for name in ("README.md", "PROTOKOLL.md", "CHANGELOG.md", "LICENSE", "THIRD_PARTY.md"):
        archive.write(ROOT / name, name)
esp_kind = "esp32-source" if args.source_only else "esp32"
esp_zip = out / f"aipai-ato-{esp_kind}-{version}.zip"
with zipfile.ZipFile(esp_zip, "w", zipfile.ZIP_DEFLATED) as archive:
    for file in sorted((ROOT / "esp-bridge/src").rglob("*")):
        if file.is_file() and file.suffix in {".h", ".cpp"}:
            archive.write(file, file.relative_to(ROOT))
    for name in ("README.md", "PROTOKOLL.md", "CHANGELOG.md", "LICENSE", "THIRD_PARTY.md", "esp-bridge/platformio.ini", "esp-bridge/manifest.json"):
        archive.write(ROOT / name, name)
    if args.source_only:
        archive.write(ROOT / "tools/embed_web.py", "tools/embed_web.py")
        archive.write(ROOT / "custom_components/aipai_ato/panel/ato.js", "custom_components/aipai_ato/panel/ato.js")
    else:
        build = ROOT / "esp-bridge/.pio/build/esp32dev"
        for name in ("firmware.bin", "bootloader.bin", "partitions.bin"):
            archive.write(build / name, f"build/esp32dev/{name}")
        archive.writestr("build/README.txt", "Ziel: esp32dev, 4 MB. Kein Erstflash-Gesamtimage.\n"
                     "firmware.bin ist nur das Anwendungsimage.\n"
                     "Erstflash mit PlatformIO aus beiliegenden Quellen, erst nach Boardpruefung und Flashauftrag.\n"
                         "Keine Zugangsdaten enthalten; Einrichtung im lokalen Captive Portal.\n")
checksums = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (ha_zip, esp_zip)}
(out / "SHA256SUMS.json").write_text(json.dumps(checksums, indent=2) + "\n")
print("Lokale Pakete erstellt:", ha_zip.name, esp_zip.name)
