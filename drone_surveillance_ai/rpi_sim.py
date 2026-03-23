import cv2
import numpy as np
import time
import math
import imagezmq
import socket
from perception.detector import ObjectDetector

# ===== VIDEO FEED =====
VIDEO_PORT = 5555
imageHub = imagezmq.ImageHub(open_port=f'tcp://*:{VIDEO_PORT}')

# ===== ESP32 COMMAND SOCKET =====
COMMAND_PORT = 6000
PI_IP = '192.168.137.23'  # Replace with your Pi IP
sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.connect((PI_IP, COMMAND_PORT))

# ===== CAMERA OBJECT DETECTOR =====
detector = ObjectDetector()

# ===== SERVO TRACKING PARAMETERS =====
DEADZONE_X = 0.15
DEADZONE_Y = 0.15
KP_PAN = 35
KP_TILT = 25
MAX_STEP = 6

pan_angle = 0
tilt_angle = 0

# ===== RADAR SETTINGS =====
WIDTH = 400
HEIGHT = 400
center = (WIDTH//2, HEIGHT-40)
radius = 180
distance_threshold = 15
max_camera_distance = 200  # max distance for mapping camera points

# ===== LED CONFIGURATION =====
led_angles = {0:90,1:135,2:180,6:0,7:45}
unused_leds = [3,4,5]

# ===== RADAR MEMORY =====
radar_detections = []
persistence_time = 2.0
trail = []

# ===== LED CONTROL =====
def send_led(index,r,g,b):
    cmd = f"L,{index},{r},{g},{b}\n"
    sock.sendall(cmd.encode())

def update_leds(angle,distance):
    states = {i:"green" for i in led_angles.keys()}
    if distance < distance_threshold:
        diffs = {led:abs((angle-a+180)%360-180) for led,a in led_angles.items()}
        led_index = min(diffs,key=diffs.get)
        states[led_index] = "red"
    for led,state in states.items():
        if state == "red":
            send_led(led,255,0,0)
        else:
            send_led(led,0,255,0)
    for led in unused_leds:
        send_led(led,255,255,0)

# ===== RADAR GRID =====
def draw_grid(img):
    for r in range(50,radius,50):
        cv2.circle(img,center,r,(0,70,0),1)
    for a in range(0,181,30):
        x = int(center[0] + radius*math.cos(math.radians(a)))
        y = int(center[1] - radius*math.sin(math.radians(a)))
        cv2.line(img,center,(x,y),(0,60,0),1)

# ===== MAIN LOOP =====
while True:
    # ===== CAMERA FRAME =====
    name, frame = imageHub.recv_image()
    imageHub.send_reply(b'OK')
    h, w = frame.shape[:2]
    frame_cx = w // 2
    frame_cy = h // 2

    # ===== OBJECT DETECTION =====
    detections, results = detector.track(frame)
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

    # ===== SERVO TRACKING =====
    if len(centers) > 0:
        avg_x = int(sum(c[0] for c in centers)/len(centers))
        avg_y = int(sum(c[1] for c in centers)/len(centers))
        cv2.circle(frame,(avg_x,avg_y),10,(0,255,255),-1)

        error_x = (avg_x - frame_cx)/(w/2)
        error_y = (avg_y - frame_cy)/(h/2)
        if abs(error_x) < DEADZONE_X:
            error_x = 0
        if abs(error_y) < DEADZONE_Y:
            error_y = 0

        pan_step = -KP_PAN * error_x
        tilt_step = KP_TILT * error_y
        pan_step = max(min(pan_step, MAX_STEP), -MAX_STEP)
        tilt_step = max(min(tilt_step, MAX_STEP), -MAX_STEP)

        pan_angle += pan_step
        tilt_angle += tilt_step
        pan_angle = max(min(pan_angle,90),-90)
        tilt_angle = max(min(tilt_angle,45),-45)

        # send pan/tilt to ESP32
        message = f"{pan_angle:.2f},{tilt_angle:.2f}\n"
        sock.sendall(message.encode())

        cv2.putText(frame,f"PAN {pan_angle:.1f}",(20,40),
                    cv2.FONT_HERSHEY_SIMPLEX,1,(0,255,255),2)
        cv2.putText(frame,f"TILT {tilt_angle:.1f}",(20,80),
                    cv2.FONT_HERSHEY_SIMPLEX,1,(0,255,255),2)

    # ===== RADAR =====
    radar_img = np.zeros((HEIGHT,WIDTH,3),dtype=np.uint8)
    draw_grid(radar_img)

    # read ESP32 radar data
    while True:
        sock.settimeout(0.001)
        try:
            line = sock.recv(1024).decode().strip()
        except:
            break
        if not line.startswith("R"):
            continue
        _,angle,distance = line.split(",")
        angle = float(angle)
        distance = float(distance)

        # sweep trail
        trail.append(angle)
        if len(trail)>15:
            trail.pop(0)
        for i,a in enumerate(trail):
            alpha = i/len(trail)
            x = int(center[0] + radius*math.cos(math.radians(a)))
            y = int(center[1] - radius*math.sin(math.radians(a)))
            color = (0,int(255*alpha),0)
            cv2.line(radar_img,center,(x,y),color,2)

        # ultrasonic detections
        if distance < 200:
            obj_r = int((distance/200)*radius)
            ox = int(center[0] + obj_r*math.cos(math.radians(angle)))
            oy = int(center[1] - obj_r*math.sin(math.radians(angle)))
            radar_detections.append((ox,oy,time.time()))

        # persistence
        new_detections = []
        for x,y,t in radar_detections:
            if time.time()-t < persistence_time:
                new_detections.append((x,y,t))
                fade = 1-(time.time()-t)/persistence_time
                cv2.circle(radar_img,(x,y),6,(0,int(255*fade),255),-1)
        radar_detections = new_detections

        update_leds(angle,distance)

    # ===== CAMERA DETECTIONS OVERLAY ON RADAR =====
    for cx,cy in centers:
        cam_angle = 180 * cx / w
        cam_distance = (cy / h) * 200
        if cam_distance > 200:
            cam_distance = 200
        obj_r = int((cam_distance/200)*radius)
        ox = int(center[0] + obj_r*math.cos(math.radians(cam_angle)))
        oy = int(center[1] - obj_r*math.sin(math.radians(cam_angle)))
        cv2.circle(radar_img,(ox,oy),6,(0,255,255),-1)  # cyan for camera

    cv2.circle(radar_img,center,6,(0,255,0),-1)

    # ===== COMBINE VIEWS =====
    radar_resized = cv2.resize(radar_img,(frame.shape[1]//2,frame.shape[0]))
    frame_resized = cv2.resize(frame,(frame.shape[1]//2,frame.shape[0]))
    combined = np.hstack([frame_resized,radar_resized])
    cv2.imshow("Camera Feed + Radar",combined)

    if cv2.waitKey(1) == 27:
        break

sock.close()
cv2.destroyAllWindows()