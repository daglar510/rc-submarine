// PC control for the RC submarine (Seeed XIAO ESP32-S3, Arduino-ESP32 core 4.x).
// Connect the PC to the Wi-Fi network in wifi_name.h and open http://192.168.4.1
// The network comes from an ESP-01 on D4/D5 if there is one (see ../esp01_radio), otherwise from the XIAO itself.
// D0/D1 L9110S B-IA/B-IB (propeller)   D2 servo   D9/D10 port ballast   D8/D7 starboard ballast
// D4 from ESP-01 TX   D5 to ESP-01 RX
// There is no battery reading on this board: measure the battery before every dive.


#include <atomic>
#include <WiFi.h>
#include <Preferences.h>
#include <esp_http_server.h>
#include "control.h"
#include "page.h"
#include "wifi_name.h"
#include "link.h"

const int SERVO = D2;
const int PINS[MOTORS][2] = {{D0, D1}, {D9, D10}, {D8, D7}};     // propeller, port, starboard
const int LED = LED_BUILTIN;                      // orange, on when LOW
const int RADIO_RX = D4, RADIO_TX = D5;           // ESP-01 TX, RX

// "reversed" ticks on the page, remembered
const int SWAP[MOTORS] = {4, 1, 2}, SWAP_SERVO = 8;

portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;
struct { int servo, motor[MOTORS]; unsigned long at; bool any; } cmd = {};   // the last command
std::atomic<int> swaps{0};
std::atomic<bool> saveSwaps{false};
char status[160] = "{}";                          // written by loop()
std::atomic<int> driver{-1};                      // the window that is driving: its socket, or RADIO + its number on the ESP-01
const int RADIO = 1000;
bool radio = false;                               // an ESP-01 has been heard

Control ctl;
Preferences store;

void bridge(int a, int b, int pct) {              // one input gets PWM, the other is low; 0 = off
  int d = abs(pct) * 255 / 100;
  ledcWrite(a, pct > 0 ? d : 0);
  ledcWrite(b, pct < 0 ? d : 0);
}

void servoDeg(int deg) { ledcWrite(SERVO, (uint32_t)((1500 + deg * 1000 / 90) * 16384L / 20000)); }

esp_err_t sendPage(httpd_req_t *req) {
  httpd_resp_set_type(req, "text/html; charset=utf-8");
  httpd_resp_set_hdr(req, "Cache-Control", "no-store");
  return httpd_resp_send(req, PAGE, HTTPD_RESP_USE_STRLEN);
}

// Messages: "H" take control, "C servo propeller port starboard", "W reversed bits". Answer: the status.
void command(int who, const char *in, char *out, size_t size) {
  if (in[0] == 'H') driver = who;
  if (driver != who) { strlcpy(out, "BUSY", size); return; }
  int v, m[MOTORS];
  if (sscanf(in, "C %d %d %d %d", &v, &m[PROP], &m[PORT], &m[STBD]) == 4) {
    portENTER_CRITICAL(&mux);
    cmd = {v, {m[PROP], m[PORT], m[STBD]}, millis(), true};
    portEXIT_CRITICAL(&mux);
  } else if (in[0] == 'W' && sscanf(in + 1, "%d", &v) == 1) {
    swaps = v & 15;
    saveSwaps = true;
  }
  char s[sizeof status];
  portENTER_CRITICAL(&mux); memcpy(s, status, sizeof s); portEXIT_CRITICAL(&mux);
  strlcpy(out, s, size);
}

esp_err_t onSocket(httpd_req_t *req) {            // from the XIAO's own Wi-Fi
  if (req->method == HTTP_GET) return ESP_OK;     // handshake
  char in[48] = {}, out[sizeof status];
  httpd_ws_frame_t f = {};
  f.type = HTTPD_WS_TYPE_TEXT;
  if (httpd_ws_recv_frame(req, &f, 0) != ESP_OK || f.len >= sizeof in) return ESP_FAIL;
  f.payload = (uint8_t *)in;
  if (f.len && httpd_ws_recv_frame(req, &f, sizeof in - 1) != ESP_OK) return ESP_FAIL;
  if (f.type != HTTPD_WS_TYPE_TEXT) return ESP_OK;
  command(httpd_req_to_sockfd(req), in, out, sizeof out);
  httpd_ws_frame_t answer = {};
  answer.type = HTTPD_WS_TYPE_TEXT; answer.payload = (uint8_t *)out; answer.len = strlen(out);
  return httpd_ws_send_frame(req, &answer);
}

