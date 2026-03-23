import cv2
import time
import torch
import numpy as np
import serial
import threading
import pygame
import math
import sys

from perception.detector import ObjectDetector
from perception.action_model import ActionClassifier
from torchvision import transforms

from reasoning.rule_engine import RuleEngine
from behavior.decision_manager import DecisionManager
from simulator.simulator import DroneSimulator2D
from drone_logs.logger import IntelligentLogger


# ============================
# ESP32 SERIAL CONFIG
# ============================
ESP_PORT = "COM3"
ESP_BAUD = 115200

try:
    esp = serial.Serial(ESP_PORT, ESP_BAUD, timeout=1)
    print("Connected to ESP32")
except:
    esp = None
    print("ESP32 not connected")

serial_lock = threading.Lock()


# ============================
# SERVO TRACKING PARAMETERS
# ============================
PAN_GAIN = 0.08
TILT_GAIN = 0.08

pan_angle = 0
tilt_angle = 0

last_detection_time = time.time()
RESET_TIMEOUT = 5


# ============================
# SEND SERVO
# ============================
def send_servo(pan, tilt):

    global esp

    if esp is None:
        return

    cmd = f"S,{pan},{tilt}\n"

    with serial_lock:
        esp.write(cmd.encode())


# ============================
# RADAR SYSTEM THREAD
# ============================
def radar_loop():

    if esp is None:
        return

    pygame.init()

    WIDTH = 800
    HEIGHT = 600

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("ESP32 Radar System")

    CENTER_X = WIDTH // 2
    CENTER_Y = HEIGHT - 50

    MAX_DISTANCE = 200

    clock = pygame.time.Clock()

    points = []
    current_angle = 0

    def draw_radar():

        screen.fill((0,0,0))

        for r in range(100,500,100):
            pygame.draw.arc(screen,(0,100,0),
                            (CENTER_X-r, CENTER_Y-r, r*2, r*2),
                            math.radians(0),
                            math.radians(180),1)

        for angle in range(0,181,30):

            rad = math.radians(angle)

            x = CENTER_X + 500*math.cos(rad)
            y = CENTER_Y - 500*math.sin(rad)

            pygame.draw.line(screen,(0,100,0),
                             (CENTER_X,CENTER_Y),(x,y),1)

    def draw_points():

        for angle,dist in points:

            if dist <= 0 or dist > MAX_DISTANCE:
                continue

            r = (dist/MAX_DISTANCE)*400

            rad = math.radians(angle)

            x = CENTER_X + r*math.cos(rad)
            y = CENTER_Y - r*math.sin(rad)

            pygame.draw.circle(screen,(255,0,0),(int(x),int(y)),5)

    def draw_sweep(angle):

        rad = math.radians(angle)

        x = CENTER_X + 450*math.cos(rad)
        y = CENTER_Y - 450*math.sin(rad)

        pygame.draw.line(screen,(0,255,0),
                         (CENTER_X,CENTER_Y),
                         (x,y),3)

    def alert_led():

        for i in range(8):
            cmd = f"L,{i},255,0,0\n"

            with serial_lock:
                esp.write(cmd.encode())

    def safe_led():

        for i in range(8):
            cmd = f"L,{i},0,255,0\n"

            with serial_lock:
                esp.write(cmd.encode())

    def clear_led():

        with serial_lock:
            esp.write(b"LC\n")

    while True:

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return

        if esp.in_waiting:

            try:
                with serial_lock:
                    line = esp.readline().decode().strip()
            except:
                line = ""

            if line.startswith("R"):

                try:

                    _,angle,distance = line.split(",")

                    angle = int(angle)
                    distance = int(distance)

                    current_angle = angle

                    points.append((angle,distance))

                    if len(points) > 200:
                        points.pop(0)

                    if 0 < distance < 40:
                        alert_led()
                    else:
                        safe_led()

                except:
                    pass

        draw_radar()
        draw_points()
        draw_sweep(current_angle)

        pygame.display.update()
        clock.tick(60)


