#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import BatteryState
import time
import numpy as np


class BatteryEstimator(Node):
    def __init__(self):
        super().__init__('battery_estimator_node')

        # Parameters
        self.nominal_capacity_ah = 2.6  # Ah
        self.capacity_as = self.nominal_capacity_ah * 3600  # As
        self.soc_coulomb = None  # Coulomb-based SOC
        self.soc_voltage = None  # Voltage-based SOC
        self.last_update_time = None

        # Lookup table (2S pack, V vs SOC)
        self.voltage_soc_table = np.array([
            (8.40, 1.00),  # 100%
            (8.12, 0.90),
            (7.96, 0.80),
            (7.74, 0.70),
            (7.58, 0.60),
            (7.40, 0.50),
            (7.22, 0.40),
            (7.04, 0.30),
            (6.82, 0.20),
            (6.50, 0.10),
            (5.00, 0.00),  # 0%
        ])

        # Subscriber
        self.create_subscription(
            BatteryState,
            '/pedrito/battery_status',
            self.battery_callback,
            10
        )

        # Publisher
        self.soc_pub = self.create_publisher(
            BatteryState,
            '/pedrito/battery_soc_estimate',
            10
        )

        self.get_logger().info('🔋 Battery Estimator Node Started')

    def interpolate_soc(self, voltage):
        v = self.voltage_soc_table[:, 0]
        soc = self.voltage_soc_table[:, 1]
        return np.interp(voltage, v[::-1], soc[::-1])

    def battery_callback(self, msg: BatteryState):
        now = time.time()
        if self.last_update_time is None:
            # Initialization phase
            self.soc_voltage = self.interpolate_soc(msg.voltage)
            self.soc_coulomb = self.soc_voltage  # Start Coulomb SOC from voltage estimate
            self.last_update_time = now
            self.get_logger().info(f"Initial SOC estimated from voltage: {self.soc_voltage*100:.1f}%")
            return

        dt = now - self.last_update_time
        self.last_update_time = now

        current_a = msg.current
        voltage_v = msg.voltage

        # --- Coulomb counting ---
        delta_q = current_a * dt  # As
        delta_soc = -delta_q / self.capacity_as
        self.soc_coulomb += delta_soc
        self.soc_coulomb = max(0.0, min(1.0, self.soc_coulomb))

        # --- Voltage-based SOC ---
        self.soc_voltage = self.interpolate_soc(voltage_v)

        # --- Adaptive fusion ---
        idle_threshold = 0.05  # A
        if abs(current_a) < idle_threshold:
            alpha = 0.5  # equal weight when idle
        elif abs(current_a) < 0.5:
            alpha = 0.7  # more weight to Coulomb under light load
        else:
            alpha = 0.9  # high weight to Coulomb under heavy load

        soc_fused = alpha * self.soc_coulomb + (1 - alpha) * self.soc_voltage
        soc_fused = max(0.0, min(1.0, soc_fused))
        self.soc_coulomb = soc_fused # Update Coulomb SOC to fused value to avoid propagating errors and drift over time

        # --- Publish ---
        soc_msg = BatteryState()
        soc_msg.header.stamp = self.get_clock().now().to_msg()
        soc_msg.percentage = soc_fused
        soc_msg.voltage = voltage_v
        soc_msg.current = current_a
        soc_msg.capacity = self.nominal_capacity_ah * soc_fused
        soc_msg.design_capacity = self.nominal_capacity_ah
        soc_msg.present = True

        self.soc_pub.publish(soc_msg)

        self.get_logger().info(
            f"SOC: {soc_fused*100:.1f}% | Coulomb: {self.soc_coulomb*100:.1f}% | Voltage: {self.soc_voltage*100:.1f}% | V: {voltage_v:.2f} V | I: {current_a:.3f} A"
        )

def main(args=None):
    rclpy.init(args=args)
    node = BatteryEstimator()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