void pollRadio() {                                // from the ESP-01: "window message", or "hello" when nobody is connected
  static LinkReader reader;
  while (const char *line = reader.read(Serial1)) {
    radio = true;
    const char *in = strchr(line, ' ');
    if (!in) continue;
    int window = atoi(line);
    char out[sizeof status + 8];
    int n = snprintf(out, sizeof out, "%d ", window);
    command(RADIO + window, in + 1, out + n, sizeof out - n);
    linkSend(Serial1, out);
  }
}

void startWeb() {
  httpd_config_t c = HTTPD_DEFAULT_CONFIG();
  c.stack_size = 8192; c.lru_purge_enable = true;
  httpd_handle_t server = NULL;
  if (httpd_start(&server, &c) != ESP_OK) { Serial.println("web server FAILED"); return; }
  httpd_uri_t page = {}; page.uri = "/"; page.method = HTTP_GET; page.handler = sendPage;
  httpd_uri_t ws = {}; ws.uri = "/ws"; ws.method = HTTP_GET; ws.handler = onSocket; ws.is_websocket = true;
  bool ok = httpd_register_uri_handler(server, &page) == ESP_OK && httpd_register_uri_handler(server, &ws) == ESP_OK;
  Serial.println(ok ? "web page ready: http://192.168.4.1" : "web page FAILED");
}

void setup() {
  for (auto &m : PINS) for (int p : m) { pinMode(p, OUTPUT); digitalWrite(p, LOW); }     // first of all: every motor off
  bool ok = true;
  for (auto &m : PINS) for (int p : m) ok &= ledcAttach(p, 20000, 8) && ledcWrite(p, 0);
  ok &= ledcAttach(SERVO, 50, 14);
  servoDeg(0);
  pinMode(LED, OUTPUT);
  Serial.begin(115200);
  if (!ok) Serial.println("motor outputs FAILED");

  store.begin("sub");
  swaps = store.getInt("reversed", 0);
  Serial1.setTxBufferSize(1024);
  Serial1.begin(LINK_BAUD, SERIAL_8N1, RADIO_RX, RADIO_TX);
  for (unsigned long t = millis(); !radio && millis() - t < 3000; delay(5)) pollRadio();
  if (radio) Serial.println("using the ESP-01's Wi-Fi");
  else {
    WiFi.mode(WIFI_AP);
    WiFi.setSleep(false);
    Serial.println(WiFi.softAP(WIFI_NAME, WIFI_PASSWORD, 6, 0, 2) ? "Wi-Fi ready" : "Wi-Fi FAILED");
    startWeb();
  }
  enableLoopWDT();                                // if loop() ever hangs, the XIAO restarts with the motors off
}

void loop() {
  static unsigned long last = millis();
  delay(10);
  unsigned long now = millis();
  long dt = now - last;
  last = now;

  pollRadio();
  if (saveSwaps.exchange(false)) store.putInt("reversed", swaps);
  portENTER_CRITICAL(&mux); auto c = cmd; portEXIT_CRITICAL(&mux);
  ctl.wantServo = c.servo;
  for (int i = 0; i < MOTORS; i++) ctl.want[i] = c.motor[i];
  long age = c.any ? (long)(millis() - c.at) : LOST_MS + 1;
  ctl.update(dt, age);

  for (int i = 0; i < MOTORS; i++) bridge(PINS[i][0], PINS[i][1], (swaps & SWAP[i] ? -1 : 1) * (int)ctl.motor[i]);
  servoDeg((swaps & SWAP_SERVO ? -1 : 1) * ctl.servo);

  char s[sizeof status];
  snprintf(s, sizeof s, "{\"servo\":%d,\"prop\":%d,\"port\":%d,\"stbd\":%d,\"swap\":%d,\"up\":%lu}",
           ctl.servo, (int)ctl.motor[PROP], (int)ctl.motor[PORT], (int)ctl.motor[STBD], swaps.load(), now / 1000);
  portENTER_CRITICAL(&mux); memcpy(status, s, sizeof s); portEXIT_CRITICAL(&mux);

  digitalWrite(LED, ctl.lost ? (now % 1000 < 100 ? LOW : HIGH) : LOW);     // on = PC is driving, short blink = waiting for the PC
}
