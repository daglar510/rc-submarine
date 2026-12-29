// The wire between the XIAO and the ESP-01: one text line per message, "text*XX", XX = CRC-8 of the text.
// A damaged line (or the noise the ESP-01 prints when it starts) is thrown away.
#pragma once
#include <Arduino.h>
const unsigned long LINK_BAUD = 115200;

inline uint8_t linkCrc(const char *p, size_t n) {
  uint8_t c = 0;
  while (n--) { c ^= (uint8_t)*p++; for (int i = 0; i < 8; i++) c = c & 0x80 ? c << 1 ^ 0x07 : c << 1; }
  return c;
}

inline void linkSend(Print &out, const char *text) { out.printf("%s*%02X\n", text, linkCrc(text, strlen(text))); }

struct LinkReader {
  char buf[200];
  size_t n = 0;                                   // sizeof buf = too long, wait for the next line

  const char *read(Stream &in) {                  // the next good line, or NULL; valid until the next call
    while (in.available()) {
      char c = in.read();
      if (c != '\n') {
        if (n < sizeof buf) buf[n++] = c;
        continue;
      }
      size_t len = n;
      n = 0;
      if (len < 4 || len == sizeof buf || buf[len - 3] != '*') continue;
      char crc[3];
      snprintf(crc, sizeof crc, "%02X", linkCrc(buf, len - 3));
      if (crc[0] != buf[len - 2] || crc[1] != buf[len - 1]) continue;
      buf[len - 3] = 0;
      return buf;
    }
    return NULL;
  }
};
