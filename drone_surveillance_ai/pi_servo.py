import cv2
import serial
import time
import imagezmq
from perception.detector import ObjectDetector

# ===== SERIAL CONNECTION =====
ser = serial.Serial("COM3", 115200, timeout=1)
time.sleep(2)

# ===== REMOTE CAMERA SETUP =====
imageHub = imagezmq.ImageHub()

detector = ObjectDetector()

print("Starting stabilized servo tracking...")

# ===== CONTROL PARAMETERS =====
DEADZONE_X = 0.15     # tolerance (15% of frame width)
DEADZONE_Y = 0.15

KP_PAN = 35           # proportional gain
KP_TILT = 25

MAX_STEP = 6          # max angle change per frame

pan_angle = 0
tilt_angle = 0

while True:

    # Receive frame from Pi
    name, frame = imageHub.recv_image()
    imageHub.send_reply(b'OK')  # confirm receipt
    
    if frame is None:
        print("No frame received")
        continue
    
    # Convert to BGR if needed
    if frame.shape[2] == 4:
        frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
    
    detections, results = detector.track(frame)

    h, w = frame.shape[:2]

    frame_cx = w // 2
    frame_cy = h // 2

    cv2.circle(frame,(frame_cx,frame_cy),8,(0,0,255),-1)

    centers = []

    for d in detections:
        if d["class_id"] != 0:
            continue

        x1, y1, x2, y2 = map(int, d["bbox"])

        cx = int((x1 + x2) / 2)
        cy = int((y1 + y2) / 2)

        centers.append((cx, cy))

        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.circle(frame, (cx, cy), 6, (0, 255, 0), -1)

    if len(centers) > 0:

        avg_x = int(sum(c[0] for c in centers) / len(centers))
        avg_y = int(sum(c[1] for c in centers) / len(centers))

        cv2.circle(frame, (avg_x, avg_y), 10, (0, 255, 255), -1)

        error_x = (avg_x - frame_cx) / (w / 2)
        error_y = (avg_y - frame_cy) / (h / 2)

        # ===== DEADZONE =====
        if abs(error_x) < DEADZONE_X:
            error_x = 0
        if abs(error_y) < DEADZONE_Y:
            error_y = 0

        # ===== PROPORTIONAL CONTROL =====
        pan_step = -KP_PAN * error_x
        tilt_step = KP_TILT * error_y

        # ===== SPEED LIMITING =====
        pan_step = max(min(pan_step, MAX_STEP), -MAX_STEP)
        tilt_step = max(min(tilt_step, MAX_STEP), -MAX_STEP)

        pan_angle += pan_step
        tilt_angle += tilt_step

        # Clamp to servo limits
        pan_angle = max(min(pan_angle, 90), -90)
        tilt_angle = max(min(tilt_angle, 45), -45)

        print(f"Pan: {pan_angle:.2f}  Tilt: {tilt_angle:.2f}")

        message = f"{pan_angle:.2f},{tilt_angle:.2f}\n"
        ser.write(message.encode())

        cv2.putText(frame, f"PAN {pan_angle:.1f}", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
        cv2.putText(frame, f"TILT {tilt_angle:.1f}", (20, 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

    cv2.imshow("Servo Tracking", frame)

    if cv2.waitKey(1) & 0xFF == 27:
        break

ser.close()
cv2.destroyAllWindows()