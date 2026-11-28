// Desktop-Prüfung des tatsächlichen ESP-Decoders, ohne ESP und Netzwerk.
#include <iostream>
#include <string>
#include "ato_decoder.h"
#include "local_identity.h"

int main() {
  std::string line;
  while (std::getline(std::cin, line)) {
    JsonDocument raw, state;
    if (deserializeJson(raw,line)) { std::cout << "null\n";continue; }
    if(raw["type"].as<std::string>()=="identity_fixture"){
      AtoIdentity identity;
      if(parseAtoIdentity(raw["raw"].as<std::string>(),raw["host"].as<std::string>(),raw["expected"].as<std::string>(),identity)){
        state["host"]=identity.host;state["serial"]=identity.serial;state["model"]=identity.model;
        std::string result;serializeJson(state,result);std::cout<<result<<'\n';
      }else std::cout<<"null\n";
      continue;
    }
    if (!decodeAto(raw,state)) {
      std::cout << "null\n";
    } else {
      std::string result; serializeJson(state,result); std::cout << result << '\n';
    }
  }
}
