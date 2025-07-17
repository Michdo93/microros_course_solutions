#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image,CompressedImage, BatteryState
from std_msgs.msg import Float32
from cv_bridge import CvBridge
import numpy as np
import cv2
import time
from collections import deque
import matplotlib
matplotlib.use('Agg')  # important for headless Docker
import matplotlib.pyplot as plt

class SensorInterfaceNode(Node):
    def __init__(self):
        super().__init__('pedrito_sensor_interface')

        self.create_subscription(CompressedImage, '/camera/esp32/image/compressed', self.image_callback, 10)
        self.create_subscription(Float32, '/pedrito/distance_front', self.distance_callback, 10)
        self.create_subscription(BatteryState, '/pedrito/battery_soc_estimate', self.battery_callback, 10)

        self.pub_raw_composite = self.create_publisher(Image, '/pedrito/interface/image', 10)
        self.pub_composite = self.create_publisher(CompressedImage, '/pedrito/interface/image/compressed', 10)

        self.bridge = CvBridge()
        self.latest_distance = 0.0
        self.latest_battery = None

        self.voltage_history = deque(maxlen=600)
        self.current_history = deque(maxlen=600)
        self.time_history = deque(maxlen=600)

        self.get_logger().info('PEDRITO Sensor Interface Node started')

    def distance_callback(self, msg):
        self.latest_distance = msg.data

    def battery_callback(self, msg):
        self.latest_battery = msg
        self.voltage_history.append(msg.voltage)
        self.current_history.append(msg.current)
        self.time_history.append(time.time())

    def image_callback(self, msg: CompressedImage):
        try:
            cv_image = self.bridge.compressed_imgmsg_to_cv2(msg, desired_encoding='bgr8')
            cv_image = cv2.flip(cv_image, -1)
            img_height, img_width = cv_image.shape[:2]

            graph_img = self.draw_time_graph(img_width, img_height)
            graph_height = graph_img.shape[0]
            text_height = 80

            canvas_height = img_height + graph_height + text_height
            canvas = np.ones((canvas_height, img_width, 3), dtype=np.uint8) * 255

            canvas[0:img_height, 0:img_width] = cv_image
            canvas[img_height:img_height + graph_height, 0:img_width] = graph_img

            y_base = img_height + graph_height + 30
            cv2.putText(canvas, f'Distance Front: {self.latest_distance:.2f} m', (10, y_base),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
            if self.latest_battery:
                soc = self.latest_battery.percentage * 100
                cv2.putText(canvas, f'Battery SOC: {soc:.1f}%', (10, y_base + 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)

            raw_msg = self.bridge.cv2_to_imgmsg(canvas, encoding='bgr8')
            raw_msg.header.stamp = self.get_clock().now().to_msg()
            self.pub_raw_composite.publish(raw_msg)

            success, encoded = cv2.imencode('.jpg', canvas)
            if success:
                out_msg = CompressedImage()
                out_msg.header.stamp = self.get_clock().now().to_msg()
                out_msg.format = 'jpeg'
                out_msg.data = encoded.tobytes()
                self.pub_composite.publish(out_msg)

        except Exception as e:
            self.get_logger().error(f"Failed to process image: {e}")

    def draw_time_graph(self, width, height):
        if len(self.time_history) < 2:
            return np.ones((height, width, 3), dtype=np.uint8) * 255

        times = np.array(self.time_history)
        times = times - times[0]
        voltages = np.array(self.voltage_history)
        currents = np.array(self.current_history)

        fig, ax1 = plt.subplots(figsize=(width / 100, height / 100), dpi=100)
        ax1.set_title('Voltage and Current Over Time', fontsize=10)
        ax1.set_xlabel('Time (s)', fontsize=8)
        ax1.set_ylabel('Voltage (V)', color='orange', fontsize=8)
        ax1.set_ylim(4, 10)
        ax1.plot(times, voltages, color='orange', linewidth=1)
        ax1.tick_params(axis='y', labelcolor='orange', labelsize=7)
        ax1.tick_params(axis='x', labelsize=7)
        ax1.grid(True, which='both', linestyle='--', linewidth=0.5)

        ax2 = ax1.twinx()
        ax2.set_ylabel('Current (mA)', color='green', fontsize=8)
        ax2.set_ylim(0, 1200)
        ax2.plot(times, currents, color='green', linewidth=1)
        ax2.tick_params(axis='y', labelcolor='green', labelsize=7)

        fig.tight_layout()

        fig.canvas.draw()
        graph_img = np.frombuffer(fig.canvas.tostring_rgb(), dtype=np.uint8)
        graph_img = graph_img.reshape(fig.canvas.get_width_height()[::-1] + (3,))
        plt.close(fig)

        graph_img = cv2.cvtColor(graph_img, cv2.COLOR_RGB2BGR)
        return graph_img

def main(args=None):
    rclpy.init(args=args)
    node = SensorInterfaceNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
