// Desktop-Prüfung des tatsächlichen ESP-Decoders, ohne ESP und Netzwerk.
#include <iostream>
#include <string>
#include "ato_decoder.h"

int main() {
  std::string line;
  while (std::getline(std::cin, line)) {
    JsonDocument raw, state;
    if (deserializeJson(raw, line) || !decodeAto(raw,state)) {
      std::cout << "null\n";
    } else {
      std::string result; serializeJson(state,result); std::cout << result << '\n';
    }
  }
}
