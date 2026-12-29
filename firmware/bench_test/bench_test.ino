// Bench test for the RC submarine (Seeed XIAO ESP32-S3, Arduino-ESP32 core 3.x).
// Runs ONCE after power-on, then waits. Press the XIAO's R button to run it again.
// Pins (circuit board, check_connections.py):
//   D0/D1 L9110S B-IA/B-IB (propeller; stay <= 70 %)   D2 servo signal   D3 unused (R2/R3 removed: NO battery reading)
//   D9/D10 TB6612 AIN1/AIN2 (port ballast)   D8/D7 TB6612 BIN1/BIN2 (starboard ballast)
// Limits: ballast <= 70 % and short, rudder <= +-20 deg.
// There is no low-battery stop: check the battery with a meter before and after.

const int PROP1 = D0, PROP2 = D1, SERVO = D2;
const int PORT1 = D9, PORT2 = D10, STBD1 = D8, STBD2 = D7;
const int LED = LED_BUILTIN;          // orange user LED, on when LOW

const int MOTOR_HZ = 20000, MOTOR_BITS = 8;     // duty 0..255
const int SERVO_HZ = 50, SERVO_BITS = 14;       // 20 ms frame, 16384 steps

void servoDeg(float deg) {            // 0 = centre, + = one side, - = the other
  deg = constrain(deg, -20, 20);
  float us = 1500 + deg * 1000.0 / 90.0;
  ledcWrite(SERVO, (uint32_t)(us / 20000.0 * 16384));
}

// one H-bridge input gets PWM, the other is held low; 0 = coast
void drive(int a, int b, int pct) {
  int d = abs(pct) * 255 / 100;
  ledcWrite(a, pct > 0 ? d : 0);
  ledcWrite(b, pct < 0 ? d : 0);
}

void stopAll() {
  drive(PROP1, PROP2, 0); drive(PORT1, PORT2, 0); drive(STBD1, STBD2, 0);
}

void say(const char *what) {
  Serial.printf("%7.1f s  %s\n", millis() / 1000.0, what);
}

void step(const char *what, int ms) {
  say(what);
  delay(ms);
}

void ballast(const char *name, int a, int b) {
  char s[48];
  snprintf(s, sizeof s, "%s ballast: direction 1, 70 %%", name); drive(a, b, 70);  step(s, 1000);
  drive(a, b, 0);                                                  step("  stop", 700);
  snprintf(s, sizeof s, "%s ballast: direction 2, 70 %%", name); drive(a, b, -70); step(s, 1000);
  drive(a, b, 0);                                                  step("  stop", 1500);
}

void setup() {
  Serial.begin(115200);
  pinMode(LED, OUTPUT);
  for (int p : {PROP1, PROP2, PORT1, PORT2, STBD1, STBD2}) { ledcAttach(p, MOTOR_HZ, MOTOR_BITS); ledcWrite(p, 0); }
  ledcAttach(SERVO, SERVO_HZ, SERVO_BITS);
  servoDeg(0);

  for (int i = 0; i < 10; i++) { digitalWrite(LED, LOW); delay(150); digitalWrite(LED, HIGH); delay(350); }   // 5 s: step back
  digitalWrite(LED, LOW);
  say("START");

  // 1. rudder servo
  servoDeg(0);   step("rudder centre", 1000);
  servoDeg(-20); step("rudder -20 deg", 1000);
  servoDeg(20);  step("rudder +20 deg", 1000);
  servoDeg(0);   step("rudder centre", 1500);

  // 2. ballast motors, 1 s each way so the syringes end where they started
  ballast("PORT", PORT1, PORT2);
  ballast("STARBOARD", STBD1, STBD2);

  // 3. propeller, gently
  for (int p = 0; p <= 30; p += 2) { drive(PROP1, PROP2, p); delay(60); }
  step("propeller forward 30 %", 1500);
  drive(PROP1, PROP2, 0); step("  stop", 1500);
  for (int p = 0; p <= 30; p += 2) { drive(PROP1, PROP2, -p); delay(60); }
  step("propeller reverse 30 %", 1500);
  drive(PROP1, PROP2, 0);

  stopAll();
  servoDeg(0);
  say("DONE (press R to run again)");
}

void loop() {                         // finished: slow blink
  digitalWrite(LED, LOW); delay(100); digitalWrite(LED, HIGH); delay(1900);
  static unsigned long last = 0;
  if (millis() - last > 5000) { last = millis(); say("idle"); }
}
