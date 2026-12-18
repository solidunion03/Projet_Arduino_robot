// Groupe L7 | Scanner à ultrasons avec deux servomoteurs de position.
// Q/D font tourner le support (theta). S/Z inclinent le capteur (phi).
// Les angles transmis sont les consignes, en degrés, sans retour de position.
#include <Servo.h>

Servo rotation, inclinaison;
const int PIN_THETA = 9;
const int PIN_PHI = 8;
const int PIN_TRIG = 7;
const int PIN_ECHO = 6;

// Réduire ces limites si le support atteint une butée avant la fin de course.
const int MIN_ANGLE = 0;
const int MAX_ANGLE = 180;  // Plage de Servo.write() en degrés.
const int STEP = 1;
const unsigned long MEASURE_INTERVAL_MS = 200;
int theta = 90;
int phi = 90;  // Pour le calcul des points, 90° correspond à l'horizontale.
unsigned long lastMeasure = 0;

void setup() {
  Serial.begin(115200);
  pinMode(PIN_TRIG, OUTPUT);
  pinMode(PIN_ECHO, INPUT);
  rotation.attach(PIN_THETA);
  inclinaison.attach(PIN_PHI);
  rotation.write(theta);
  inclinaison.write(phi);
}

void moveServo(char key) {
  switch (key) {
    case 'q': theta -= STEP; break;
    case 'd': theta += STEP; break;
    case 's': phi -= STEP; break;
    case 'z': phi += STEP; break;
    default: return;
  }
  // Appliquer les limites avant la commande et avant l'envoi des angles au PC.
  theta = constrain(theta, MIN_ANGLE, MAX_ANGLE);
  phi = constrain(phi, MIN_ANGLE, MAX_ANGLE);
  rotation.write(theta);
  inclinaison.write(phi);
}

void measureDistance() {
  // Une impulsion de 10 microsecondes sur TRIG déclenche la mesure.
  digitalWrite(PIN_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);

  // ECHO donne la durée de l'aller-retour. Ignorer les échos absents.
  unsigned long duration = pulseIn(PIN_ECHO, HIGH, 25000UL);
  if (duration == 0) return;
  float distance = duration * 0.0343f / 2.0f;  // cm, à environ 343 m/s

  // Une ligne par point, dans le même ordre que le fichier CSV de control.py.
  Serial.print(distance);
  Serial.print(',');
  Serial.print(theta);
  Serial.print(',');
  Serial.println(phi);
}

void loop() {
  if (Serial.available() > 0) moveServo(Serial.read());

  // Laisser la commande clavier active entre deux acquisitions.
  if (millis() - lastMeasure >= MEASURE_INTERVAL_MS) {
    lastMeasure = millis();
    measureDistance();
  }
}
