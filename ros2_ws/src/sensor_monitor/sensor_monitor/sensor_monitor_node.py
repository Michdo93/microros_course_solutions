#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32
from sensor_msgs.msg import BatteryState


class SensorMonitorNode(Node):
    def __init__(self):
        super().__init__('sensor_monitor_node')

        # Subscriptions
        self.create_subscription(Float32, '/pedrito/distance_front', self.distance_callback, 10)
        self.create_subscription(BatteryState, '/pedrito/battery_status', self.battery_callback, 10)

        # Latest values
        self.latest_distance = None
        self.latest_battery = None

        self.get_logger().info("SensorMonitorNode initialized")

    def distance_callback(self, msg):
        self.latest_distance = msg.data
        self.get_logger().debug(f"Distance updated: {msg.data:.2f} cm")

    def battery_callback(self, msg):
        self.latest_battery = msg
        self.get_logger().debug(f"Battery updated: {msg.voltage:.2f} V")

    def print_distance(self):
        if self.latest_distance is None:
            print("📡 No distance data received yet.")
        else:
            print(f"📏 Distance: {self.latest_distance:.2f} cm")

    def print_battery(self):
        if self.latest_battery is None:
            print("No battery data received yet.")
        else:
            b = self.latest_battery
            print(f"    Voltage: {b.voltage:.2f} V")
            print(f"    Current: {b.current:.3f} A")
            print(f"    Present: {'Yes' if b.present else 'No'}")


def main(args=None):
    rclpy.init(args=args)
    node = SensorMonitorNode()

    try:
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=0.1)

            print("\n=== Sensor Monitor Menu ===")
            print("1) get distance")
            print("2) get battery")
            print("q) quit")
            choice = input("Your choice: ").strip().lower()

            if choice in ('1', 'distance'):
                node.print_distance()
            elif choice in ('2', 'battery'):
                node.print_battery()
            elif choice in ('q', 'quit'):
                print("👋 Exiting...")
                break
            else:
                print("Unknown command. Please try again.")

    except KeyboardInterrupt:
        print("\n👋 Keyboard interrupt received. Exiting.")

    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()