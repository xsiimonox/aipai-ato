#!/usr/bin/env python3
"""Kanonische Oberfläche ohne zweite UI-Implementierung in ESP einbetten."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
js = (ROOT / "custom_components/aipai_ato/panel/ato.js").read_text()
html = '''<!doctype html><html lang="de"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AiPai ATO</title><body style="margin:0"><ato-view></ato-view>
<script type="module">
import '/ato.js';
const view = document.querySelector('ato-view');
async function update() {
  try {
    const response = await fetch('/api/status', {cache:'no-store'});
    if (!response.ok) throw new Error('Status nicht verfügbar');
    const result = await response.json();
    view.model = (result.mode === "local" ? globalThis.atoLocalModel : globalThis.atoStateModel)(result.data || {}, result.available === true,
      result.age_seconds == null ? '' : `Empfangen vor ${result.age_seconds} s`);
  } catch {
    view.model = {status:'Bridge nicht erreichbar', note:'Keine aktuellen Gerätedaten.'};
  }
}
update(); setInterval(update, 10000);
</script></body></html>'''
target = ROOT / "esp-bridge/src/web_ui.h"
target.write_text("// Generiert mit tools/embed_web.py; Quelle: panel/ato.js\n#pragma once\n"
                  + '#include <pgmspace.h>\n'
                  + 'const char ATO_HTML[] PROGMEM = R"ATOHTML(' + html + ')ATOHTML";\n'
                  + 'const char ATO_JS[] PROGMEM = R"ATOJS(' + js + ')ATOJS";\n')
print("Gemeinsame ATO-Oberfläche eingebettet.")
