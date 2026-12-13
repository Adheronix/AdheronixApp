// PCA9685/TB6612 shield. Compatible with the verified v3-labelled board.
// No movement on boot; DRIVE leases expire after 400 ms without renewal.
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_MotorShield.h>
Adafruit_MotorShield shield(0x60);
Adafruit_DCMotor* motors[4];
bool ready = false;
byte order[4] = {1, 2, 3, 4}; // logical left pair, then right pair
int polarity[4] = {1, 1, 1, 1};
int leftOutput = 0, rightOutput = 0;
unsigned long lastDrive = 0;
unsigned int lease = 400;
char line[96];
byte used = 0;
bool discardLine = false;

void stopAll() {
  if (ready) for (byte i = 0; i < 4; i++) {
    motors[i]->setSpeed(0); motors[i]->run(RELEASE);
  }
  leftOutput = rightOutput = 0;
}
void output(byte port, int value) {
  motors[port - 1]->setSpeed(0);
  motors[port - 1]->run(value > 0 ? FORWARD : value < 0 ? BACKWARD : RELEASE);
  motors[port - 1]->setSpeed(abs(value));
}
bool reachable() {
  Wire.beginTransmission(0x60);
  if (ready && Wire.endTransmission() == 0) return true;
  stopAll(); ready = false;
  Serial.println(F("ERR shield unavailable; disconnect motor battery")); return false;
}
void status() {
  Serial.print(ready ? F("SHIELD READY STATE ") : F("SHIELD MISSING STATE "));
  Serial.print(leftOutput); Serial.print(' '); Serial.println(rightOutput);
}
void processLine() {
  if (!strcmp(line, "STOP")) { stopAll(); Serial.println(F("OK stop")); return; }
  if (!strcmp(line, "PING")) { Serial.println(F("MEDIBOX_MOTOR_I2C_V1")); return; }
  if (!strcmp(line, "STATUS")) { status(); return; }
  char extra;
  int left, right;
  if (sscanf(line, "DRIVE %d %d %c", &left, &right, &extra) == 2 &&
      left >= -160 && left <= 160 && right >= -160 && right <= 160) {
    if (!reachable()) return;
    for (byte i = 0; i < 4; i++) output(order[i], (i < 2 ? left : right) * polarity[i]);
    leftOutput = left; rightOutput = right; lastDrive = millis(); lease = 400;
    Serial.println(F("OK drive")); return;
  }
  int p[4], s[4];
  if (sscanf(line, "MAP %d %d %d %d %d %d %d %d %c", &p[0], &p[1], &p[2], &p[3], &s[0], &s[1], &s[2], &s[3], &extra) == 8) {
    stopAll();
    byte seen = 0;
    for (byte i = 0; i < 4; i++) {
      if (p[i] < 1 || p[i] > 4 || (seen & (1 << p[i])) || (s[i] != 1 && s[i] != -1)) {
        Serial.println(F("ERR wheel map")); return;
      }
      seen |= (1 << p[i]);
    }
    for (byte i = 0; i < 4; i++) { order[i] = p[i]; polarity[i] = s[i]; }
    Serial.println(F("OK map")); return;
  }
  int port, speed, duration;
  if (sscanf(line, "PULSE %d %d %d %c", &port, &speed, &duration, &extra) == 3 &&
      port >= 1 && port <= 4 && speed >= -160 && speed <= 160 && speed != 0 && duration >= 50 && duration <= 500) {
    stopAll(); if (!reachable()) return;
    output(port, speed); leftOutput = speed; lastDrive = millis(); lease = duration;
    Serial.print(F("OK pulse M")); Serial.println(port); return;
  }
  stopAll(); Serial.println(F("ERR command"));
}
void setup() {
  Serial.begin(115200); Wire.begin();
#ifdef WIRE_HAS_TIMEOUT
  Wire.setWireTimeout(25000, true);
#endif
  ready = shield.begin();
  if (ready) { for (byte i = 0; i < 4; i++) motors[i] = shield.getMotor(i + 1); stopAll(); }
  Serial.println(F("MEDIBOX_MOTOR_I2C_V1")); status();
}
void loop() {
  if ((leftOutput || rightOutput) && millis() - lastDrive >= lease) { stopAll(); Serial.println(F("OK auto-stop")); }
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c == '\n') { if (!discardLine) { line[used] = 0; processLine(); } used = 0; discardLine = false; }
    else if (!discardLine && used < sizeof(line) - 1) line[used++] = c;
    else { stopAll(); used = 0; discardLine = true; }
  }
}
