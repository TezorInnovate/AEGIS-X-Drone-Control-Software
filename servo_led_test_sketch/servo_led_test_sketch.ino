#include <ESP32Servo.h>
#include <Adafruit_NeoPixel.h>

// ===== SERVO SETTINGS =====
Servo servo1;
Servo servo2;

int servoPin1 = 18;
int servoPin2 = 19;

int servoPos = 90;
int direction = -1;
unsigned long lastServoUpdate = 0;
int servoInterval = 15;   // speed of servo movement

// ===== LED SETTINGS =====
#define LED_PIN 5
#define NUM_LEDS 8

Adafruit_NeoPixel strip(NUM_LEDS, LED_PIN, NEO_GRB + NEO_KHZ800);

int currentLED = 0;
unsigned long lastLEDUpdate = 0;
int ledInterval = 200;

void setup() {

  // Servo setup
  servo1.attach(servoPin1);
  servo2.attach(servoPin2);

  servo1.write(90);
  servo2.write(90);

  // LED setup
  strip.begin();
  strip.show();

  delay(2000); // allow servos to center
}

void loop() {

  unsigned long currentMillis = millis();

  // ===== SERVO CONTROL =====
  if (currentMillis - lastServoUpdate >= servoInterval) {

    lastServoUpdate = currentMillis;

    servoPos += direction;

    if (servoPos <= 0) {
      direction = 1;
    }

    if (servoPos >= 180) {
      direction = -1;
    }

    servo1.write(servoPos);
    servo2.write(servoPos);
  }


  // ===== LED CONTROL =====
  if (currentMillis - lastLEDUpdate >= ledInterval) {

    lastLEDUpdate = currentMillis;

    // Set all LEDs green
    for (int i = 0; i < NUM_LEDS; i++) {
      strip.setPixelColor(i, strip.Color(0, 255, 0));
    }

    // Moving red LED
    strip.setPixelColor(currentLED, strip.Color(255, 0, 0));

    strip.show();

    currentLED++;

    if (currentLED >= NUM_LEDS) {
      currentLED = 0;
    }
  }
}