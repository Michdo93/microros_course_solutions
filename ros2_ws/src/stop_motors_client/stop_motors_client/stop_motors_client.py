#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_srvs.srv import Trigger


class StopMotorsClient(Node):
    def __init__(self):
        super().__init__('stop_motors_client')
        self.cli = self.create_client(Trigger, '/stop_motors')
        while not self.cli.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('Service /stop_motors not available, waiting...')
        self.request = Trigger.Request()

    def send_request(self):
        self.future = self.cli.call_async(self.request)


def main(args=None):
    rclpy.init(args=args)
    node = StopMotorsClient()
    node.get_logger().info('Sending stop command to /stop_motors...')
    node.send_request()

    while rclpy.ok():
        rclpy.spin_once(node)
        if node.future.done():
            try:
                response = node.future.result()
            except Exception as e:
                node.get_logger().error(f'Service call failed: {e}')
            else:
                node.get_logger().info(f'Result: success={response.success}, message="{response.message}"')
            break

    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()