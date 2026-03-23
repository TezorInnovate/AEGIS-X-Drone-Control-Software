import cv2
import time
import torch
import numpy as np
import serial
import pygame
import math
import sys
import threading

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

# ============================
# Servo & LED Control
# ============================
def send_servo(pan, tilt):
    if esp is None: return
    cmd = f"S,{pan},{tilt}\n"
    esp.write(cmd.encode())

def alert_led():
    if esp is None: return
    for i in range(8):
        cmd = f"L,{i},255,0,0\n"
        esp.write(cmd.encode())

def clear_led():
    if esp is None: return
    esp.write(b"LC\n")

# ============================
# PID CONTROLLER
# ============================
class PID:
    def __init__(self, kp, ki, kd):
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.prev_error = 0
        self.integral = 0

    def update(self, error):
        self.integral += error
        derivative = error - self.prev_error
        output = self.kp*error + self.ki*self.integral + self.kd*derivative
        self.prev_error = error
        return output

pan_pid = PID(0.6, 0.02, 0.15)
tilt_pid = PID(0.6, 0.02, 0.15)
pan_angle = 0
tilt_angle = 0

# ============================
# KALMAN FILTER
# ============================
kalman = cv2.KalmanFilter(4,2)
kalman.measurementMatrix = np.array([[1,0,0,0],[0,1,0,0]], np.float32)
kalman.transitionMatrix = np.array([[1,0,1,0],[0,1,0,1],[0,0,1,0],[0,0,0,1]], np.float32)
kalman.processNoiseCov = np.eye(4,dtype=np.float32)*0.03

# ============================
# RADAR (PYGAME)
# ============================
pygame.init()
RADAR_WIDTH = 400
RADAR_HEIGHT = 300
radar_screen = pygame.display.set_mode((RADAR_WIDTH, RADAR_HEIGHT))
pygame.display.set_caption("ESP32 Radar System")
CENTER_X = RADAR_WIDTH // 2
CENTER_Y = RADAR_HEIGHT - 20
MAX_DISTANCE = 200
radar_points = []
current_angle = 0
radar_clock = pygame.time.Clock()

def draw_radar():
    radar_screen.fill((0,0,0))
    # arcs
    for r in range(50, RADAR_HEIGHT, 50):
        pygame.draw.arc(radar_screen, (0,100,0),
                        (CENTER_X-r, CENTER_Y-r, r*2, r*2),
                        math.radians(0), math.radians(180), 1)
    # angle lines
    for angle in range(0,181,30):
        rad = math.radians(angle)
        x = CENTER_X + RADAR_HEIGHT*math.cos(rad)
        y = CENTER_Y - RADAR_HEIGHT*math.sin(rad)
        pygame.draw.line(radar_screen,(0,100,0),(CENTER_X,CENTER_Y),(x,y),1)

def draw_points():
    for angle, dist in radar_points:
        if dist <= 0 or dist > MAX_DISTANCE: continue
        r = (dist/MAX_DISTANCE)*(RADAR_HEIGHT-20)
        rad = math.radians(angle)
        x = CENTER_X + r*math.cos(rad)
        y = CENTER_Y - r*math.sin(rad)
        pygame.draw.circle(radar_screen,(255,0,0),(int(x),int(y)),5)

def draw_sweep(angle):
    rad = math.radians(angle)
    x = CENTER_X + (RADAR_HEIGHT-20)*math.cos(rad)
    y = CENTER_Y - (RADAR_HEIGHT-20)*math.sin(rad)
    pygame.draw.line(radar_screen,(0,255,0),(CENTER_X,CENTER_Y),(x,y),2)

def radar_serial_listener():
    global current_angle
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
        if esp and esp.in_waiting:
            line = esp.readline().decode().strip()
            if line.startswith("R"):
                try:
                    _, angle, dist = line.split(",")
                    angle = int(angle)
                    dist = int(dist)
                    current_angle = angle
                    radar_points.append((angle, dist))
                    if len(radar_points) > 200:
                        radar_points.pop(0)
                    if 0 < dist < 40:
                        alert_led()
                    else:
                        clear_led()
                except:
                    pass
        draw_radar()
        draw_points()
        draw_sweep(current_angle)
        pygame.display.update()
        radar_clock.tick(60)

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
            transforms.Resize((224,224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485,0.456,0.406], std=[0.229,0.224,0.225])
        ])
        self.class_map = {0:"standing", 1:"walking", 2:"talking", 3:"fighting"}

    def predict_actions(self, frame, detections):
        crops=[]
        valid_dets=[]
        for det in detections:
            x1,y1,x2,y2 = map(int,det["bbox"])
            crop = frame[y1:y2,x1:x2]
            if crop.size==0: continue
            crops.append(self.transform(crop))
            valid_dets.append(det)
        if not crops: return detections
        batch = torch.stack(crops).to(self.device).half()
        with torch.no_grad():
            preds = self.model(batch)
            action_idxs = preds.argmax(dim=1).cpu().tolist()
        for det,idx in zip(valid_dets, action_idxs):
            det["action"] = self.class_map.get(idx,"unknown")
        for det in detections:
            if "action" not in det:
                det["action"]="unknown"
        return detections

