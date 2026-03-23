#include <Arduino.h>

// ================= SERVO CONFIG =================
#define PAN_SERVO_PIN 18
#define TILT_SERVO_PIN 19

#define SERVO_FREQ 50        // 50 Hz
#define PWM_RES 16           // 16-bit resolution

#define PAN_CENTER 1500      // µs
#define TILT_CENTER 1500     // µs

#define PAN_MAX_SPEED 400    // µs offset
#define TILT_MAX_SPEED 300   // µs offset

// ================= HELPERS =================
uint32_t usToDuty(int us) {
  // Map 1000–2000 µs to 16-bit duty (65535 max)
  return map(us, 1000, 2000, 3277, 6553); // 3277 ≈ 1000/20000*65535
}

void moveServoPin(int pin, int pulse) {
  pulse = constrain(pulse, 1100, 1900); // Avoid overdriving servo
  ledcWrite(pin, usToDuty(pulse));
}

// Current servo positions (µs)
int panPulse = PAN_CENTER;
int tiltPulse = TILT_CENTER;

void setup() {
  Serial.begin(115200);

  // Attach PWM channels directly to pins (simpler style like first sketch)
  ledcAttach(PAN_SERVO_PIN, SERVO_FREQ, PWM_RES);
  ledcAttach(TILT_SERVO_PIN, SERVO_FREQ, PWM_RES);

  // Center servos at startup
  moveServoPin(PAN_SERVO_PIN, PAN_CENTER);
  moveServoPin(TILT_SERVO_PIN, TILT_CENTER);

  Serial.println("360° Servo controller ready");
}

void loop() {
  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();

    int pIndex = cmd.indexOf("P:");
    int tIndex = cmd.indexOf("T:");

    if (pIndex >= 0 && tIndex >= 0) {

      // Read speed inputs -100..+100
      int panSpeed = cmd.substring(pIndex + 2, cmd.indexOf(",", pIndex)).toInt();
      int tiltSpeed = cmd.substring(tIndex + 2).toInt();

      // Convert speed to pulse width
      panPulse  = PAN_CENTER + (panSpeed * PAN_MAX_SPEED / 100);
      tiltPulse = TILT_CENTER + (tiltSpeed * TILT_MAX_SPEED / 100);

      // Write to servos
      moveServoPin(PAN_SERVO_PIN, panPulse);
      moveServoPin(TILT_SERVO_PIN, tiltPulse);

      // Print debug info
      Serial.print("PAN Speed: "); Serial.print(panSpeed);
      Serial.print(" -> Pulse: "); Serial.print(panPulse);
      Serial.print(" | TILT Speed: "); Serial.print(tiltSpeed);
      Serial.print(" -> Pulse: "); Serial.println(tiltPulse);
    }
  }
}