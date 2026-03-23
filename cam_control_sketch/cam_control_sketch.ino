#include <ESP32Servo.h>
#include <Adafruit_NeoPixel.h>

// ===== PAN/TILT SERVOS =====
Servo panServo;
Servo tiltServo;

const int panPin = 18;
const int tiltPin = 19;

// ===== RADAR SERVO =====
Servo radarServo;
const int radarPin = 17;
int radarAngle = 0;
int radarDirection = 1;

// ===== ULTRASONIC SENSOR =====
const int trigPin = 26;
const int echoPin = 25;

// ===== LED SETTINGS =====
#define LED_PIN 5
#define NUM_LEDS 8
Adafruit_NeoPixel strip(NUM_LEDS, LED_PIN, NEO_GRB + NEO_KHZ800);

// ===== SERIAL BUFFER =====
String incoming = "";

// ===== TIMERS =====
unsigned long lastRadarUpdate = 0;
const int radarInterval = 40;

void setup() {

  Serial.begin(115200);

  // ===== FIX SERVO TIMERS =====
  ESP32PWM::allocateTimer(0);
  ESP32PWM::allocateTimer(1);
  ESP32PWM::allocateTimer(2);
  ESP32PWM::allocateTimer(3);

  // ===== SERVOS =====
  panServo.attach(panPin);
  tiltServo.attach(tiltPin);
  radarServo.attach(radarPin);

  panServo.write(90);
  tiltServo.write(90);
  radarServo.write(0);

  // ===== ULTRASONIC =====
  pinMode(trigPin, OUTPUT);
  pinMode(echoPin, INPUT);

  // ===== LED STRIP =====
  strip.begin();
  strip.setBrightness(80);
  strip.clear();
  strip.show();
}

long readDistance() {

  digitalWrite(trigPin, LOW);
  delayMicroseconds(3);

  digitalWrite(trigPin, HIGH);
  delayMicroseconds(10);
  digitalWrite(trigPin, LOW);

  long duration = pulseIn(echoPin, HIGH, 30000); // increased timeout

  long distance = duration * 0.034 / 2;

  return distance;
}

void handleSerial(String cmd){

  cmd.trim();

  // ===== SERVO CONTROL =====
  if(cmd.startsWith("S")){

    float pan, tilt;

    int first = cmd.indexOf(',');
    int second = cmd.indexOf(',', first+1);

    pan = cmd.substring(first+1,second).toFloat();
    tilt = cmd.substring(second+1).toFloat();

    int panServoAngle = constrain((int)(90 + pan),0,180);
    int tiltServoAngle = constrain((int)(90 + tilt),0,180);

    panServo.write(panServoAngle);
    tiltServo.write(tiltServoAngle);
  }

  // ===== LED CONTROL =====
  else if(cmd.startsWith("L")){

    if(cmd == "LC"){
      strip.clear();
      strip.show();
      return;
    }

    int p1 = cmd.indexOf(',');
    int p2 = cmd.indexOf(',',p1+1);
    int p3 = cmd.indexOf(',',p2+1);
    int p4 = cmd.indexOf(',',p3+1);

    int index = cmd.substring(p1+1,p2).toInt();
    int r = cmd.substring(p2+1,p3).toInt();
    int g = cmd.substring(p3+1,p4).toInt();
    int b = cmd.substring(p4+1).toInt();

    if(index >=0 && index < NUM_LEDS){
      strip.setPixelColor(index,strip.Color(r,g,b));
      strip.show();
    }
  }
}

void loop() {

  // ===== NON-BLOCKING SERIAL READ =====
  while(Serial.available()){

    char c = Serial.read();

    if(c == '\n'){
      handleSerial(incoming);
      incoming = "";
    }
    else{
      incoming += c;
    }
  }

  // ===== RADAR SWEEP =====
  unsigned long now = millis();

  if(now - lastRadarUpdate > radarInterval){

    lastRadarUpdate = now;

    radarAngle += radarDirection;

    // clamp angles safely
    if(radarAngle >= 180){
      radarAngle = 180;
      radarDirection = -1;
    }

    if(radarAngle <= 0){
      radarAngle = 0;
      radarDirection = 1;
    }

    radarServo.write(radarAngle);

    long distance = readDistance();

    // send radar data to python
    Serial.print("R,");
    Serial.print(radarAngle);
    Serial.print(",");
    Serial.println(distance);
  }
}