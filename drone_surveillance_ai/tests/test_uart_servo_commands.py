import serial
import time

# ---------------- CONFIG ----------------
PORT = "COM3"
BAUD = 115200

# Open serial connection
try:
    ser = serial.Serial(PORT, BAUD, timeout=1)
except Exception as e:
    print(f"Failed to open serial port: {e}")
    exit(1)

time.sleep(2)  # allow ESP32 to reset

print("Starting servo test loop...")

# ---------------- TEST LOOP ----------------
try:
    while True:
        # Example: stop servo
        cmd = "P:0,T:0\n"
        ser.write(cmd.encode())
        print("Sent:", cmd.strip())
        time.sleep(2)

        # Rotate pan right at 50% speed
        cmd = "P:60,T:0\n"
        ser.write(cmd.encode())
        print("Sent:", cmd.strip())
        time.sleep(2)

        # Stop
        cmd = "P:0,T:0\n"
        ser.write(cmd.encode())
        print("Sent:", cmd.strip())
        time.sleep(1)

        # Rotate pan left at 30% speed
        cmd = "P:-30,T:0\n"
        ser.write(cmd.encode())
        print("Sent:", cmd.strip())
        time.sleep(2)

        # Stop
        cmd = "P:0,T:0\n"
        ser.write(cmd.encode())
        print("Sent:", cmd.strip())
        time.sleep(1)

except KeyboardInterrupt:
    print("Exiting...")
    ser.close()