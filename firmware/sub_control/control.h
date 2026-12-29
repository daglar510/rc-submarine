// Decisions only, no hardware: turns what the PC asks for into what the motors do. Called from loop().
#pragma once

const long LOST_MS = 1000;             // no command for this long: every motor stops
const float SLEW = 500;                // % per second, so 0 to 100 % takes 0.2 s (keeps the magnetic coupling from slipping)

enum { PROP, PORT, STBD, MOTORS };

struct Control {
  int want[MOTORS] = {};               // from the PC, -100 to 100 %
  int wantServo = 0;                   // -90 to 90 degrees
  bool lost = true;
  float motor[MOTORS] = {};            // now, %
  int servo = 0;                       // now, degrees; stays where it is when the connection drops

  // dt = ms since the last call, age = ms since the last command from the PC
  void update(long dt, long age) {
    lost = age > LOST_MS;
    float s = SLEW * dt / 1000.0f;
    for (int i = 0; i < MOTORS; i++) {
      int w = lost ? 0 : want[i] > 100 ? 100 : want[i] < -100 ? -100 : want[i];
      motor[i] = motor[i] < w - s ? motor[i] + s : motor[i] > w + s ? motor[i] - s : w;
    }
    if (!lost) servo = wantServo > 90 ? 90 : wantServo < -90 ? -90 : wantServo;
  }
};