# ============================
# SMOOTH PERSON TRACKING
# ============================
def compute_tracking(detections, frame_w, frame_h):
    global pan_angle, tilt_angle
    persons=[]
    for det in detections:
        if det.get("class_id",-1)==0 and det.get("confidence",0)>0.5:
            persons.append(det)
    if len(persons)==0: return
    centers_x=[]
    centers_y=[]
    for det in persons:
        x1,y1,x2,y2 = det["bbox"]
        cx = (x1+x2)/2
        cy = (y1+y2)/2
        centers_x.append(cx)
        centers_y.append(cy)
    avg_x = np.mean(centers_x)
    avg_y = np.mean(centers_y)
    measurement = np.array([[np.float32(avg_x)],[np.float32(avg_y)]])
    kalman.correct(measurement)
    prediction = kalman.predict()
    smooth_x = prediction[0]
    smooth_y = prediction[1]
    frame_cx = frame_w/2
    frame_cy = frame_h/2
    error_x = (smooth_x-frame_cx)/frame_w
    error_y = (smooth_y-frame_cy)/frame_h
    pan_adjust = pan_pid.update(error_x)
    tilt_adjust = tilt_pid.update(error_y)
    pan_angle += pan_adjust*40
    tilt_angle -= tilt_adjust*40
    pan_angle = max(-60,min(60,pan_angle))
    tilt_angle = max(-45,min(45,tilt_angle))
    send_servo(int(pan_angle),int(tilt_angle))

# ---------------------------
# MAIN FUNCTION
# ---------------------------
def main():
    # Start radar in separate thread
    radar_thread = threading.Thread(target=radar_serial_listener, daemon=True)
    radar_thread.start()

    cap = cv2.VideoCapture(0, cv2.CAP_MSMF)
    if not cap.isOpened():
        print("Error: Could not open webcam.")
        return

    pipeline = PerceptionPipeline(device="cuda")
    rule_engine = RuleEngine()
    decision_manager = DecisionManager()
    simulator = DroneSimulator2D(width=640,height=480)
    logger = IntelligentLogger()
    prev_time = 0

    try:
        while True:
            ret, frame = cap.read()
            if not ret: break
            frame = cv2.resize(frame,(640,480))
            frame_h, frame_w = frame.shape[:2]

            # Perception & Action
            detections, results = pipeline.detector.track(frame)
            detections = pipeline.predict_actions(frame,detections)
            annotated_frame = results.plot()
            compute_tracking(detections, frame_w, frame_h)

            for det in detections:
                x1,y1,x2,y2 = map(int,det["bbox"])
                label=f"ID {det['track_id']} {det['action']}"
                cv2.putText(annotated_frame,label,(x1,y1-10),
                            cv2.FONT_HERSHEY_SIMPLEX,0.5,(0,255,0),1)

            scene_state = rule_engine.build_scene_state(detections)
            decision = decision_manager.select_behavior(scene_state)
            behavior_to_command = {"PATROL":"MOVE_FORWARD",
                                   "OBSERVE":"SLOW_APPROACH",
                                   "ALERT":"INCREASE_ALTITUDE"}
            motion_command = behavior_to_command.get(decision["behavior_name"], "MOVE_FORWARD")
            logger.log(scene_state,decision,motion_command)
            simulator.set_command(motion_command)
            simulator.update()
            sim_canvas = simulator.render()

            # Overlay info
            cv2.putText(annotated_frame,f"Scene: {scene_state.scene_type}",(10,40),
                        cv2.FONT_HERSHEY_SIMPLEX,0.8,(0,0,255),2)
            cv2.putText(annotated_frame,f"Behavior: {decision['behavior_name']}",(10,70),
                        cv2.FONT_HERSHEY_SIMPLEX,0.8,(0,0,255),2)
            curr_time = time.time()
            fps = 1/(curr_time-prev_time) if prev_time else 0
            prev_time = curr_time
            cv2.putText(annotated_frame,f"FPS: {fps:.2f}",(10,100),
                        cv2.FONT_HERSHEY_SIMPLEX,0.8,(0,255,0),2)

            combined = np.hstack((annotated_frame, sim_canvas))
            cv2.imshow("Drone Detection + Simulation", combined)

            key = cv2.waitKey(30) & 0xFF
            if key==ord('q'): break

    finally:
        logger.save()
        cap.release()
        cv2.destroyAllWindows()
        pygame.quit()
        if esp: esp.close()

if __name__=="__main__":
    main()