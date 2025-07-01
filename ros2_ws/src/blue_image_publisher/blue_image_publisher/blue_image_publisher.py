#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
import numpy as np
import cv2
from cv_bridge import CvBridge

class RawBlueImagePublisher(Node):
    def __init__(self):
        super().__init__('raw_blue_image_publisher')

        self.publisher = self.create_publisher(Image, '/test/image/raw', 10)
        self.timer = self.create_timer(1.0, self.timer_callback)
        self.bridge = CvBridge()

        self.get_logger().info('Publishing raw blue image on /test/image/raw')

    def timer_callback(self):
        # Create a blue BGR image
        img = np.zeros((240, 320, 3), dtype=np.uint8)
        img[:, :] = (255, 0, 0)  # OpenCV uses BGR format (blue)

        # Convert to ROS Image message
        msg = self.bridge.cv2_to_imgmsg(img, encoding='bgr8')
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'test_camera'

        self.publisher.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    node = RawBlueImagePublisher()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
