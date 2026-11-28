#pragma once
#include <ArduinoJson.h>
#include <cmath>
#include <cstdlib>
#include <string>

inline bool atoNumber(JsonVariantConst value, double& out) {
  if (value.isNull() || value.is<bool>()) return false;
  if (value.is<double>()) { out = value.as<double>(); return std::isfinite(out); }
  if (!value.is<const char*>()) return false;
  const char* text = value.as<const char*>(); char* end;
  out = std::strtod(text, &end);
  return end != text && *end == 0 && std::isfinite(out);
}
inline int atoChoice(JsonVariantConst value, int lo, int hi) {
  double number;
  return atoNumber(value, number) && number >= lo && number <= hi && number == int(number) ? int(number) : -1;
}
inline bool decodeAto(const JsonDocument& raw, JsonDocument& out) {
  if (raw["type"].as<std::string>() != "readLog") return false;
  out.clear();
  for (const char* key : {"temperature_raw", "temperature_correction", "temperature", "mode", "operation", "duration", "device_clock", "daily_count", "monthly_count"}) out[key] = nullptr;
  double temp, correction = 0, duration;
  if (atoNumber(raw["tempPlus"], correction) && correction != -1000) out["temperature_correction"] = correction;
  else correction = 0;
  if (atoNumber(raw["temp"], temp)) { out["temperature_raw"] = temp; out["temperature"] = temp + correction; }
  if (atoNumber(raw["waterTime"], duration) && duration >= 0) out["duration"] = duration / 1000;
  const int mode = atoChoice(raw["waterMode"], 0, 1), operation = atoChoice(raw["isrun"], 0, 2);
  if (mode >= 0) out["mode"] = mode == 1 ? "Timer" : "Traditionell";
  if (operation >= 0) out["operation"] = operation == 1 ? "Freigegeben" : operation == 0 ? "Manuell gestoppt" : "Wassermangel oder Pumpenfehler";
  const int year = atoChoice(raw["year"], 2000, 2099), month = atoChoice(raw["month"], 1, 12), day = atoChoice(raw["day"], 1, 31);
  const int hour = atoChoice(raw["hour"], 0, 23), minute = atoChoice(raw["minute"], 0, 59);
  const int days[] = {31,28,31,30,31,30,31,31,30,31,30,31};
  const bool leap = year > 0 && (year % 4 == 0 && (year % 100 != 0 || year % 400 == 0));
  const bool validClock = year > 0 && month > 0 && day > 0 && day <= days[month-1] + (month == 2 && leap ? 1 : 0) && hour >= 0 && minute >= 0;
  if (validClock) {
    char clock[20]; snprintf(clock,sizeof(clock),"%04d-%02d-%02d %02d:%02d",year,month,day,hour,minute);
    out["device_clock"] = clock;
  }
  JsonDocument logs;
  const char* msg = raw["msg"].as<const char*>();
  if (msg) deserializeJson(logs, msg);
  else if (raw["msg"].is<JsonObjectConst>()) logs.set(raw["msg"]);
  JsonObject history = out["history"].to<JsonObject>();
  for (JsonPairConst pair : logs.as<JsonObjectConst>()) {
    std::string key(pair.key().c_str());
    if (key.size() < 2 || key.size() > 3 || key[0] != 'm') continue;
    const int logMonth = atoi(key.c_str()+1);
    if (logMonth < 1 || logMonth > 12 || key != "m" + std::to_string(logMonth) || !pair.value().is<const char*>()) continue;
    std::string counts(pair.value().as<const char*>());
    if (!counts.empty() && counts.back() == ',') counts.pop_back();
    uint32_t values[31]; bool valid = true; size_t position = 0;
    for (int i=0;i<31;++i) {
      const size_t end = counts.find(',',position);
      std::string token = counts.substr(position, end == std::string::npos ? end : end-position);
      if (token.empty() || token.size()>9) { valid=false; break; }
      for (char c : token) if (c<'0'||c>'9') valid=false;
      if (!valid || (i<30 && end==std::string::npos) || (i==30 && end!=std::string::npos)) { valid=false; break; }
      values[i]=strtoul(token.c_str(),nullptr,10); position=end+1;
    }
    if (!valid) continue;
    JsonArray list=history[key].to<JsonArray>();
    uint64_t total=0;
    for (uint32_t value : values) { list.add(value); total+=value; }
    if (validClock && mode==1 && logMonth==month) { out["daily_count"]=values[day-1];out["monthly_count"]=total; }
  }
  return true;
}
