import cv2
from perception.detector import ObjectDetector

detector = ObjectDetector()

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Camera not detected")
    exit()

print("Starting servo angle mapping test...")

while True:

    ret, frame = cap.read()

    if not ret:
        break

    detections, results = detector.track(frame)

    h, w = frame.shape[:2]

    frame_cx = w // 2
    frame_cy = h // 2

    cv2.circle(frame,(frame_cx,frame_cy),8,(0,0,255),-1)

    centers = []

    for d in detections:

        if d["class_id"] != 0:
            continue

        x1,y1,x2,y2 = map(int,d["bbox"])

        cx = int((x1+x2)/2)
        cy = int((y1+y2)/2)

        centers.append((cx,cy))

        cv2.rectangle(frame,(x1,y1),(x2,y2),(0,255,0),2)
        cv2.circle(frame,(cx,cy),6,(0,255,0),-1)

    if len(centers) > 0:

        avg_x = int(sum(c[0] for c in centers)/len(centers))
        avg_y = int(sum(c[1] for c in centers)/len(centers))

        cv2.circle(frame,(avg_x,avg_y),10,(0,255,255),-1)

        # error from center
        error_x = avg_x - frame_cx
        error_y = avg_y - frame_cy

        # normalize
        norm_x = error_x / (w/2)
        norm_y = error_y / (h/2)

        # map to servo limits
        pan_angle  = norm_x * 90
        tilt_angle = -norm_y * 45

        print(f"Pan: {pan_angle:.2f}  Tilt: {tilt_angle:.2f}")

        cv2.putText(
            frame,
            f"PAN {pan_angle:.1f}",
            (20,40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0,255,255),
            2
        )

        cv2.putText(
            frame,
            f"TILT {tilt_angle:.1f}",
            (20,80),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0,255,255),
            2
        )

    cv2.imshow("Servo Angle Mapping", frame)

    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()