#include <Adafruit_NeoPixel.h>

#define LED_PIN 5        // GPIO pin connected to LED data line
#define NUM_LEDS 8       // total LEDs

Adafruit_NeoPixel strip(NUM_LEDS, LED_PIN, NEO_GRB + NEO_KHZ800);

int currentLED = 0;

void setup() {
  strip.begin();
  strip.show(); 
}

void loop() {

  // Set all LEDs green
  for(int i = 0; i < NUM_LEDS; i++) {
    strip.setPixelColor(i, strip.Color(0, 255, 0));
  }

  // Set moving LED red
  strip.setPixelColor(currentLED, strip.Color(255, 0, 0));

  strip.show();

  delay(200);   // speed of rotation

  // Move to next LED
  currentLED++;

  if(currentLED >= NUM_LEDS) {
    currentLED = 0;
  }
}