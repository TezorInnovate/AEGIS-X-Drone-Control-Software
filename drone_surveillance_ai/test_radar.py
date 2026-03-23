import serial
import math
import cv2
import numpy as np
import time

# ===== SERIAL =====
ser = serial.Serial("COM3",115200,timeout=1)

# ===== RADAR SETTINGS =====
WIDTH = 800
HEIGHT = 600

center = (WIDTH//2, HEIGHT-80)
radius = 420

distance_threshold = 15

# ===== LED CONFIGURATION =====
led_angles = {
    0:90,
    1:135,
    2:180,
    6:0,
    7:45
}

unused_leds = [3,4,5]

# ===== OBJECT MEMORY =====
detections = []
persistence_time = 2.0

# ===== TRAIL BUFFER =====
trail = []

# ===== LED CONTROL =====
def send_led(index,r,g,b):
    cmd = f"L,{index},{r},{g},{b}\n"
    ser.write(cmd.encode())

def update_leds(angle, distance):

    states = {i:"green" for i in led_angles.keys()}

    if distance < distance_threshold:

        diffs = {
            led:abs((angle-a+180)%360-180)
            for led,a in led_angles.items()
        }

        led_index = min(diffs,key=diffs.get)
        states[led_index] = "red"

    # send LED commands
    for led,state in states.items():

        if state == "red":
            send_led(led,255,0,0)

        else:
            send_led(led,0,255,0)

    # unused LEDs always yellow
    for led in unused_leds:
        send_led(led,255,255,0)

# ===== DRAW GRID =====
def draw_grid(img):

    for r in range(100,radius,100):
        cv2.circle(img,center,r,(0,70,0),1)

    for a in range(0,181,30):

        x = int(center[0] + radius*math.cos(math.radians(a)))
        y = int(center[1] - radius*math.sin(math.radians(a)))

        cv2.line(img,center,(x,y),(0,60,0),1)

# ===== MAIN LOOP =====
while True:

    if ser.in_waiting:

        line = ser.readline().decode().strip()

        if not line.startswith("R"):
            continue

        _,angle,distance = line.split(",")

        angle = float(angle)
        distance = float(distance)

        img = np.zeros((HEIGHT,WIDTH,3),dtype=np.uint8)

        # animated grid
        draw_grid(img)

        # ===== SWEEP TRAIL =====
        trail.append(angle)

        if len(trail) > 15:
            trail.pop(0)

        for i,a in enumerate(trail):

            alpha = i/len(trail)

            x = int(center[0] + radius*math.cos(math.radians(a)))
            y = int(center[1] - radius*math.sin(math.radians(a)))

            color = (0,int(255*alpha),0)

            cv2.line(img,center,(x,y),color,2)

        # ===== DETECTIONS =====
        if distance < 200:

            obj_r = int((distance/200)*radius)

            ox = int(center[0] + obj_r*math.cos(math.radians(angle)))
            oy = int(center[1] - obj_r*math.sin(math.radians(angle)))

            detections.append((ox,oy,time.time()))

        # persistence
        new_detections = []

        for x,y,t in detections:

            if time.time()-t < persistence_time:

                new_detections.append((x,y,t))

                fade = 1-(time.time()-t)/persistence_time

                cv2.circle(img,(x,y),6,(0,int(255*fade),255),-1)

        detections = new_detections

        # ===== LED CONTROL =====
        update_leds(angle,distance)

        # center marker
        cv2.circle(img,center,6,(0,255,0),-1)

        # text
        cv2.putText(img,f"Angle: {angle:.1f}",
                    (20,30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,(0,255,0),2)

        cv2.putText(img,f"Distance: {distance:.1f} cm",
                    (20,60),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,(0,255,0),2)

        cv2.imshow("ESP32 Radar",img)

        if cv2.waitKey(1)==27:
            break

ser.close()
cv2.destroyAllWindows()