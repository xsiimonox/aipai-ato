# AiPai ATO

Home-Assistant-Integration mit Seitenleistenansicht und separate ESP32-Bridge mit Webinterface für AiPai-Nachfüllanlagen (Automatic Top Off).

**Version 0.2.1 · experimentelle, ausschließlich lesende Vorabversion.** Der Python-MQTT-Client wurde an einem Gerät geprüft. HA-Core-Laufzeit und physischer ESP32 sind noch nicht geprüft. Die Originalelektronik bleibt unverändert; Pumpenaktionen sind gesperrt.

## Funktionen und Grenzen

| Anzeige | Bedeutung |
| --- | --- |
| Temperaturwert und Rohwert | Optional gemeldete Korrektur wie in der Hersteller-App. Temperatureinheit noch nicht unabhängig belegt, daher keine °C-/°F-Zuordnung. |
| Betriebsfreigabe | `isrun`: freigegeben, manuell gestoppt oder Sammelfehler „Wassermangel oder Pumpenfehler“. Keine Pumpenlaufmeldung. |
| Betriebsmodus | Timer oder traditioneller Modus. |
| Nachfülldauer | Konfigurierte Sekunden, keine gemessene Laufzeit. |
| Geräteuhr | Datum/Uhrzeit ohne bestätigte Zeitzone. Keine automatische Uhrkorrektur. |
| Tages-/Monatszähler | Nachfüllvorgänge, keine Liter. Im traditionellen Modus unbekannt, weil die App dort nicht zählt. |

Ein separater Flüssigkeitsstatus und ein eindeutiger Pumpenlauf fehlen im belegten Antwortformat. Fehlende oder veraltete Werte bleiben unbekannt. Es gibt keine Pumpen-, Kalibrierungs-, Reset-, Update- oder Einstellbefehle.

Die Verbindung läuft wie in der untersuchten App über den **Hersteller-MQTT-Broker und benötigt Internet**. Eine lokale HTTP-Sensor-API ist nicht belegt. Je Gerät zunächst HA oder ESP-Bridge als dauerhaften Leser einsetzen.

## Home Assistant

### Installation mit HACS

In HACS über das Menü **Benutzerdefinierte Repositories** die Adresse `https://github.com/xsiimonox/aipai-ato` als Kategorie **Integration** hinzufügen. Anschließend **AiPai ATO** herunterladen und Home Assistant neu starten. Da dies eine Vorabversion ist, gegebenenfalls Vorabversionen einblenden oder die Version `main` auswählen. Danach wie unten unter „Geräte & Dienste“ einrichten.

Die `hacs.json` im Repository-Stamm verwendet `content_in_root: false` und `zip_release: false`: HACS installiert ausschließlich `custom_components/aipai_ato` aus dem gewählten Git-Stand. Das zusätzliche ESP32-Verzeichnis wird nicht in HA installiert. Eine Aufnahme in den allgemeinen Marketplace-Katalog ist damit nicht behauptet.

### Manuelle Installation und Einrichtung

