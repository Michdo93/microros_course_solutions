#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import CompressedImage
import cv2
import numpy as np

class BlueImagePublisher(Node):
    def __init__(self):
        super().__init__('blue_image_publisher')

        self.publisher = self.create_publisher(
            CompressedImage,
            '/test/image/compressed',
            10)

        timer_period = 1.0  # Publish every 1 second
        self.timer = self.create_timer(timer_period, self.timer_callback)

        self.get_logger().info('Publishing blue JPEG image on /test/image/compressed')

    def timer_callback(self):
        # Create a solid blue image (480x320, RGB)
        img = np.zeros((320, 480, 3), dtype=np.uint8)
        img[:, :] = (255, 0, 0)  # BGR = blue

        # Compress to JPEG
        success, jpeg = cv2.imencode('.jpg', img)
        if not success:
            self.get_logger().error('Failed to encode image to JPEG')
            return

        # Create ROS message
        msg = CompressedImage()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'test_camera'
        msg.format = 'jpeg'
        msg.data = jpeg.tobytes()

        # Publish
        self.publisher.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    node = BlueImagePublisher()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
