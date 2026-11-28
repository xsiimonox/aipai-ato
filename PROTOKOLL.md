# AiPai ATO: belegtes Leseprotokoll

Stand: 28. November 2026. Grundlage sind die vom Nutzer bereitgestellte APK 3.1.93, der ATO-Screenshot und zwei erfolgreiche, getrennte readLog-Abfragen über MQTT. Die APK wurde statisch ausgewertet und nicht ausgeführt. Herstellerdateien, deren entschlüsselte Inhalte, Zugangsdaten und private Geräteantworten werden nicht im Repository verteilt.

APK-SHA-256: `bf4c837951a1006f01f0d65afd0c0841250f9cf027ce4f494fac6da59e7bcd73`.

Relevante APK-Dateien: `assets/widget/ctrl-water.html`, `assets/widget/script/public.js`, `assets/widget/script/topRightBtns_water.js`, `assets/widget/utils/i18n-water.js`. Der Screenshot zeigt dieselbe ATO-Ansicht: Temperatur, Geräteuhr, Timer-Modus, Starttaste und Nachfüllzähler. Er belegt keine freigegebene Fernsteuerung und keine Temperatureinheit.

## Transport

Die ATO-Seite verbindet sich mit `ws://mqtt.doseen.com:8083/mqtt`, MQTT 3.1.1 über WebSocket. Der in dieser App-Version belegte Transport ist Cloud und ohne TLS. Ein lokaler HTTP-Gerätetransport ist nicht belegt. Die nutzerseitig bekannte IP wird deshalb nicht als funktionierende lokale API ausgegeben.

- Gerätedaten abonnieren: `water/<Seriennummer>/dev`, QoS 0.
- Einzige erlaubte Geräteanfrage: `water/<Seriennummer>/mob`, Payload `{"type":"readLog","month":<1 bis 12>}`, QoS 0, nicht retained.
- Abonnement muss vor der Anfrage bestätigt sein. Client-ID je Verbindung eindeutig, damit die Hersteller-App nicht durch eine identische Client-ID abgemeldet wird.
- Nur das Thema der konfigurierten numerischen Seriennummer abonnieren. Keine Wildcards und keine anderen Gerätekennungen.
- Retained Nachrichten, Fremdthemen und andere Antworttypen gelten nicht als aktuelle Leseantwort.

**Korrektur zur bisherigen Recherche:** Das experimentelle Gen2-Schema des Lampenprojekts mit `dev/<Seriennummer>` und `mob/<Client-ID>` ist für diese ATO-Seite nicht der verwendete Weg. Die neue Implementierung verwendet ausschließlich das hier belegte ATO-Schema. Das Altprojekt bleibt unverändert.

## Antwortfelder

| Feld | Belegte Verarbeitung und Grenze |
| --- | --- |
| `type` | Muss `readLog` sein. |
| `temp` | Numerischer Temperaturwert, am Gerät auch als Zeichenkette erhalten. Keine zusätzliche Skalierung in der App. Die ausgewerteten ATO-Dateien und der Screenshot nennen keine ausdrückliche Einheit; daher vorerst ohne °C-/°F-Zuordnung. |
| `tempPlus` | Optionaler additiver Korrekturwert. Die App zeigt `temp + tempPlus`; Sentinel `-1000` bedeutet dort keine Korrektur. Abwesenheit entspricht keiner zusätzlich gemeldeten Korrektur. Keine Kalibrierung senden. |
| `waterMode` | `1`: Timer-Modus, `0`: traditioneller Modus. Andere/fehlende Werte unbekannt. |
| `waterTime` | In der App durch 1000 geteilt als Sekunden angezeigt. Das ist eine konfigurierte Dauer, keine gemessene Pumpenlaufzeit. |
| `isrun` | `0`: manuell gestoppt; `1`: Betriebsfreigabe; `2`: Wassermangel **oder** Pumpenfehler. Kein eindeutiger Pumpenlauf und kein separater Füllstand. |
| `year`, `month`, `day`, `hour`, `minute` | Geräteuhr. Keine belegte Zeitzone; nicht als UTC-Messzeit oder Empfangszeit ausgeben. Ungültige Kalenderdaten verwerfen. |
| `msg` | JSON-Zeichenkette mit Monatsfeldern `m1` bis `m12`. Je Monat 31 durch Komma getrennte nichtnegative Tageszähler, häufig mit abschließendem Komma. Keine Volumenwerte und keine einzeln belegten Jahresangaben. |

Der Decoder akzeptiert nur vollständige Monatsreihen mit 31 gültigen Tagesfeldern. Fehlende Daten bleiben unbekannt; es werden keine Nullen angehängt. Summen und Tageszähler beziehen sich auf den vom Gerät gemeldeten Monat/Tag. Laut App zählt der traditionelle Modus keine Nachfüllungen; dort bleiben diese aktuellen Zähler unbekannt. Eine Monatssumme ist kein monotoner Gesamtzähler und bekommt deshalb keine HA-Klasse `total_increasing`.

## Freigabegrenzen

Die App enthält Start/Stop mit zusätzlichem `status:1`, Wiederherstellung, Moduswechsel, Uhrkorrektur, Kalibrierung, Reset und Update. Diese sind **keine implementierten oder freigegebenen Aktionen**. Die App ändert ihre Start-/Stop-Schaltfläche bereits beim Senden; das belegt keinen zurückgelesenen Motorzustand. Die Integration kopiert dieses optimistische Verhalten nicht.

Die App synchronisiert bei abweichender Uhr automatisch die ATO-Zeit. Dieser Nebeneffekt wird bewusst nicht übernommen. Auch Fehler werden nicht automatisch quittiert. Das Nachfüllverhalten bleibt Aufgabe des Originalgeräts.

## Aktualität und Prüfgrenze

HA liest alle 60 Sekunden, mit maximal 15 Sekunden Wartezeit einschließlich Verbindungsaufbau. Ein fehlgeschlagener Abruf setzt die Sensoren auf nicht verfügbar. Die Oberfläche blendet Daten spätestens ab 120 Sekunden Alter aus und unterscheidet Geräteuhr von Empfangszeit.

Die Bridge fragt ebenfalls alle 60 Sekunden ab, verwirft unbeantwortete Anfragen nach 15 Sekunden und kennzeichnet Daten spätestens nach 120 Sekunden als nicht verfügbar. WebSocket-Abbruch verwirft die aktuelle Verfügbarkeit. Der anfängliche Anfrage-Monat stammt aus der UTC-Uhr der Bridge; NTP setzt nur die Bridge-Uhr. Die angezeigten Tages-/Monatszähler verwenden die zurückgemeldete Geräteuhr.

Technisch bestätigt: separate MQTT-WebSocket-Leseabfrage und anschließend der tatsächlich implementierte Python-Client mit einer neuen Leseantwort. Nicht geprüft: HA-Core-Laufzeit, physischer ESP32, Sensorpolarität, Temperaturmesstoleranz, Pumpenlauf, Schutzabschaltungen und Wiederanlauf. Die MQTT-Themenzuordnung allein bestätigt nicht, dass die bekannte LAN-IP dieselbe Geräteidentität zurückliefert.
