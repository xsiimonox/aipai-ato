# Änderungen AiPai ATO

## 0.2.1 – 28. November 2026

- Fehlende `hacs.json` im Repository-Stamm ergänzt; Installation aus `custom_components/aipai_ato` ohne ZIP-Sonderformat festgelegt.
- HACS-Einrichtung dokumentiert, lokales Integrationssymbol und Paketaufnahme ergänzt.
- HACS-Struktur im Releasevalidator und mit der offiziellen HACS-Action abgesichert.
- Gerätekommunikation und gesperrte Aktionen unverändert.

## 0.2.0 – 28. November 2026

- Eigenständiges ATO-Protokoll aus Nutzer-APK 3.1.93 belegt: MQTT-WebSocket mit `water/<Seriennummer>/dev` und `/mob`, ausschließlich `readLog`.
- Python-Client am Gerät lesend geprüft. Keine direkte HTTP-API aus der bekannten IP abgeleitet.
- HA-Cloud-Konfigurationsdialog, eigene Sensoren, gemeinsame Seitenleiste, Ausfall-/Aktualitätsbehandlung und datensparsame Diagnose ergänzt. Vorhandener Entitätsmodus bleibt unterstützt.
- Separate ESP32-Bridge mit konfigurierbarem Brokerzugang, begrenztem MQTT-Parser, NTP ausschließlich für die Bridge und lesendem Statusendpunkt implementiert. Erfolgreicher Build, kein Flash.
- Gemeinsame Decoderfälle und Browserprüfungen für fehlende/veraltete Daten, korrekte Zählerbedeutung und gesperrte Pumpenaktionen ergänzt.
- Keine Temperatur-Einheit, Pumpenlaufmeldung oder Flüssigkeitssensorpolarität erfunden. Keine schreibenden Geräteaktionen.

## 0.1.0 – 28. November 2026

- Neues Teilprojekt, HA-Entitätszuordnung und Seitenleistenansicht angelegt.
- ESP32-Grundgerüst mit WLAN-Einrichtung und identischer UI-Quelle gebaut.
- HTTP-Lesesuche und spätere gezielte Prüfung der nutzerseitigen IP ohne identifizierende Gerätedaten.
