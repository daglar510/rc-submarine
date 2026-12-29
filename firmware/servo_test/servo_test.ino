// Servo-only test for the RC submarine (Seeed XIAO ESP32-S3, Arduino-ESP32 core 3.x or newer).
// Sweeps the MG90S over nearly its whole range (about 160-180 degrees), again and again.
// TAKE THE RUDDER LINKAGE OFF THE SERVO FIRST: in the submarine the rudder may only move +-20 degrees.
// The propeller and both ballast motors are held off.

const int SERVO = D2;
const int MOTORS[] = {D0, D1, D7, D8, D9, D10};
const int LED = LED_BUILTIN;                      // orange user LED, on when LOW

const int MIN_US = 600, MAX_US = 2400, MID_US = 1500;   // kept just inside the end stops

void servoUs(int us) { ledcWrite(SERVO, (uint32_t)us * 16384 / 20000); }   // 50 Hz, 14 bit

void sweep(int from, int to) {                    // about 1.8 s for the whole range
  int dir = to > from ? 10 : -10;
  for (int us = from; us != to; us += dir) { servoUs(us); delay(10); }
  servoUs(to);
}

void setup() {
  for (int p : MOTORS) { pinMode(p, OUTPUT); digitalWrite(p, LOW); }
  Serial.begin(115200);
  pinMode(LED, OUTPUT);
  bool ok = ledcAttach(SERVO, 50, 14);
  servoUs(MID_US);
  for (int i = 0; i < 6; i++) { digitalWrite(LED, LOW); delay(150); digitalWrite(LED, HIGH); delay(350); }   // 3 s
  Serial.println(ok ? "servo signal ON" : "servo signal FAILED");
  sweep(MID_US, MIN_US);
}

void loop() {                                     // light on = turning one way, off = the other way
  Serial.println("one way");   digitalWrite(LED, LOW);  sweep(MIN_US, MAX_US); delay(700);
  Serial.println("other way"); digitalWrite(LED, HIGH); sweep(MAX_US, MIN_US); delay(700);
}