# ---------------------------
# Perception Pipeline
# ---------------------------
class PerceptionPipeline:

    def __init__(self, device="cuda"):

        self.device = device

        self.detector = ObjectDetector("yolov8m.pt")

        self.model = ActionClassifier(num_classes=4).to(self.device).eval().half()

        self.transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485,0.456,0.406],
                                 std=[0.229,0.224,0.225])
        ])

        self.class_map = {
            0:"standing",
            1:"walking",
            2:"talking",
            3:"fighting"
        }

    def predict_actions(self, frame, detections):

        crops=[]
        valid_dets=[]

        for det in detections:

            x1,y1,x2,y2=map(int,det["bbox"])
            crop=frame[y1:y2,x1:x2]

            if crop.size==0:
                continue

            crops.append(self.transform(crop))
            valid_dets.append(det)

        if not crops:
            return detections

        batch=torch.stack(crops).to(self.device).half()

        with torch.no_grad():
            preds=self.model(batch)
            action_idxs=preds.argmax(dim=1).cpu().tolist()

        for det,idx in zip(valid_dets,action_idxs):
            det["action"]=self.class_map.get(idx,"unknown")

        for det in detections:
            if "action" not in det:
                det["action"]="unknown"

        return detections


# ============================
# CAMERA TRACKING
# ============================
def compute_tracking(detections, frame_w, frame_h):

    global pan_angle,tilt_angle,last_detection_time

    current_time=time.time()

    if len(detections)==0:

        if current_time-last_detection_time>RESET_TIMEOUT:

            pan_angle=0
            tilt_angle=0

            send_servo(0,0)

        return

    last_detection_time=current_time

    centers_x=[]
    centers_y=[]

    for det in detections:

        x1,y1,x2,y2=det["bbox"]

        cx=(x1+x2)/2
        cy=(y1+y2)/2

        centers_x.append(cx)
        centers_y.append(cy)

    avg_x=np.mean(centers_x)
    avg_y=np.mean(centers_y)

    frame_cx=frame_w/2
    frame_cy=frame_h/2

    error_x=avg_x-frame_cx
    error_y=avg_y-frame_cy

    norm_x=error_x/frame_w
    norm_y=error_y/frame_h

    pan_angle+=norm_x*60*PAN_GAIN
    tilt_angle-=norm_y*60*TILT_GAIN

    pan_angle=max(-60,min(60,pan_angle))
    tilt_angle=max(-45,min(45,tilt_angle))

    send_servo(int(pan_angle),int(tilt_angle))


# ============================
# MAIN
# ============================
def main():

    radar_thread = threading.Thread(target=radar_loop, daemon=True)
    radar_thread.start()

    cap=cv2.VideoCapture(0,cv2.CAP_DSHOW)

    pipeline=PerceptionPipeline(device="cuda")

    rule_engine=RuleEngine()
    decision_manager=DecisionManager()

    simulator=DroneSimulator2D(width=640,height=480)

    logger=IntelligentLogger()

    prev_time=0

    while True:

        ret,frame=cap.read()

        if not ret:
            break

        frame=cv2.resize(frame,(640,480))

        frame_h,frame_w=frame.shape[:2]

        detections,results=pipeline.detector.track(frame)

        detections=pipeline.predict_actions(frame,detections)

        annotated_frame=results.plot()

        compute_tracking(detections,frame_w,frame_h)

        for det in detections:

            x1,y1,x2,y2=map(int,det["bbox"])

            label=f"ID {det['track_id']} {det['action']}"

            cv2.putText(
                annotated_frame,label,(x1,y1-10),
                cv2.FONT_HERSHEY_SIMPLEX,0.5,(0,255,0),1
            )

        scene_state=rule_engine.build_scene_state(detections)

        decision=decision_manager.select_behavior(scene_state)

        simulator.set_command("MOVE_FORWARD")
        simulator.update()

        sim_canvas=simulator.render()

        curr_time=time.time()
        fps=1/(curr_time-prev_time) if prev_time else 0
        prev_time=curr_time

        cv2.putText(
            annotated_frame,f"FPS: {fps:.2f}",
            (10,100),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,(0,255,0),2
        )

        combined=np.hstack((annotated_frame,sim_canvas))

        cv2.imshow("Drone Detection + Simulation",combined)

        if cv2.waitKey(1)&0xFF==ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__=="__main__":
    main()