// Separate, ausschließlich lesende Netzwerkbridge. Keine ATO-Schreibbefehle.
#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <HTTPClient.h>
#include "local_identity.h"
#include <WiFiManager.h>
#include <WebSocketsClient.h>
#include <ArduinoJson.h>
#include <Preferences.h>
#include <esp_system.h>
#include <time.h>
#include <vector>
#include "web_ui.h"
#include "ato_decoder.h"

WebServer server(80);
WebSocketsClient socketClient;
Preferences settings;
String serialNumber, brokerHost, brokerUser, brokerPassword;
uint16_t brokerPort = 8083;
String localHost;
bool localMode = false;
bool subscribed = false, pending = false, received = false;
uint32_t requestedAt = 0, receivedAt = 0, lastPing = 0;
int requestMonth = 1;
JsonDocument state;
std::vector<uint8_t> incoming, fragments;

void putString(std::vector<uint8_t>& out, const String& value) {
  out.push_back(value.length() >> 8); out.push_back(value.length() & 255);
  out.insert(out.end(), value.c_str(), value.c_str() + value.length());
}
void sendPacket(uint8_t header, const std::vector<uint8_t>& body) {
  std::vector<uint8_t> out = {header};
  size_t remaining = body.size();
  do {
    uint8_t digit = remaining % 128; remaining /= 128;
    out.push_back(digit | (remaining ? 128 : 0));
  } while (remaining);
  out.insert(out.end(), body.begin(), body.end());
  socketClient.sendBIN(out.data(), out.size());
}
void readLog() {
  // Einziger Geräteauftrag dieser Firmware. Kein generischer publish-Endpunkt.
  JsonDocument request;
  request["type"] = "readLog";
  struct tm utc;
  time_t now = time(nullptr);
  if (now > 1700000000 && gmtime_r(&now, &utc)) requestMonth = utc.tm_mon + 1;
  request["month"] = requestMonth;
  String payload; serializeJson(request, payload);
  std::vector<uint8_t> body;
  putString(body, "water/" + serialNumber + "/mob");
  body.insert(body.end(), payload.c_str(), payload.c_str() + payload.length());
  pending = true; requestedAt = millis();
  sendPacket(0x30, body);
}
void processPacket(uint8_t header, const uint8_t* body, size_t length) {
  const uint8_t type = header >> 4;
  if (type == 2) {
    if (length != 2 || body[1] != 0) { socketClient.disconnect(); return; }
    std::vector<uint8_t> subscription = {0, 1};
    putString(subscription, "water/" + serialNumber + "/dev");
    subscription.push_back(0); // QoS 0, nur genau diese Seriennummer
    sendPacket(0x82, subscription);
  } else if (type == 9) {
    if (length != 3 || body[0] != 0 || body[1] != 1 || body[2] != 0) {
      socketClient.disconnect(); return;
    }
    subscribed = true; readLog();
  } else if (type == 3 && length >= 2 && pending && !(header & 1) && !(header & 6)) {
    const size_t topicLength = (body[0] << 8) | body[1];
    if (topicLength + 2 > length) return;
    String topic;
    for (size_t i = 0; i < topicLength; ++i) topic += char(body[2 + i]);
    if (topic != "water/" + serialNumber + "/dev") return;
    JsonDocument raw;
    if (deserializeJson(raw, body + 2 + topicLength, length - 2 - topicLength)) return;
    if (!decodeAto(raw, state)) return;
    received = true; pending = false; receivedAt = millis();
  } else if (type == 14) {
    socketClient.disconnect();
  }
}
void consume(const uint8_t* bytes, size_t length) {
  if (incoming.size() + length > 16389) { incoming.clear(); socketClient.disconnect(); return; }
  incoming.insert(incoming.end(), bytes, bytes + length);
  while (incoming.size() >= 2) {
    size_t offset = 1, remaining = 0, multiplier = 1;
    uint8_t digit;
    do {
      if (offset >= incoming.size()) return;
      if (offset > 4) { incoming.clear(); socketClient.disconnect(); return; }
      digit = incoming[offset++]; remaining += (digit & 127) * multiplier; multiplier *= 128;
    } while (digit & 128);
    if (remaining > 16384) { incoming.clear(); socketClient.disconnect(); return; }
    if (incoming.size() < offset + remaining) return;
    processPacket(incoming[0], incoming.data() + offset, remaining);
    incoming.erase(incoming.begin(), incoming.begin() + offset + remaining);
  }
}
void socketEvent(WStype_t type, uint8_t* payload, size_t length) {
  if (type == WStype_CONNECTED) {
    incoming.clear(); fragments.clear(); subscribed = false; pending = false; received = false;
    std::vector<uint8_t> body; putString(body, "MQTT");
    body.insert(body.end(), {4, 0xc2, 0, 30});
    putString(body, "ato-esp-" + String((uint32_t)esp_random(), HEX));
    putString(body, brokerUser); putString(body, brokerPassword);
    sendPacket(0x10, body); lastPing = millis();
  } else if (type == WStype_DISCONNECTED) {
    subscribed = false; pending = false; received = false;
  } else if (type == WStype_BIN) {
    consume(payload, length);
  } else if (type == WStype_FRAGMENT_BIN_START || type == WStype_FRAGMENT || type == WStype_FRAGMENT_FIN) {
    if (type == WStype_FRAGMENT_BIN_START) fragments.clear();
    if (fragments.size() + length > 16389) { fragments.clear(); socketClient.disconnect(); return; }
    fragments.insert(fragments.end(), payload, payload + length);
    if (type == WStype_FRAGMENT_FIN) { consume(fragments.data(), fragments.size()); fragments.clear(); }
  }
}
bool numericSerial(const String& value) {
  if (value.isEmpty()) return false;
  for (size_t i = 0; i < value.length(); ++i) if (value[i] < '0' || value[i] > '9') return false;
  return true;
}
bool validLocalHost(const String& host) {
  IPAddress ip;
  return ip.fromString(host) && (ip[0]==10 || (ip[0]==172 && ip[1]>=16 && ip[1]<=31) || (ip[0]==192 && ip[1]==168));
}
void readLocalIdentity() {
  requestedAt=millis(); received=false;
  if (!validLocalHost(localHost)) return;
  HTTPClient http;
  http.setConnectTimeout(1500); http.setTimeout(1500);
  http.setFollowRedirects(HTTPC_DISABLE_FOLLOW_REDIRECTS);
  if (!http.begin("http://"+localHost+"/?sta=getip&callback=1")) return;
  const int status=http.GET();
  if (status!=200 || http.getSize()<0 || http.getSize()>1024) { http.end(); return; }
  const int expectedLength=http.getSize();char buffer[1025];
  const size_t length=http.getStream().readBytes(buffer,expectedLength);http.end();
  if(length!=size_t(expectedLength))return;buffer[length]=0;String raw(buffer);
  AtoIdentity identity;
  if(!parseAtoIdentity(raw.c_str(),localHost.c_str(),serialNumber.c_str(),identity))return;
  state.clear();state["local_status"]="Erkannt";
  state["identity"]["host"]=identity.host;state["identity"]["serial"]=identity.serial;state["identity"]["model"]=identity.model;
  if(serialNumber.isEmpty()){
    serialNumber=identity.serial.c_str();settings.begin("ato",false);settings.putString("serial",serialNumber);settings.end();
  }
  received=true;receivedAt=millis();
}
void setup() {
  Serial.begin(115200); WiFi.mode(WIFI_STA);
  settings.begin("ato", false);
  serialNumber = settings.getString("serial", "");
  brokerHost = settings.getString("host", "mqtt.doseen.com");
  brokerUser = settings.getString("user", ""); brokerPassword = settings.getString("pass", "");
  brokerPort = settings.getUShort("port", 8083);
  localMode=settings.getString("mode",brokerPassword.isEmpty()?"local":"cloud")=="local";
  localHost=settings.getString("ato_host","");
  String portText(brokerPort);
  WiFiManagerParameter modeField("mode", "Verbindung: local oder cloud", localMode?"local":"cloud", 5);
  WiFiManagerParameter localField("ato_host", "ATO-IP (lokale Identitaet, keine Messwerte)",localHost.c_str(),15);
  WiFiManagerParameter serialField("serial", "ATO-Seriennummer", serialNumber.c_str(), 32);
  WiFiManagerParameter hostField("host", "MQTT-Host", brokerHost.c_str(), 128);
  WiFiManagerParameter portField("port", "MQTT-WebSocket-Port", portText.c_str(), 5);
  WiFiManagerParameter userField("user", "MQTT-Benutzer", brokerUser.c_str(), 64);
  WiFiManagerParameter passField("pass", "MQTT-Passwort (leer: behalten)", "", 128, "type=\"password\"");
  WiFiManager manager;
  for (auto field : {&modeField,&localField,&serialField, &hostField, &portField, &userField, &passField}) manager.addParameter(field);
  bool saved = false;
  manager.setSaveParamsCallback([&saved]() { saved = true; });
  manager.setConfigPortalTimeout(180);
  char portalPassword[17];
  snprintf(portalPassword, sizeof(portalPassword), "%08lx%08lx", (unsigned long)esp_random(), (unsigned long)esp_random());
  Serial.printf("WLAN-Einrichtung: ATO-Bridge, Einmalpasswort: %s\n", portalPassword);
  // Nach späterem Flash: USB-Seriell 'setup' beim Start öffnet die Einrichtung erneut.
  Serial.println("Innerhalb von 3 Sekunden 'setup' senden, um die Einrichtung zu öffnen.");
  uint32_t start = millis(); String command;
  while (millis() - start < 3000) { while (Serial.available()) command += char(Serial.read()); delay(10); }
  const bool needsSetup = (localMode ? !validLocalHost(localHost) : (!numericSerial(serialNumber) || brokerUser.isEmpty() || brokerPassword.isEmpty())) || command.indexOf("setup") >= 0;
  bool connected = needsSetup ? manager.startConfigPortal("ATO-Bridge", portalPassword) : manager.autoConnect("ATO-Bridge", portalPassword);
  if (!connected) { ESP.restart(); return; }
  if (saved) {
    localMode=String(modeField.getValue())=="local";localHost=localField.getValue();localHost.trim();
    settings.putString("mode",localMode?"local":"cloud");settings.putString("ato_host",localHost);
    serialNumber = serialField.getValue(); serialNumber.trim(); brokerHost = hostField.getValue();
    brokerUser = userField.getValue(); String newPassword = passField.getValue();
    if (!newPassword.isEmpty()) brokerPassword = newPassword;
    const long port = String(portField.getValue()).toInt();
    if (port > 0 && port <= 65535) brokerPort = port;
    settings.putString("serial", serialNumber); settings.putString("host", brokerHost);
    settings.putString("user", brokerUser); settings.putString("pass", brokerPassword); settings.putUShort("port", brokerPort);
  }
  settings.end();
  if(!localMode) configTime(0, 0, "pool.ntp.org"); // Nur Bridge-Uhr, niemals ATO-Uhr.
  server.on("/", HTTP_GET, []() { server.send_P(200, "text/html; charset=utf-8", ATO_HTML); });
  server.on("/ato.js", HTTP_GET, []() { server.send_P(200, "text/javascript; charset=utf-8", ATO_JS); });
  server.on("/api/status", HTTP_GET, []() {
    JsonDocument result;
    const bool available = (localMode || subscribed) && received && millis() - receivedAt < 120000;
    result["mode"]=localMode?"local":"cloud";
    result["available"] = available;
    if (received) result["age_seconds"] = (millis() - receivedAt) / 1000;
    if (available) result["data"].set(state.as<JsonVariantConst>());
    String response; serializeJson(result, response);
    server.sendHeader("Cache-Control", "no-store");
    server.send(200, "application/json; charset=utf-8", response);
  });
  server.onNotFound([]() { server.send(404, "text/plain", "Nicht gefunden"); });
  server.begin(); Serial.print("Webinterface: http://"); Serial.println(WiFi.localIP());
  requestedAt=millis()-60001;
  if (!localMode && numericSerial(serialNumber) && !brokerHost.isEmpty() && !brokerUser.isEmpty() && !brokerPassword.isEmpty()) {
    socketClient.onEvent(socketEvent); socketClient.setReconnectInterval(5000);
    socketClient.begin(brokerHost.c_str(), brokerPort, "/mqtt", "mqtt");
  }
}
void loop() {
  server.handleClient();
  if(localMode){if(millis()-requestedAt>60000)readLocalIdentity();return;}
  socketClient.loop();
  if (subscribed && millis() - lastPing > 15000) { sendPacket(0xc0, {}); lastPing = millis(); }
  if (pending && millis() - requestedAt > 15000) { pending = false; received = false; }
  if (subscribed && !pending && millis() - requestedAt > 60000) readLog();
}
