# Änderungen AiPai ATO

## 0.6.1 – 30. November 2026

- Home Assistant zeigt die Beschriftungen der ATO-Menüs auch dann an, wenn der Dialog keine Übersetzungen lädt. Das gilt auch für „Neu konfigurieren“ und die Auswahl des MQTT-Zugangs.

## 0.6.0 – 28. November 2026

- MQTT-Messwertzugriff nach der LAN-Erkennung sowie für bestehende LAN-Einträge ergänzbar.
- Seriennummer, Eintrags-ID und lokaler Status bleiben beim Ergänzen des Brokerzugangs erhalten.
- Die HA-Seitenleiste zeigt den LAN-Status und die Aktualität der MQTT-Messwerte in einer Ansicht.

## 0.5.0 – 28. November 2026

- Echte kontofreie W01-Erkennung über `sta=getip` ergänzt und am Gerät anhand der erwarteten Seriennummer bestätigt.
- HA sucht beim Einrichten im aktiven LAN; direkte IP-Prüfung als Alternative. Keine Seriennummer oder Zugangsdaten für diesen Weg erforderlich.
- Lokaler Eintrag und gemeinsame Anzeige unterscheiden bestätigte Identität/Erreichbarkeit ausdrücklich von weiterhin nicht belegten lokalen Messwerten.
- ESP-Bridge unterstützt alternativ den identischen lokalen Lesepfad per IP, ohne Broker und NTP. Vorhandene Cloud-Einrichtung bleibt unverändert.
- Lokale Erkennung schaltet weder Pumpenfunktionen noch eine vermeintliche lokale Temperatur-/Zähler-API frei.

## 0.4.0 – 28. November 2026

- Gemeinsame Aquarium-Designsprache 0.2.0 für Home Assistant und die separate ESP32-Bridge.
- Türkiser Akzent, konsistente Karten und Bedienelemente; HA-/Browser-Hell-/Dunkelmodus.
- Die Einrichtungskorrekturen, die lesende Anbindung und die Tagesdiagramme aus 0.3.0 bleiben erhalten. Keine neuen Geräteaktionen.


## 0.3.0 – 28. November 2026

- Reinen HA-Sensoranzeigemodus aus der neuen Einrichtung entfernt. Neue Einträge verbinden eine ATO und werden erst nach einer echten Antwort angelegt.
- Private JSON-Verbindungsdatei kann Seriennummer und Zugang einmalig an HA übergeben; kein Zugang im öffentlichen Repository. Dateiimport auf den bekannten AiPai-Dienst begrenzt.
- Vorhandene leere Anzeigeeinträge können über „Neu konfigurieren“ ohne Löschen mit der ATO verbunden werden. Doppelte Geräte und versehentlicher Seriennummernwechsel werden abgefangen.
- Gemeinsame HA-/ESP-Ansicht neu geordnet: Temperatur, Betrieb, Modus, Zähler, Geräteuhr und Tagesdiagramm mit Monatswahl. Klare Einrichtungshilfe statt drei leerer Karten.
- Wirkungslos gesperrte Pumpentasten entfernt; keine Fernsteuerung freigegeben.
- Einrichtungs-/Umstellungslogik und Importgrenzen sowie acht Theme-/Breitenkombinationen ergänzt. Bestehende lokale Paralleländerungen nicht übernommen.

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
