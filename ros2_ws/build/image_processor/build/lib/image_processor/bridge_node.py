#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import CompressedImage, Image
from cv_bridge import CvBridge
import cv2

class ImageProcessor(Node):
    def __init__(self):
        super().__init__('image_processor')

        # Subscribers
        self.subscription = self.create_subscription(
            CompressedImage,
            '/camera/esp32/image/compressed',
            self.image_callback,
            10)

        # Publishers
        self.pub_raw = self.create_publisher(Image, '/camera/processed/image/raw', 10)
        self.pub_compressed = self.create_publisher(CompressedImage, '/camera/processed/image/compressed', 10)

        # CV Bridge
        self.bridge = CvBridge()

        self.get_logger().info('ImageProcessor node started')

    def image_callback(self, msg: CompressedImage):
        try:
            # Convert JPEG to OpenCV image (BGR)
            cv_image = self.bridge.compressed_imgmsg_to_cv2(msg, desired_encoding='bgr8')

            # We will process the image here
            processed = cv_image  # Identity for now

            # Publish raw image
            raw_msg = self.bridge.cv2_to_imgmsg(processed, encoding='bgr8')
            raw_msg.header.stamp = msg.header.stamp
            raw_msg.header.frame_id = msg.header.frame_id
            self.pub_raw.publish(raw_msg)

            # Re-compress and publish
            success, encoded = cv2.imencode('.jpg', processed)
            if not success:
                self.get_logger().error('JPEG re-encoding failed')
                return

            comp_msg = CompressedImage()
            comp_msg.header.stamp = msg.header.stamp
            comp_msg.header.frame_id = msg.header.frame_id
            comp_msg.format = 'jpeg'
            comp_msg.data = encoded.tobytes()
            self.pub_compressed.publish(comp_msg)

        except Exception as e:
            self.get_logger().error(f"Failed to process image: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = ImageProcessor()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()