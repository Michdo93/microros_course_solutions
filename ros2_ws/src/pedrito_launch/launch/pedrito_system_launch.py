#!/usr/bin/env python3

from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='web_video_server',
            executable='web_video_server',
            name='web_video_server'
        ),
        Node(
            package='battery_estimator',
            executable='battery_estimator_node',
            name='battery_estimator_node'
        ),
        Node(
            package='pedrito_sensor_interface',
            executable='sensor_interface_node',
            name='pedrito_sensor_interface'
        ),
    ])
