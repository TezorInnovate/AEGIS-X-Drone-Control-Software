import serial
import pygame
import math
import sys

# ===== SERIAL SETTINGS =====
PORT = "COM3"        # change to your ESP32 port
BAUD = 115200

ser = serial.Serial(PORT, BAUD, timeout=1)

# ===== PYGAME =====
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

# ===== DRAW RADAR GRID =====
def draw_radar():

    screen.fill((0,0,0))

    # radar arcs
    for r in range(100,500,100):
        pygame.draw.arc(screen,(0,100,0),
                        (CENTER_X-r, CENTER_Y-r, r*2, r*2),
                        math.radians(0),
                        math.radians(180),1)

    # angle lines
    for angle in range(0,181,30):
        rad = math.radians(angle)

        x = CENTER_X + 500*math.cos(rad)
        y = CENTER_Y - 500*math.sin(rad)

        pygame.draw.line(screen,(0,100,0),
                         (CENTER_X,CENTER_Y),(x,y),1)


# ===== DRAW DETECTED OBJECTS =====
def draw_points():

    for angle,dist in points:

        if dist <= 0 or dist > MAX_DISTANCE:
            continue

        r = (dist/MAX_DISTANCE)*400

        rad = math.radians(angle)

        x = CENTER_X + r*math.cos(rad)
        y = CENTER_Y - r*math.sin(rad)

        pygame.draw.circle(screen,(255,0,0),(int(x),int(y)),5)


# ===== DRAW SWEEP LINE =====
def draw_sweep(angle):

    rad = math.radians(angle)

    x = CENTER_X + 450*math.cos(rad)
    y = CENTER_Y - 450*math.sin(rad)

    pygame.draw.line(screen,(0,255,0),
                     (CENTER_X,CENTER_Y),
                     (x,y),3)


# ===== SEND SERVO COMMAND =====
def send_servo(pan,tilt):

    cmd = f"S,{pan},{tilt}\n"
    ser.write(cmd.encode())


# ===== LED ALERT =====
def alert_led():

    for i in range(8):
        cmd = f"L,{i},255,0,0\n"
        ser.write(cmd.encode())


# ===== CLEAR LED =====
def clear_led():

    ser.write(b"LC\n")


current_angle = 0

# ===== MAIN LOOP =====
while True:

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

    # ===== READ SERIAL =====
    if ser.in_waiting:

        line = ser.readline().decode().strip()

        if line.startswith("R"):

            try:

                _,angle,distance = line.split(",")

                angle = int(angle)
                distance = int(distance)

                current_angle = angle

                points.append((angle,distance))

                if len(points) > 200:
                    points.pop(0)

                # object detection
                if distance < 40 and distance > 0:
                    alert_led()
                else:
                    clear_led()

            except:
                pass

    draw_radar()
    draw_points()
    draw_sweep(current_angle)

    pygame.display.update()

    clock.tick(60)