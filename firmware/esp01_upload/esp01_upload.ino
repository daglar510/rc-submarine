// Turns the XIAO into a USB adapter for uploading to the ESP-01 (GPIO0 on GND while it powers up).
// Every motor stays off. Upload sub_control again afterwards.
void setup() {
  for (int p : {D0, D1, D2, D7, D8, D9, D10}) { pinMode(p, OUTPUT); digitalWrite(p, LOW); }
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.setRxBufferSize(40000);                  // esptool sends blocks of 16 kB
  Serial.setTxBufferSize(4096);
  Serial.begin(115200);
  Serial1.setRxBufferSize(8192);
  Serial1.begin(115200, SERIAL_8N1, D4, D5);
}

void loop() {
  uint8_t b[256];
  int n = min(Serial.available(), (int)min(sizeof b, (size_t)Serial1.availableForWrite()));
  if (n > 0) Serial1.write(b, Serial.read(b, n));
  n = min(Serial1.available(), (int)sizeof b);
  if (n > 0) Serial.write(b, Serial1.read(b, n));
  digitalWrite(LED_BUILTIN, millis() / 250 % 2);  // fast blink = upload mode
}
