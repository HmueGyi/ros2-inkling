"""Subscribe to a topic inside the build container and print what arrived as JSON: {"n", "msgs", "rate"}.
  python3 bench_get.py /topic pkg/msg/Type [--count N] [--timeout S] [--latched]
Best-effort + volatile by default, which receives from any publisher QoS. --latched = reliable + transient_local.
"""
import argparse, json, time
import rclpy
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
from rosidl_runtime_py.convert import message_to_ordereddict
from rosidl_runtime_py.utilities import get_message

ap = argparse.ArgumentParser()
ap.add_argument("topic"); ap.add_argument("type")
ap.add_argument("--count", type=int, default=5); ap.add_argument("--timeout", type=float, default=8)
ap.add_argument("--latched", action="store_true")
a = ap.parse_args()
rclpy.init()
node = Node("bench_get")
qos = QoSProfile(depth=100, history=HistoryPolicy.KEEP_LAST, reliability=ReliabilityPolicy.BEST_EFFORT,
                 durability=DurabilityPolicy.VOLATILE)
if a.latched:
    qos.reliability, qos.durability = ReliabilityPolicy.RELIABLE, DurabilityPolicy.TRANSIENT_LOCAL
msgs, times = [], []
node.create_subscription(get_message(a.type), a.topic,
                         lambda m: (msgs.append(message_to_ordereddict(m)), times.append(time.monotonic())), qos)
end = time.monotonic() + a.timeout
while time.monotonic() < end and len(msgs) < a.count:
    rclpy.spin_once(node, timeout_sec=0.05)
rate = (len(times) - 1) / (times[-1] - times[0]) if len(times) > 1 and times[-1] > times[0] else 0.0
print(json.dumps({"n": len(msgs), "msgs": msgs, "rate": rate}, default=str))
