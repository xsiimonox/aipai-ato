# AiPai ATO

Home-Assistant-Integration mit Seitenleistenansicht und separate ESP32-Bridge mit Webinterface für AiPai-Nachfüllanlagen (Automatic Top Off).

**Version 0.3.0 · experimentelle, ausschließlich lesende Vorabversion.** Der Python-MQTT-Client wurde an einem Gerät geprüft. HA-Core-Laufzeit und physischer ESP32 sind noch nicht geprüft. Die Originalelektronik bleibt unverändert; Pumpenaktionen sind gesperrt.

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

Die **Messwertverbindung** läuft wie in der untersuchten App über den Hersteller-MQTT-Broker und benötigt Internet. Die neue lokale Identitätserkennung funktioniert dagegen ohne Konto und Internet. Eine lokale HTTP-Sensor-API ist nicht belegt. Je Gerät zunächst HA oder ESP-Bridge als dauerhaften Leser einsetzen.

## Kontofreie LAN-Erkennung

Neu in 0.5.0: Beim Hinzufügen von **AiPai ATO** sucht HA in seinen tatsächlich aktiven privaten IPv4-Netzen nach W01-Geräten. Alternativ lässt sich die lokale IP direkt prüfen. Der ausschließlich lesende Pfad `GET /?sta=getip&callback=1` liefert Adresse, Seriennummer und Modell. Nur eine bestätigte W01-Identität wird übernommen; Lampen und allgemeine `A+`-Antworten gelten nicht als ATO. Es sind weder AiPai-Konto noch Gerätezugang oder Verbindungsdatei erforderlich. VLAN-Grenzen, mehr als 256 Adressen große Netze oder fehlende HA-Adapterinformationen erfordern die direkte IP-Eingabe. Bei einer späteren IP-Änderung erneut über „Neu konfigurieren“ suchen.

**Erkannt bedeutet hier noch nicht ausgelesene Messwerte.** Am realen Gerät wurden die passende Seriennummer und Modell W01 über diesen lokalen Weg bestätigt. Eine lokale Temperatur-/Zählerantwort ist weiterhin nicht belegt; diese Daten ruft die Hersteller-App für W01 über ihren MQTT-Broker ab. Der lokale Eintrag zeigt daher ausschließlich Erreichbarkeit, Modell und Adresse. Es werden keine Nullwerte, Pumpenläufe oder Flüssigkeitsstände erfunden und keine Cloud-Anfragen als LAN-Messung bezeichnet.

Der bestehende Cloud-Zugriff bleibt ein ausdrücklich optionaler Einrichtungsweg, wenn keine lokale ATO gefunden wurde. Seine Fehlermeldung „Keine aktuelle Antwort“ ist keine Aussage über die lokale Erreichbarkeit. Ein persönliches AiPai-App-Konto wird auch dort nicht verwendet; der Gerätezugang zum Herstellerbroker ist davon getrennt. Die volle Messwertanzeige ohne Herstellerbroker ist mit dem bisher belegten Originalprotokoll noch nicht umgesetzt. Auch eine separate ESP-Bridge hebt diese Grenze nicht auf.

## Home Assistant

### Installation mit HACS

In HACS über das Menü **Benutzerdefinierte Repositories** die Adresse `https://github.com/xsiimonox/aipai-ato` als Kategorie **Integration** hinzufügen. Anschließend **AiPai ATO** herunterladen und Home Assistant neu starten. Da dies eine Vorabversion ist, gegebenenfalls Vorabversionen einblenden oder die Version `main` auswählen. Danach wie unten unter „Geräte & Dienste“ einrichten.

Die `hacs.json` im Repository-Stamm verwendet `content_in_root: false` und `zip_release: false`: HACS installiert ausschließlich `custom_components/aipai_ato` aus dem gewählten Git-Stand. Das zusätzliche ESP32-Verzeichnis wird nicht in HA installiert. Eine Aufnahme in den allgemeinen Marketplace-Katalog ist damit nicht behauptet.

### Manuelle Installation und Einrichtung

