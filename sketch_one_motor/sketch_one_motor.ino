#include <Servo.h>

Servo servo;

const int FIXED_PHI = 90;
const int STEP = 1;
const int MIN_ANGLE = 0;
const int MAX_ANGLE = 360;
// Set these to the measured 0° and 360° pulse widths of the positional servo.
const int MIN_PULSE_US = 544;
const int MAX_PULSE_US = 2400;
const int PIN_SERVO = 9;
const int PIN_TRIG = 11;
const int PIN_ECHO = 10;
const unsigned long MEASURE_INTERVAL_MS = 200;
const int SCAN_SWEEPS = 2;

int theta = 180;
unsigned long lastMeasure = 0;
int sweepsRemaining = 0;
int scanStep = STEP;
bool movingToStart = false;

void setAngle(int angle) {
  theta = constrain(angle, MIN_ANGLE, MAX_ANGLE);
  servo.writeMicroseconds(map(theta, MIN_ANGLE, MAX_ANGLE, MIN_PULSE_US, MAX_PULSE_US));
}

void setup() {
  Serial.begin(115200);
  servo.attach(PIN_SERVO, MIN_PULSE_US, MAX_PULSE_US);
  setAngle(theta);
  pinMode(PIN_TRIG, OUTPUT);
  pinMode(PIN_ECHO, INPUT);
}

void measureDistance() {
  digitalWrite(PIN_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);

  unsigned long duration = pulseIn(PIN_ECHO, HIGH, 25000);
  if (duration > 0) {
    float distance = duration * 0.0343 / 2;
    Serial.print(distance);
    Serial.print(',');
    Serial.print(theta);
    Serial.print(',');
    Serial.println(FIXED_PHI);
  }
}

void advanceScan() {
  if (theta == MAX_ANGLE) {
    scanStep = -STEP;
  } else if (theta == MIN_ANGLE && scanStep < 0) {
    --sweepsRemaining;
    if (sweepsRemaining == 0) {
      Serial.println("SCAN_DONE");
      return;
    }
    scanStep = STEP;
  }
  setAngle(theta + scanStep);
}

void loop() {
  if (Serial.available() > 0) {
    char key = Serial.read();
    if (key == 'x') {
      sweepsRemaining = 0;
    } else if (sweepsRemaining == 0) {
      if (key == 'a') {
        sweepsRemaining = SCAN_SWEEPS;
        movingToStart = true;
        scanStep = STEP;
        lastMeasure = millis();
        Serial.println("SCAN_STARTED");
      } else if (key == 'd' || key == 'q') {
        setAngle(theta + (key == 'd' ? STEP : -STEP));
      }
    }
  }

  if (millis() - lastMeasure >= MEASURE_INTERVAL_MS) {
    lastMeasure = millis();
    if (sweepsRemaining > 0 && movingToStart) {
      if (theta > MIN_ANGLE) {
        setAngle(theta - STEP);
        return;
      }
      movingToStart = false;
    }

    measureDistance();
    if (sweepsRemaining > 0) {
      advanceScan();
    }
  }
}
