#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
import cv2
from cv_bridge import CvBridge

class CameraNode(Node):
    def __init__(self):
        super().__init__('camera_node')
        
        # ROS2 publisher
        self.publisher_ = self.create_publisher(Image, '/camera/image_raw', 10)
        
        # ~25 FPS
        self.timer_period = 1.0 / 25.0
        self.timer = self.create_timer(self.timer_period, self.timer_callback)
        
        # OpenCV camera capture (Windows webcam)
        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)  # Use DirectShow on Windows
        
        if not self.cap.isOpened():
            self.get_logger().error('Cannot open camera. Check permissions or try a video file.')
        
        self.bridge = CvBridge()
        self.get_logger().info('Camera node started, publishing to /camera/image_raw')

    def timer_callback(self):
        ret, frame = self.cap.read()
        if ret:
            # Publish ROS Image
            msg = self.bridge.cv2_to_imgmsg(frame, encoding='bgr8')
            self.publisher_.publish(msg)
            
            # Show OpenCV window
            cv2.imshow("Camera Feed", frame)
            cv2.waitKey(1)  # required to refresh window
        else:
            self.get_logger().warn('Failed to read frame from camera')

    def destroy_node(self):
        # Release camera and close window
        self.cap.release()
        cv2.destroyAllWindows()
        super().destroy_node()

def main(args=None):
    rclpy.init(args=args)
    node = CameraNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()