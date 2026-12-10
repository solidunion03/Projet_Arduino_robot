#include <Servo.h>

Servo servo;
int theta = 90;

const int FIXED_PHI = 90;
const int STEP = 1;
const int MIN_ANGLE = 0;
const int MAX_ANGLE = 180;
const int PIN_SERVO = 9;
const int PIN_TRIG = 7;
const int PIN_ECHO = 6;

unsigned long lastMeasure = 0;

void setup() {
  Serial.begin(115200);
  servo.attach(PIN_SERVO);
  servo.write(theta);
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

void loop() {
  if (Serial.available() > 0) {
    char key = Serial.read();
    if (key == 'd' || key == 'q') {
      theta = constrain(theta + (key == 'd' ? STEP : -STEP), MIN_ANGLE, MAX_ANGLE);
      servo.write(theta);
    }
  }

  if (millis() - lastMeasure >= 200) {
    lastMeasure = millis();
    measureDistance();
  }
}