1. Das HA-ZIP aus den [Releases](https://github.com/xsiimonox/aipai-ato/releases) herunterladen.
2. `custom_components/aipai_ato` in das HA-Konfigurationsverzeichnis unter `custom_components/` übernehmen und HA neu starten.
3. Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen → AiPai ATO** die LAN-Suche starten und eine gefundene W01 bestätigen. Falls nötig **Lokale IP direkt prüfen** auswählen.
4. Für lokale Erkennung wird kein Zugang benötigt. Der optionale Cloud-Weg erlaubt weiterhin deine private JSON-Verbindungsdatei oder den AiPai-Gerätezugang. Der Herstellerdienst ist bereits eingestellt. Es handelt sich nicht um dein HA-Konto oder ein zusätzliches Aquariumgerät. Die Datei bleibt in deinem HA; sie wird nicht an dieses Projekt übertragen. Zugangsdaten sind bewusst nicht im öffentlichen Repository enthalten.
5. Nach erfolgreicher Leseantwort die Seitenleiste **Nachfüllanlage** öffnen. Der registrierte Pfad `/aipai-ato` erfordert Administratorzugriff.

HA erstellt acht Sensoren: Temperaturwert, Temperaturrohwert, Betriebsmodus, Betriebsfreigabe, Nachfülldauer, Geräteuhr sowie Nachfüllungen am Gerätetag und im Gerätemonat. Entity-IDs entstehen in der eigenen HA-Installation. Es ist keine zusätzliche HA-MQTT-Brokerinstallation nötig.

### Bestehende leere Ansicht korrigieren

Wenn die bisherige Ansicht „HA-Zustände“ und „Nicht eingerichtet“ zeigt, wurde nur eine Anzeige für bereits vorhandene HA-Sensoren angelegt. Dieser Modus hat keine ATO-Verbindung und kann deshalb keine Werte erkennen. Er wird bei neuen Einträgen nicht mehr angeboten.

Nach dem Update und HA-Neustart unter **Geräte & Dienste → AiPai ATO** beim vorhandenen Eintrag **Neu konfigurieren** wählen. Jetzt beginnt die kontofreie LAN-Erkennung. Der Wechsel zu lokal entfernt den Cloud-Zugang aus diesem Eintrag und ersetzt die Messwertsensoren durch eine lokale Erreichbarkeitsanzeige; er stellt keine vollständige lokale Messwertanbindung her. Nach einer echten ATO-Antwort wird derselbe Eintrag umgestellt und neu geladen. Du musst ihn nicht löschen und keine Entity-IDs auswählen. Bereits zugeordnete alte Sensoransichten bleiben erhalten, bis du sie ausdrücklich umstellst.

### Private Verbindungsdatei

Die kleine JSON-Datei enthält `serial`, `username`, `password` und optional `host`, `port`, `path`. Zugelassen ist beim Dateiimport ausschließlich der bekannte AiPai-Dienst `mqtt.doseen.com:8083/mqtt`; ein fremder Server wird abgewiesen. Die Datei ist privat und darf nicht in Issues oder Git eingecheckt werden. HA entfernt den temporären Upload nach dem Einlesen und speichert den geprüften Zugang in seinem Konfigurationseintrag. Bei einem fehlgeschlagenen Versuch muss die Datei erneut ausgewählt werden. Alternativ bleibt die manuelle Eingabe möglich.

Die Diagnosefunktion gibt weder Zugang noch Gerätekennung oder Messhistorie aus. Nach erfolgreicher Einrichtung erscheinen Temperatur, Betrieb, Modus, Nachfülldauer, Geräteuhr und Zähler automatisch. Die Tageszähler werden als Diagramm mit Monatswahl angezeigt. Geräteuhr und Empfangszeit bleiben getrennt. Zum Entfernen den Konfigurationseintrag löschen; mit dem letzten Eintrag verschwindet das Panel.

## ESP32-Bridge ohne Home Assistant

Ziel: **ESP32 Dev Module (`esp32dev`), 4 MB Flash**. Andere ESP32-Varianten und ESP8266 sind nicht geprüft. Dies ist eine separate Netzwerkbridge, kein Ersatz der ATO-Elektronik. Es gibt keine Pumpen-GPIOs.

Quellcode herunterladen oder klonen und im Repository ausführen:

```sh
python3 tools/embed_web.py
pio run -d esp-bridge
```

PlatformIO lädt die in `esp-bridge/platformio.ini` festgelegten Build-Abhängigkeiten. Der Release enthält die Firmwarequellen. Die lokal erzeugte `firmware.bin` ist ein Anwendungsimage, kein vollständiges Erstflash-Abbild. Nach Prüfung des tatsächlichen Boards ist ein USB-Flash mit PlatformIO möglich, einschließlich Bootloader und Partitionstabelle. Vor Änderungen bestehende Firmware und Konfiguration sichern.

Nach dem Flash öffnet sich bei fehlender Einrichtung der Zugangspunkt **ATO-Bridge**. Das zufällige Einmalpasswort steht am seriellen Monitor bei 115200 Baud. Im Captive Portal WLAN und Verbindungsart `local` oder `cloud` wählen. Für `local` nur die ATO-IP angeben; Seriennummer und Modell werden direkt geprüft, eine bereits gespeicherte Seriennummer muss weiter übereinstimmen. Dieser Modus zeigt ausschließlich lokale Identität/Erreichbarkeit und verwendet weder MQTT noch NTP. Für `cloud` weiterhin ATO-Seriennummer und Brokerzugang eintragen. Bestehende eingerichtete Cloud-Bridges bleiben beim Update im Cloud-Modus. WLAN und Brokerzugang werden nur auf dem ESP gespeichert. Ein leeres MQTT-Passwortfeld bei erneuter Einrichtung behält das bisher gespeicherte Passwort.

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
python3 tests/test_setup.py
python3 tests/test_local.py
node tests/check_panel.cjs
python3 tools/validate_release.py
python3 tools/package_release.py --source-only
```

Die CI verwendet ausschließlich synthetische Daten und blockiert im Browser Netzwerkzugriffe. Geprüft werden Client/Decoder, 22 gemeinsame Python-/C++-Decoderfälle, Einrichtungs- und Umstellungslogik mit simuliertem HA-Rahmen sowie acht Theme-/Breitenkombinationen, Einrichtungshinweis, Diagramm/Monatswahl, Ausfall/Alterung und Text-Escaping. Eine echte HA-Laufzeitprüfung wird damit nicht ersetzt. Der ESP32-Build ist erfolgreich. Die Hardware-Leseprüfung des Python-Clients erfolgte separat, ohne Pumpen- oder Uhränderungen. Es wurden keine Hersteller-App und keine APK ausgeführt.

Noch offen: HA-Laufzeitprüfung, physischer ESP32, Firmwarestand, Temperatureinheit, Sensorpolarität und Pumpenschutz. Diese Vorabversion bestätigt keine sichere Fernsteuerung.

## Dokumentation und Lizenz

- [Protokoll und Feldbedeutung](PROTOKOLL.md)
- [Änderungen](CHANGELOG.md)
- [Drittanbieterhinweise](THIRD_PARTY.md)
- [MIT-Lizenz für den eigenen Projektcode](LICENSE)

Unabhängiges Projekt, keine offizielle AiPai-Integration. Die Hersteller-App/APK, entschlüsselte Herstellerdateien, Geräteseriennummern, private Netzadressen, Zugänge und Rohdiagnosen werden nicht mitgeliefert. Die Quellpakete enthalten keine Drittanbieterbibliotheken oder vorgebauten Firmware-Binärdateien.

## Aquarium Design 0.4.0

Diese Version führt die gemeinsame Aquarium-Designsprache 0.2.0 in HA und ESP32-Bridge ein. Die vereinfachte Einrichtung, Neu-Konfiguration und Tagesdiagramme aus 0.3.0 bleiben erhalten. Nach dem HACS-Update Home Assistant neu starten und die Ansicht neu laden. Die eigenständige ESP-Ansicht benötigt separat Firmware 0.4.0; ein HA-Update flasht keinen ESP.
