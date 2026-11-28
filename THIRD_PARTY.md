# Drittanbieter und Herkunft

Der eigene Python-, JavaScript- und C++-Projektcode steht unter MIT. Die nachfolgenden Abhängigkeiten behalten ihre eigenen Lizenzen. Sie werden für Entwicklung/Betrieb vom jeweiligen Paketanbieter bezogen; die öffentlichen Quellpakete enthalten keine Bibliothekskopien oder vorgebauten Firmware-Binärdateien.

| Abhängigkeit | Version | Lizenz / Quelle |
| --- | --- | --- |
| paho-mqtt | 2.1.0 | [EPL 2.0 / EDL 1.0](https://github.com/eclipse-paho/paho.mqtt.python/tree/v2.1.0) |
| WiFiManager | 2.0.17 | [MIT](https://github.com/tzapu/WiFiManager/tree/v2.0.17) |
| arduinoWebSockets | 2.6.1 | [LGPL 2.1](https://github.com/Links2004/arduinoWebSockets/tree/2.6.1) |
| ArduinoJson | 7.4.2 | [MIT](https://github.com/bblanchon/ArduinoJson/tree/v7.4.2) |
| Arduino-ESP32 | 2.0.17 | [LGPL 2.1 oder neuer und weitere Komponentenlizenzen](https://github.com/espressif/arduino-esp32/tree/2.0.17) |
| PlatformIO Espressif32 | 6.9.0 | [Apache 2.0](https://github.com/platformio/platform-espressif32/tree/v6.9.0) |
| Playwright (nur Tests) | siehe package-lock.json | [Apache 2.0](https://github.com/microsoft/playwright) |

Home Assistant wird über seine öffentlichen Integrationsschnittstellen verwendet und nicht mitgeliefert. Der C++-Build bezieht weitere SDK-/Toolchain-Komponenten über PlatformIO; deren Lizenzhinweise gelten ebenfalls. Wer selbst Firmware-Binärdateien weiterverteilt, muss die jeweiligen Bedingungen einschließlich etwaiger Quell- und Relinkpflichten beachten. Die vollständigen eigenen Firmwarequellen und die festgelegten Buildversionen liegen hier vor.

Das Leseprotokoll wurde unabhängig anhand der vom Nutzer bereitgestellten AiPai-App 3.1.93 analysiert. Der Nachweis steht in [PROTOKOLL.md](PROTOKOLL.md). Es werden keine Herstellerimplementierungen, APK-Ressourcen, Screenshots oder Zugangsdaten verteilt. AiPai und andere Namen bleiben Kennzeichen ihrer jeweiligen Inhaber.
