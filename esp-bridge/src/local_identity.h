#pragma once
#include <string>

struct AtoIdentity { std::string host, serial, model; };
inline std::string atoTrim(std::string s) {
  const auto first=s.find_first_not_of(" \t\r\n"),last=s.find_last_not_of(" \t\r\n");
  return first==std::string::npos?"":s.substr(first,last-first+1);
}
inline bool parseAtoIdentity(std::string raw,const std::string& host,const std::string& expected,AtoIdentity& result) {
  raw=atoTrim(raw); std::string fields[4]; size_t position=0;
  for(int i=0;i<4;++i){
    const auto end=raw.find(',',position);
    if((i<3&&end==std::string::npos)||(i==3&&end!=std::string::npos))return false;
    fields[i]=atoTrim(raw.substr(position,end==std::string::npos?end:end-position));position=end+1;
  }
  if(fields[0]!=host||fields[3]!="W01"||fields[1].empty()||fields[1].size()>64)return false;
  for(char c:fields[1])if(c<'0'||c>'9')return false;
  if(!expected.empty()&&expected!=fields[1])return false;
  result={host,fields[1],fields[3]};return true;
}
