// USB-only bench controller for the photographed PCA9685/TB6612 motor shield.
// Never starts a motor on boot. Every PULSE runs one output for at most 500 ms.
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_MotorShield.h>

Adafruit_MotorShield shield(0x60);
Adafruit_DCMotor* motors[4];
bool ready = false;
byte activeMotor = 0;
int activeSpeed = 0;
unsigned long pulseStarted = 0;
unsigned int pulseDuration = 0;
char line[48];
byte used = 0;
bool discardLine = false;

void stopAll() {
  if (ready) {
    for (byte i = 0; i < 4; i++) {
      motors[i]->setSpeed(0);
      motors[i]->run(RELEASE);
    }
  }
  activeMotor = 0;
  activeSpeed = 0;
  pulseDuration = 0;
}

void status() {
  Serial.print(F("SHIELD "));
  Serial.print(ready ? F("READY") : F("MISSING"));
  Serial.print(F(" ADDRESS 0x60 MOTOR "));
  Serial.print(activeMotor);
  Serial.print(F(" SPEED "));
  Serial.println(activeSpeed);
}

void processLine() {
  if (!strcmp(line, "STOP")) {
    stopAll(); Serial.println(F("OK stop")); return;
  }
  if (!strcmp(line, "PING")) {
    Serial.println(F("MEDIBOX_I2C_WHEEL_BENCH_V1")); return;
  }
  if (!strcmp(line, "STATUS")) { status(); return; }
  if (!strcmp(line, "SCAN")) {
    stopAll();
    for (byte address = 1; address < 127; address++) {
      Wire.beginTransmission(address);
      if (Wire.endTransmission() == 0) {
        Serial.print(F("I2C 0x")); Serial.println(address, HEX);
      }
    }
    Serial.println(F("SCAN done")); return;
  }
  int motor, speed, duration;
  char extra;
  if (sscanf(line, "PULSE %d %d %d %c", &motor, &speed, &duration, &extra) != 3 ||
      motor < 1 || motor > 4 || speed < -160 || speed > 160 || speed == 0 ||
      duration < 50 || duration > 500) {
    stopAll(); Serial.println(F("ERR use PULSE motor(1-4) speed(-160..160) milliseconds(50-500)")); return;
  }
  stopAll();
  if (!ready) { Serial.println(F("ERR shield missing at 0x60")); return; }
  Wire.beginTransmission(0x60);
  if (Wire.endTransmission() != 0) {
    ready = false; Serial.println(F("ERR shield lost; disconnect motor battery")); return;
  }
  motors[motor - 1]->run(speed > 0 ? FORWARD : BACKWARD);
  motors[motor - 1]->setSpeed(abs(speed));
  activeMotor = motor;
  activeSpeed = speed;
  pulseDuration = duration;
  pulseStarted = millis();
  Serial.print(F("OK pulse M")); Serial.println(motor);
}

void setup() {
  Serial.begin(115200);
  Wire.begin();
#ifdef WIRE_HAS_TIMEOUT
  Wire.setWireTimeout(25000, true);
#endif
  ready = shield.begin();
  if (ready) {
    for (byte i = 0; i < 4; i++) motors[i] = shield.getMotor(i + 1);
    stopAll();
  }
  Serial.println(F("MEDIBOX_I2C_WHEEL_BENCH_V1"));
  status();
}

void loop() {
  if (activeMotor && millis() - pulseStarted >= pulseDuration) {
    stopAll(); Serial.println(F("OK auto-stop"));
  }
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      if (!discardLine) { line[used] = 0; processLine(); }
      used = 0; discardLine = false;
    } else if (!discardLine && used < sizeof(line) - 1) {
      line[used++] = c;
    } else {
      stopAll(); used = 0; discardLine = true;
    }
  }
}
