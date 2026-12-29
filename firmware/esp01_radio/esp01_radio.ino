// ESP-01 as the submarine's Wi-Fi radio. It serves the control page and passes messages to and from the XIAO.
// It decides nothing: if it stops, the XIAO stops every motor after 1 second. It does not surface by itself.
// TX -> XIAO D4, RX -> XIAO D5, VCC and CH_PD -> 3V3, GND -> GND.
// Build with -I../sub_control (page.h, wifi_name.h and link.h are shared with the XIAO program).
#include <ESP8266WiFi.h>
#include <Hash.h>
#include <base64.h>
#include <page.h>
#include <wifi_name.h>
#include <link.h>

struct Window {
  WiFiClient tcp;
  bool open = false;                              // true once it is a WebSocket
  unsigned long heard = 0;
  String head;                                    // HTTP request so far
  uint8_t in[140];                                // WebSocket bytes so far
  size_t n = 0;
} windows[4];

WiFiServer server(80);

void sendFrame(Window &w, uint8_t type, const char *data, size_t len) {
  uint8_t f[260];
  size_t h = len < 126 ? 2 : 4;
  if (h + len > sizeof f || (size_t)w.tcp.availableForWrite() < h + len) return;     // too slow: skip, never wait
  f[0] = 0x80 | type;
  if (h == 2) f[1] = len;
  else { f[1] = 126; f[2] = len >> 8; f[3] = len; }
  memcpy(f + h, data, len);
  w.tcp.write(f, h + len);
}

String header(const String &head, const char *name) {
  String low = head;
  low.toLowerCase();
  int i = low.indexOf(name);
  if (i < 0) return "";
  i += strlen(name);
  String v = head.substring(i, head.indexOf("\r\n", i));
  v.trim();
  return v;
}

void answerHttp(Window &w) {
  if (w.head.startsWith("GET /ws ")) {
    String key = header(w.head, "\r\nsec-websocket-key:");
    uint8_t hash[20];
    sha1(key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11", hash);
    w.tcp.print("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: " +
                base64::encode(hash, sizeof hash, false) + "\r\n\r\n");
    w.open = true;
  } else {
    if (w.head.startsWith("GET / ")) {
      w.tcp.printf("HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nCache-Control: no-store\r\nContent-Length: %u\r\nConnection: close\r\n\r\n",
                   (unsigned)(sizeof PAGE - 1));
      w.tcp.write((const uint8_t *)PAGE, sizeof PAGE - 1);
    } else w.tcp.print("HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n");
    w.tcp.stop(500);
  }
  w.head = "";
}

void readFrames(Window &w, int id) {
  while (w.tcp.available() && w.n < sizeof w.in) {
    w.in[w.n++] = w.tcp.read();
    size_t len = w.in[1] & 127;
    if (w.n < 2) continue;
    if (!(w.in[1] & 128) || len > 40) { w.tcp.stop(); return; }              // the page never sends this
    if (w.n < 6 + len) continue;
    char text[48];
    for (size_t i = 0; i < len; i++) text[i] = w.in[6 + i] ^ w.in[2 + i % 4];
    text[len] = 0;
    w.n = 0;
    uint8_t type = w.in[0] & 15;
    if (type == 8) { w.tcp.stop(); return; }
    if (type == 9) sendFrame(w, 10, text, len);
    if (type == 1 && !strpbrk(text, "\r\n*")) {
      char line[60];
      snprintf(line, sizeof line, "%d %s", id, text);
      linkSend(Serial, line);
    }
  }
}

void setup() {
  Serial.setRxBufferSize(1024);
  Serial.begin(LINK_BAUD);
  Serial.print("\n");                             // ends the noise from starting up
  linkSend(Serial, "hello");
  WiFi.persistent(false);
  WiFi.mode(WIFI_AP);
  WiFi.softAP(WIFI_NAME, WIFI_PASSWORD, 6, 0, 4);
  server.begin();
  server.setNoDelay(true);
}

void loop() {
  static LinkReader reader;
  static unsigned long hello = 0;
  unsigned long now = millis();
  if (now - hello > 500) { hello = now; linkSend(Serial, "hello"); }

  if (server.hasClient()) {
    Window *free = NULL;
    for (Window &w : windows) if (!w.tcp.connected()) free = &w;
    WiFiClient c = server.accept();
    if (free) {
      free->tcp = c; free->open = false; free->n = 0; free->head = ""; free->heard = now;
      free->tcp.setNoDelay(true);
      free->tcp.setTimeout(1000);
    } else c.stop();
  }

  for (int i = 0; i < 4; i++) {
    Window &w = windows[i];
    if (!w.tcp.connected()) continue;
    if (w.tcp.available()) w.heard = now;
    else if (now - w.heard > 4000) { w.tcp.stop(); continue; }               // gone, or never asked for anything
    if (w.open) { readFrames(w, i); continue; }
    while (w.tcp.available() && !w.open && w.tcp.connected()) {
      w.head += (char)w.tcp.read();
      if (w.head.endsWith("\r\n\r\n")) { answerHttp(w); break; }
      if (w.head.length() > 2000) { w.tcp.stop(); break; }
    }
  }

  while (const char *line = reader.read(Serial)) {                           // "window status" from the XIAO
    const char *text = strchr(line, ' ');
    int i = atoi(line);
    if (text && i >= 0 && i < 4 && windows[i].open && windows[i].tcp.connected()) sendFrame(windows[i], 1, text + 1, strlen(text + 1));
  }
}
