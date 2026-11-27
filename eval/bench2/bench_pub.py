"""Publish a cycle of messages at a fixed rate for a while.
  python3 bench_pub.py /topic pkg/msg/Type '[{"data": 3.0}, {"data": 6.0}]' [--rate HZ] [--duration S]
"""
import argparse, json, time
import rclpy
from rclpy.node import Node
from rosidl_runtime_py.set_message import set_message_fields
from rosidl_runtime_py.utilities import get_message

ap = argparse.ArgumentParser()
ap.add_argument("topic"); ap.add_argument("type"); ap.add_argument("values")
ap.add_argument("--rate", type=float, default=10); ap.add_argument("--duration", type=float, default=10)
a = ap.parse_args()
T = get_message(a.type); vals = json.loads(a.values)
rclpy.init(); node = Node("bench_pub"); pub = node.create_publisher(T, a.topic, 10)
end = time.monotonic() + a.duration; i = 0
while time.monotonic() < end:
    m = T(); set_message_fields(m, vals[i % len(vals)]); pub.publish(m); i += 1
    rclpy.spin_once(node, timeout_sec=0); time.sleep(1.0 / a.rate)