1. Das HA-ZIP aus den [Releases](https://github.com/xsiimonox/aipai-ato/releases) herunterladen.
2. `custom_components/aipai_ato` in das HA-Konfigurationsverzeichnis unter `custom_components/` übernehmen und HA neu starten.
3. Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen → AiPai ATO** den Weg **AiPai-Cloud ausschließlich lesen** wählen.
4. Eigene Seriennummer, Broker `mqtt.doseen.com`, WebSocket-Port `8083` und den passenden Brokerzugang eingeben. Der Pfad `/mqtt` ist festgelegt. Zugangsdaten sind bewusst nicht enthalten und werden nicht aus einer öffentlichen Quelle automatisch bezogen. Sie müssen rechtmäßig für das eigene Gerät vorliegen.
5. Nach erfolgreicher Leseantwort die Seitenleiste **Nachfüllanlage** öffnen. Der registrierte Pfad `/aipai-ato` erfordert Administratorzugriff.

HA erstellt acht Sensoren: Temperaturwert, Temperaturrohwert, Betriebsmodus, Betriebsfreigabe, Nachfülldauer, Geräteuhr sowie Nachfüllungen am Gerätetag und im Gerätemonat. Entity-IDs entstehen in der eigenen HA-Installation. Es ist keine zusätzliche HA-MQTT-Brokerinstallation nötig.

Alternativ zeigt **Vorhandene HA-Entitäten anzeigen** bereits eingerichtete Quellen an und öffnet keine weitere Geräteverbindung. Einträge aus 0.1.0 ohne `connection` bleiben in diesem Modus.

Die Zugangsdaten bleiben im HA-Konfigurationseintrag. Die Diagnosefunktion gibt weder Zugang noch Gerätekennung oder Messhistorie aus. Zum Ändern oder Entfernen den Konfigurationseintrag löschen und bei Bedarf neu einrichten. Mit dem letzten Eintrag verschwindet das Panel; der MQTT-Client wird beim Entladen beendet.

## ESP32-Bridge ohne Home Assistant

Ziel: **ESP32 Dev Module (`esp32dev`), 4 MB Flash**. Andere ESP32-Varianten und ESP8266 sind nicht geprüft. Dies ist eine separate Netzwerkbridge, kein Ersatz der ATO-Elektronik. Es gibt keine Pumpen-GPIOs.

Quellcode herunterladen oder klonen und im Repository ausführen:

```sh
python3 tools/embed_web.py
pio run -d esp-bridge
```

PlatformIO lädt die in `esp-bridge/platformio.ini` festgelegten Build-Abhängigkeiten. Der Release enthält die Firmwarequellen. Die lokal erzeugte `firmware.bin` ist ein Anwendungsimage, kein vollständiges Erstflash-Abbild. Nach Prüfung des tatsächlichen Boards ist ein USB-Flash mit PlatformIO möglich, einschließlich Bootloader und Partitionstabelle. Vor Änderungen bestehende Firmware und Konfiguration sichern.

Nach dem Flash öffnet sich bei fehlender Einrichtung der Zugangspunkt **ATO-Bridge**. Das zufällige Einmalpasswort steht am seriellen Monitor bei 115200 Baud. Im Captive Portal WLAN, eigene ATO-Seriennummer, MQTT-Host, WebSocket-Port und Brokerzugang eintragen. WLAN und Brokerzugang werden nur auf dem ESP gespeichert. Ein leeres MQTT-Passwortfeld bei erneuter Einrichtung behält das bisher gespeicherte Passwort.

Die Webadresse erscheint seriell. Zum erneuten Einrichten innerhalb der ersten drei Sekunden nach Neustart `setup` senden. Nach 180 Sekunden ohne Einrichtung startet die Bridge neu. NTP stellt nur die Bridge-Uhr. Das Webinterface ist für das eigene LAN vorgesehen und besitzt ausschließlich lesende GET-Routen `/`, `/ato.js` und `/api/status`.

## Architektur und Aktualität

HA und Bridge verwenden denselben Lesevertrag, beschrieben in [PROTOKOLL.md](PROTOKOLL.md). Die kanonische Oberfläche ist `custom_components/aipai_ato/panel/ato.js`. `tools/embed_web.py` erzeugt daraus `esp-bridge/src/web_ui.h`; keine getrennte UI pflegen.

Abfrage alle 60 Sekunden; Timeout 15 Sekunden. Fehler und Verbindungsabbruch werden kenntlich gemacht. Die Oberfläche blendet Gerätedaten spätestens nach 120 Sekunden Alter aus. Geräteuhr und Empfangszeit bleiben getrennt. Pumpenaktionen werden weder über die Oberfläche noch über einen generischen MQTT-Proxy angeboten.

## Entwicklung und Prüfungen

Voraussetzungen: Python ab 3.11, Node.js, C++17-Compiler, PlatformIO. Die Python-Clienttests benötigen `paho-mqtt==2.1.0`, die Browserprüfung Playwright mit Chromium.

```sh
python3 -m pip install -r requirements-dev.txt
npm ci
npx playwright install chromium
python3 tools/embed_web.py
pio run -d esp-bridge
c++ -std=c++17 -I esp-bridge/src -I esp-bridge/.pio/libdeps/esp32dev/ArduinoJson/src tests/decode_native.cpp -o /tmp/ato-native-decoder
ATO_NATIVE_DECODER=/tmp/ato-native-decoder python3 tests/test_protocol.py
node tests/check_panel.cjs
python3 tools/validate_release.py
python3 tools/package_release.py --source-only
```

Die CI verwendet ausschließlich synthetische Daten und blockiert im Browser Netzwerkzugriffe. Geprüft wurden fünf Python-Tests, 22 gemeinsame Python-/C++-Decoderfälle, Zuordnungs-/Cloudansicht bei 320/390/1440 px, Ausfall/Alterung, Dezimalkomma, Text-Escaping und gesperrte Aktionen. Der ESP32-Build ist erfolgreich. Die Hardware-Leseprüfung des Python-Clients erfolgte separat, ohne Pumpen- oder Uhränderungen. Es wurden keine Hersteller-App und keine APK ausgeführt.

Noch offen: HA-Laufzeitprüfung, physischer ESP32, konkrete Modell-/Firmwarezuordnung, Temperatureinheit, Sensorpolarität und Pumpenschutz. Diese Vorabversion bestätigt keine sichere Fernsteuerung.

## Dokumentation und Lizenz

- [Protokoll und Feldbedeutung](PROTOKOLL.md)
- [Änderungen](CHANGELOG.md)
- [Drittanbieterhinweise](THIRD_PARTY.md)
- [MIT-Lizenz für den eigenen Projektcode](LICENSE)

Unabhängiges Projekt, keine offizielle AiPai-Integration. Die Hersteller-App/APK, entschlüsselte Herstellerdateien, Geräteseriennummern, private Netzadressen, Zugänge und Rohdiagnosen werden nicht mitgeliefert. Die Quellpakete enthalten keine Drittanbieterbibliotheken oder vorgebauten Firmware-Binärdateien.
