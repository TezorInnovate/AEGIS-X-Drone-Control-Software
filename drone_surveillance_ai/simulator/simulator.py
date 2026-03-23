import cv2
import numpy as np

class DroneSimulator2D:
    def __init__(self, width=640, height=480):
        self.width = width
        self.height = height

        # Drone initial position (fixed)
        self.drone_pos = np.array([width // 2, height // 2], dtype=np.float32)
        self.drone_radius = 15

        # Simulation window
        self.window_name = "Drone 2D Simulator"

        # Grid movement steps per frame
        self.step_forward = 5
        self.step_slow = 2

        # Grid offset for scrolling
        self.grid_offset = 0

        # Trail points
        self.trail = []

        # Colors
        self.grid_color = (200, 200, 200)
        self.trail_color = (0, 0, 255)
        self.drone_color = (0, 255, 0)

        # Current command
        self.current_command = "MOVE_FORWARD"

    def set_command(self, motion_command):
        self.current_command = motion_command

    def update(self):
        # Move grid or drone based on current command
        if self.current_command == "MOVE_FORWARD":
            self.grid_offset += self.step_forward
            self.drone_radius = 15
            self.add_trail()
        elif self.current_command == "SLOW_APPROACH":
            self.grid_offset += self.step_slow
            self.drone_radius = 15
            self.add_trail()
        elif self.current_command == "INCREASE_ALTITUDE":
            # Stop grid movement, grow drone
            self.drone_radius = min(self.drone_radius + 1, 50)
            self.add_trail()

    def add_trail(self):
        self.trail.append((int(self.drone_pos[0]), int(self.drone_pos[1])))
        if len(self.trail) > 200:
            self.trail.pop(0)

    def render(self):
        canvas = np.ones((self.height, self.width, 3), dtype=np.uint8) * 255

        # Draw scrolling grid
        grid_spacing = 50
        for y in range(-grid_spacing*2, self.height + grid_spacing*2, grid_spacing):
            y_shifted = y + (self.grid_offset % grid_spacing)
            cv2.line(canvas, (0, y_shifted), (self.width, y_shifted), self.grid_color, 1)
        for x in range(0, self.width, grid_spacing):
            cv2.line(canvas, (x, 0), (x, self.height), self.grid_color, 1)

        # Draw trail
        for point in self.trail:
            cv2.circle(canvas, point, 3, self.trail_color, -1)

        # Draw drone
        cv2.circle(canvas, (int(self.drone_pos[0]), int(self.drone_pos[1])), self.drone_radius, self.drone_color, -1)

        # Show current command
        cv2.putText(canvas, f"Command: {self.current_command}", (10,30),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255),2)

        return canvas

    def run_test_loop(self):
        # Command sequence for testing
        commands = ["MOVE_FORWARD", "SLOW_APPROACH", "INCREASE_ALTITUDE"]
        idx = 0
        frames_per_command = 60  # number of frames each command lasts (~2 seconds at 30fps)
        frame_count = 0

        while True:
            self.set_command(commands[idx])
            self.update()
            canvas = self.render()
            cv2.imshow(self.window_name, canvas)

            key = cv2.waitKey(30) & 0xFF  # ~30 FPS
            if key == ord('q'):
                break

            frame_count += 1
            if frame_count >= frames_per_command:
                frame_count = 0
                idx = (idx + 1) % len(commands)

        cv2.destroyAllWindows()

if __name__ == "__main__":
    sim = DroneSimulator2D()
    sim.run_test_loop()