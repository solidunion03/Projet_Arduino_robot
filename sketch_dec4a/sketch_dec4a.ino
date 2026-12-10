#include <Servo.h>

Servo servo9;
Servo servo8;

int angle9 = 90;
int angle8 = 90;

const int STEP = 1;
const int MIN_ANGLE = 0;
const int MAX_ANGLE = 360;

const int PIN_TRIG = 7;
const int PIN_ECHO = 6;

unsigned long lastMeasure = 0;

void setup() {
  Serial.begin(115200);
  servo9.attach(9);
  servo8.attach(8);
  servo9.write(angle9);
  servo8.write(angle8);
  pinMode(PIN_TRIG, OUTPUT);
  pinMode(PIN_ECHO, INPUT);
}

void measureDistance() {
  digitalWrite(PIN_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);

  long duration = pulseIn(PIN_ECHO, HIGH, 25000);

  if (duration > 0) {                 // sans écho, on n'envoie rien
    float distance = duration * 0.0343 / 2;
    Serial.print(distance);
    Serial.print(',');
    Serial.print(angle9);             // theta
    Serial.print(',');
    Serial.println(angle8);           // phi
  }
}

void loop() {
  if (Serial.available() > 0) {
    char key = Serial.read();
    if (key == 'd') angle9 += STEP;
    if (key == 'q') angle9 -= STEP;
    if (key == 'z') angle8 += STEP;
    if (key == 's') angle8 -= STEP;
    angle9 = constrain(angle9, MIN_ANGLE, MAX_ANGLE);
    angle8 = constrain(angle8, MIN_ANGLE, MAX_ANGLE);
    servo9.write(angle9);
    servo8.write(angle8);
  }

  if (millis() - lastMeasure >= 200) {   // 5 measures per second
    lastMeasure = millis();
    measureDistance();
  }
}