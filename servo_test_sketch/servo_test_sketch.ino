#include <ESP32Servo.h>

Servo servo1;
Servo servo2;

int servoPin1 = 18;
int servoPin2 = 19;

void setup() {
  servo1.attach(servoPin1);
  servo2.attach(servoPin2);

  // Move both servos to center
  servo1.write(90);
  servo2.write(90);
  delay(2000);
}

void loop() {

  // Move both left
  for (int pos = 90; pos >= 0; pos--) {
    servo1.write(pos);
    servo2.write(pos);
    delay(15);
  }

  delay(500);

  // Move both right
  for (int pos = 0; pos <= 180; pos++) {
    servo1.write(pos);
    servo2.write(pos);
    delay(15);
  }

  delay(500);

  // Return to center
  for (int pos = 180; pos >= 90; pos--) {
    servo1.write(pos);
    servo2.write(pos);
    delay(15);
  }

  delay(2000);
}