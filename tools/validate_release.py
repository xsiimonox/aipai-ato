#!/usr/bin/env python3
"""Öffentlichen Quellstand ohne Gerät, HA-Installation oder Zugang prüfen."""
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {".git", ".pio", "node_modules", "__pycache__", "dist", ".venv"}
manifest = json.loads((ROOT / "custom_components/aipai_ato/manifest.json").read_text())
bridge = json.loads((ROOT / "esp-bridge/manifest.json").read_text())
hacs = json.loads((ROOT / "hacs.json").read_text())
assert hacs == {"name": manifest["name"], "content_in_root": False, "zip_release": False}
components = [p for p in (ROOT / "custom_components").iterdir() if p.is_dir() and p.name != "__pycache__"]
assert [p.name for p in components] == [manifest["domain"]], "HACS erwartet genau eine Integration"
assert {"domain", "documentation", "issue_tracker", "codeowners", "name", "version"} <= manifest.keys()
assert (components[0] / "panel/ato.js").is_file(), "HACS-Paket benötigt das Panel innerhalb der Integration"
icon = (components[0] / "brand/icon.png").read_bytes()
assert icon[:8] == b"\x89PNG\r\n\x1a\n" and int.from_bytes(icon[16:20], "big") == int.from_bytes(icon[20:24], "big") == 256
assert manifest["version"] == bridge["version"]
assert f'VERSION = "{manifest["version"]}"' in (ROOT / "custom_components/aipai_ato/const.py").read_text()
assert json.loads((ROOT / "package.json").read_text())["version"] == manifest["version"]
header = ROOT / "esp-bridge/src/web_ui.h"
before = hashlib.sha256(header.read_bytes()).digest()
subprocess.run(["python3", str(ROOT / "tools/embed_web.py")], check=True)
assert before == hashlib.sha256(header.read_bytes()).digest(), "ESP-UI nicht synchron"
for file in ROOT.rglob("*"):
    if not file.is_file() or any(p in EXCLUDED for p in file.relative_to(ROOT).parts) or file.name == "START.md":
        continue
    if file.suffix == ".py":
        ast.parse(file.read_text(), filename=str(file))
    if file.suffix == ".json":
        json.loads(file.read_text())
    if file.suffix == ".md":
        for link in re.findall(r"\]\(([^)]+)\)", file.read_text()):
            if "://" not in link and not link.startswith("#"):
                assert (file.parent / link.split("#")[0]).is_file(), (file, link)
    if file.suffix in {".py", ".js", ".cjs", ".cpp", ".h", ".md", ".json", ".yml"}:
        text = file.read_text()
        assert not re.search(r"/[U]sers/|192\.168\.[0-9]+\.[0-9]+", text), f"Private Daten in {file}"
        assert all(line == line.rstrip() for line in text.splitlines()), file
print(f"Release {manifest['version']}: HACS-Struktur, Versionen, UI-Synchronität, Syntax, Verweise und private Kennungen geprüft.")
