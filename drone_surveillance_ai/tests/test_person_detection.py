import cv2
from perception.detector import ObjectDetector

detector = ObjectDetector()

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Camera not detected")
    exit()

print("Starting average target test...")

while True:

    ret, frame = cap.read()

    if not ret:
        break

    detections, results = detector.track(frame)

    h, w = frame.shape[:2]

    # frame center
    cv2.circle(frame, (w//2, h//2), 8, (0,0,255), -1)

    centers = []

    for d in detections:

        if d["class_id"] != 0:
            continue

        x1, y1, x2, y2 = map(int, d["bbox"])

        cx = int((x1 + x2) / 2)
        cy = int((y1 + y2) / 2)

        centers.append((cx,cy))

        # draw bounding box
        cv2.rectangle(frame,(x1,y1),(x2,y2),(0,255,0),2)

        # draw individual center
        cv2.circle(frame,(cx,cy),6,(0,255,0),-1)

    # compute average target
    if len(centers) > 0:

        avg_x = int(sum(c[0] for c in centers) / len(centers))
        avg_y = int(sum(c[1] for c in centers) / len(centers))

        print(f"Average target: ({avg_x}, {avg_y})")

        # draw target point
        cv2.circle(frame,(avg_x,avg_y),10,(0,255,255),-1)

        cv2.putText(
            frame,
            "TARGET",
            (avg_x+10, avg_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0,255,255),
            2
        )

    cv2.imshow("Average Target Test", frame)

    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()