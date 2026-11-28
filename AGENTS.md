# AiPai ATO pflegen

- Auf Deutsch dokumentieren. Ein Schreiber pro Arbeitskopie; bestehende Änderungen erhalten.
- HA und ESP-Bridge gemeinsam pflegen. Kanonische UI: `custom_components/aipai_ato/panel/ato.js`; `python3 tools/embed_web.py` bettet sie ein.
- In der Cloud nur `readLog` am Thema der konfigurierten Seriennummer; lokal nur `GET /?sta=getip&callback=1` zur bestätigten W01-Identität. Die Erkennung ist kein Sensorprotokoll. Keine Wildcards, keine Pumpen-/Uhr-/Einstellbefehle, keine automatische Fehlerquittierung.
- `isrun` ist kein Pumpenlauf. Flüssigkeitsstatus und Temperatureinheit nicht aus Annahmen ergänzen. Fehlende/veraltete Werte bleiben unbekannt.
- Keine APK, Herstellerquellen, Zugänge, Seriennummern, privaten Netzadressen oder Rohdiagnosen einchecken.
- HA-/Bridge-Manifeste und `const.py` gemeinsam versionieren; Changelog aktualisieren. Quellcode, Simulation, Geräte-Leseprüfung, HA-Laufzeit und ESP-Hardwareprüfung getrennt ausweisen.
- Vor Release: Decoder-/Clienttests, native Decoderparität, Browserprüfung ohne Netzwerk, ESP32-Build und Releasevalidator ausführen. Veröffentlichungen benötigen einen ausdrücklichen Auftrag; Flash und Geräteaktionen sind eigene Aufträge.
