"""Write known-good reference packages for every bench2 task, to validate the checks.
  python3 make_refs.py <out_dir>      -> <out_dir>/<distro>/src/<package>/...
"""
import json, os, sys, textwrap
OUT = sys.argv[1]
TASK_DISTRO = {json.loads(l)["id"]: json.loads(l)["distro"] for l in open(os.path.join(os.path.dirname(__file__), "..", "tasks.jsonl"))}

def w(distro, path, text, raw=False):
    p = os.path.join(OUT, distro, "src", path); os.makedirs(os.path.dirname(p), exist_ok=True)
    if raw:                                                   # data files and code: write exactly as given
        open(p, "w").write(text); return
    first, _, rest = text.lstrip("\n").partition("\n")      # templates start right after the quotes: dedent the rest only
    open(p, "w").write(first.strip() + "\n" + textwrap.dedent(rest))

def pypkg(tid, pkg, nodes, deps, extra_data="", extra_files=()):
    d = TASK_DISTRO[tid]
    w(d, f"{pkg}/package.xml", f"""<?xml version="1.0"?>
        <package format="3"><name>{pkg}</name><version>0.0.1</version><description>ref</description>
        <maintainer email="ref@example.com">ref</maintainer><license>Apache-2.0</license>
        {''.join(f'<exec_depend>{x}</exec_depend>' for x in deps)}
        <export><build_type>ament_python</build_type></export></package>""")
    w(d, f"{pkg}/setup.cfg", f"[develop]\nscript_dir=$base/lib/{pkg}\n[install]\ninstall_scripts=$base/lib/{pkg}\n")
    w(d, f"{pkg}/resource/{pkg}", ""); w(d, f"{pkg}/{pkg}/__init__.py", "")
    eps = ", ".join(f"'{exe} = {pkg}.{exe}:main'" for exe in nodes)
    w(d, f"{pkg}/setup.py", f"""from setuptools import setup
        from glob import glob
        setup(name='{pkg}', version='0.0.1', packages=['{pkg}'],
              data_files=[('share/ament_index/resource_index/packages', ['resource/{pkg}']), ('share/{pkg}', ['package.xml']){extra_data}],
              install_requires=['setuptools'], zip_safe=True, entry_points={{'console_scripts': [{eps}]}})""")
    for exe, code in nodes.items():
        w(d, f"{pkg}/{pkg}/{exe}.py", code, raw=True)
    for path, text in extra_files:
        w(d, f"{pkg}/{path}", text, raw=True)

MAIN = "\ndef main():\n    rclpy.init(); n = N(); rclpy.spin(n)\n"
pypkg("t01", "counter_pub", {"counter": """import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32
class N(Node):
    def __init__(self):
        super().__init__('counter'); self.p = self.create_publisher(Int32, '/count', 10); self.i = 0
        self.create_timer(0.2, self.t)
    def t(self):
        self.p.publish(Int32(data=self.i)); self.i += 1
""" + MAIN}, ["rclpy", "std_msgs"])
pypkg("t02", "echo_upper", {"upper": """import rclpy
from rclpy.node import Node
from std_msgs.msg import String
class N(Node):
    def __init__(self):
        super().__init__('upper'); self.p = self.create_publisher(String, '/out', 10)
        self.create_subscription(String, '/in', lambda m: self.p.publish(String(data=m.data.upper())), 10)
""" + MAIN}, ["rclpy", "std_msgs"])
for tid, pkg, exe, srv, op in [("t03", "sum_service", "sum_server", "/sum_ints", "+"), ("t04", "multiply_service", "multiply_server", "/multiply", "*")]:
    pypkg(tid, pkg, {exe: f"""import rclpy
from rclpy.node import Node
from example_interfaces.srv import AddTwoInts
class N(Node):
    def __init__(self):
        super().__init__('{exe}'); self.create_service(AddTwoInts, '{srv}', self.cb)
    def cb(self, req, res):
        res.sum = req.a {op} req.b; return res
""" + MAIN}, ["rclpy", "example_interfaces"])
pypkg("t05", "rate_param", {"talker": """import rclpy
from rclpy.node import Node
from rcl_interfaces.msg import SetParametersResult
from std_msgs.msg import String
class N(Node):
    def __init__(self):
        super().__init__('rate_talker'); self.declare_parameter('rate_hz', 2.0)
        self.p = self.create_publisher(String, '/tick', 10)
        self.tm = self.create_timer(1.0 / 2.0, lambda: self.p.publish(String(data='tick')))
        self.add_on_set_parameters_callback(self.cb)
    def cb(self, params):
        for q in params:
            if q.name == 'rate_hz' and q.value > 0:
                self.destroy_timer(self.tm)
                self.tm = self.create_timer(1.0 / q.value, lambda: self.p.publish(String(data='tick')))
        return SetParametersResult(successful=True)
""" + MAIN}, ["rclpy", "std_msgs", "rcl_interfaces"])
pypkg("t06", "avg_filter", {"filter": """import collections, rclpy
from rclpy.node import Node
from std_msgs.msg import Float64
class N(Node):
    def __init__(self):
        super().__init__('avg_filter'); self.b = collections.deque(maxlen=3)
        self.p = self.create_publisher(Float64, '/avg', 10); self.create_subscription(Float64, '/raw', self.cb, 10)
    def cb(self, m):
        self.b.append(m.data); self.p.publish(Float64(data=sum(self.b) / len(self.b)))
""" + MAIN}, ["rclpy", "std_msgs"])

def cmake_iface_pkg(tid, pkg, ifaces, script_name, script, deps=()):
    d = TASK_DISTRO[tid]
    w(d, f"{pkg}/package.xml", f"""<?xml version="1.0"?>
        <package format="3"><name>{pkg}</name><version>0.0.1</version><description>ref</description>
        <maintainer email="ref@example.com">ref</maintainer><license>Apache-2.0</license>
        <buildtool_depend>ament_cmake</buildtool_depend><buildtool_depend>rosidl_default_generators</buildtool_depend>
        {''.join(f'<depend>{x}</depend>' for x in deps)}
        <exec_depend>rosidl_default_runtime</exec_depend><exec_depend>rclpy</exec_depend>
        <member_of_group>rosidl_interface_packages</member_of_group>
        <export><build_type>ament_cmake</build_type></export></package>""")
    files = " ".join(f'"{p}"' for p in ifaces)
    install = f"install(PROGRAMS scripts/{script_name} DESTINATION lib/${{PROJECT_NAME}})" if script_name else ""
    w(d, f"{pkg}/CMakeLists.txt", f"""cmake_minimum_required(VERSION 3.8)
        project({pkg})
        find_package(ament_cmake REQUIRED)
        find_package(rosidl_default_generators REQUIRED)
        {''.join(f'find_package({x} REQUIRED)' for x in deps)}
        rosidl_generate_interfaces(${{PROJECT_NAME}} {files} {('DEPENDENCIES ' + ' '.join(deps)) if deps else ''})
        {install}
        ament_package()""")
    for p, text in ifaces.items():
        w(d, f"{pkg}/{p}", text, raw=True)
    if script_name:
        w(d, f"{pkg}/scripts/{script_name}", script, raw=True); os.chmod(os.path.join(OUT, d, "src", pkg, "scripts", script_name), 0o755)

cmake_iface_pkg("t07", "robot_status", {"msg/Status.msg": "string name\nfloat32 battery\nbool ok\n"}, "status_pub", """#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from robot_status.msg import Status
class N(Node):
    def __init__(self):
        super().__init__('status_pub'); self.p = self.create_publisher(Status, '/status', 10)
        self.create_timer(1.0, lambda: self.p.publish(Status(name='rover', battery=87.5, ok=True)))
rclpy.init(); rclpy.spin(N())
""")
cmake_iface_pkg("t08", "geo_interfaces", {"srv/Distance.srv": "float64 x1\nfloat64 y1\nfloat64 x2\nfloat64 y2\n---\nfloat64 distance\n"}, None, None)
pypkg("t08", "geo_server", {"distance_server": """import math, rclpy
from rclpy.node import Node
from geo_interfaces.srv import Distance
class N(Node):
    def __init__(self):
        super().__init__('distance_server'); self.create_service(Distance, '/distance', self.cb)
    def cb(self, q, r):
        r.distance = math.hypot(q.x2 - q.x1, q.y2 - q.y1); return r
""" + MAIN}, ["rclpy", "geo_interfaces"])
cmake_iface_pkg("t09", "countdown", {"action/Countdown.action": "int32 start\n---\nbool done\n---\nint32 remaining\n"}, "countdown_server", """#!/usr/bin/env python3
import time, rclpy
from rclpy.action import ActionServer
from rclpy.node import Node
from countdown.action import Countdown
class N(Node):
    def __init__(self):
        super().__init__('countdown_server'); ActionServer(self, Countdown, '/countdown', self.run)
    def run(self, gh):
        for r in range(gh.request.start, -1, -1):
            f = Countdown.Feedback(); f.remaining = r; gh.publish_feedback(f); time.sleep(0.2)
        gh.succeed(); res = Countdown.Result(); res.done = True; return res
rclpy.init(); rclpy.spin(N())
""", deps=("action_msgs",))
for tid, pkg, exe, node, topic, typ, imp, rate, mk in [
    ("t10", "managed_temp", "temp_node", "temp_node", "/temperature", "Temperature", "sensor_msgs.msg", 5.0, "Temperature(temperature=21.5)"),
    ("t11", "managed_heartbeat", "heartbeat", "heartbeat", "/heartbeat", "String", "std_msgs.msg", 2.0, "String(data='alive')")]:
    pypkg(tid, pkg, {exe: f"""import rclpy
from rclpy.lifecycle import Node, TransitionCallbackReturn
from {imp} import {typ}
class N(Node):
    def __init__(self):
        super().__init__('{node}'); self.p = None; self.tm = None
    def on_configure(self, s):
        self.p = self.create_lifecycle_publisher({typ}, '{topic}', 10); return TransitionCallbackReturn.SUCCESS
    def on_activate(self, s):
        self.tm = self.create_timer({1.0 / rate}, lambda: self.p.publish({mk})); return super().on_activate(s)
    def on_deactivate(self, s):
        self.destroy_timer(self.tm); return super().on_deactivate(s)
""" + MAIN}, ["rclpy", "lifecycle_msgs", imp.split(".")[0]])
pypkg("t13", "tf_circle", {"broadcaster": """import math, rclpy
from rclpy.node import Node
from geometry_msgs.msg import TransformStamped
from tf2_ros import TransformBroadcaster
class N(Node):
    def __init__(self):
        super().__init__('broadcaster'); self.declare_parameter('radius', 2.0); self.b = TransformBroadcaster(self)
        self.t0 = self.get_clock().now(); self.create_timer(0.05, self.t)
    def t(self):
        a = (self.get_clock().now() - self.t0).nanoseconds * 1e-9; r = self.get_parameter('radius').value
        m = TransformStamped(); m.header.stamp = self.get_clock().now().to_msg(); m.header.frame_id = 'world'; m.child_frame_id = 'robot'
        m.transform.translation.x = r * math.cos(a); m.transform.translation.y = r * math.sin(a); m.transform.rotation.w = 1.0
        self.b.sendTransform(m)
""" + MAIN}, ["rclpy", "tf2_ros", "geometry_msgs"])
pypkg("t14", "static_frames", {"static_pub": """import rclpy
from rclpy.node import Node
from geometry_msgs.msg import TransformStamped
from tf2_ros.static_transform_broadcaster import StaticTransformBroadcaster
class N(Node):
    def __init__(self):
        super().__init__('static_pub'); self.b = StaticTransformBroadcaster(self)
        m = TransformStamped(); m.header.stamp = self.get_clock().now().to_msg(); m.header.frame_id = 'base_link'; m.child_frame_id = 'laser'
        m.transform.translation.x = 0.1; m.transform.translation.z = 0.2; m.transform.rotation.w = 1.0; self.b.sendTransform(m)
""" + MAIN}, ["rclpy", "tf2_ros", "geometry_msgs"])
pypkg("t15", "latched_map", {"map_status": """import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy
from std_msgs.msg import String
class N(Node):
    def __init__(self):
        super().__init__('map_status')
        q = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL, reliability=ReliabilityPolicy.RELIABLE)
        self.p = self.create_publisher(String, '/map_status', q); self.p.publish(String(data='map_ready'))
""" + MAIN}, ["rclpy", "std_msgs"])
pypkg("t16", "twin_talkers", {"talker": """import rclpy
from rclpy.node import Node
from std_msgs.msg import String
class N(Node):
    def __init__(self):
        super().__init__('talker'); self.p = self.create_publisher(String, 'chatter', 10)
        self.create_timer(0.5, lambda: self.p.publish(String(data='hi')))
""" + MAIN}, ["rclpy", "std_msgs", "launch_ros"], ", ('share/twin_talkers/launch', glob('launch/*'))",
      [("launch/twin.launch.py", """from launch import LaunchDescription
from launch_ros.actions import Node
def generate_launch_description():
    return LaunchDescription([Node(package='twin_talkers', executable='talker', namespace=n) for n in ('left', 'right')])
""")])
pypkg("t17", "configured_node", {"greeter": """import rclpy
from rclpy.node import Node
from std_msgs.msg import String
class N(Node):
    def __init__(self):
        super().__init__('greeter'); self.declare_parameter('greeting', 'hello'); self.p = self.create_publisher(String, '/greeting', 10)
        self.create_timer(1.0, lambda: self.p.publish(String(data=self.get_parameter('greeting').value)))
""" + MAIN}, ["rclpy", "std_msgs", "launch_ros"],
      ", ('share/configured_node/launch', glob('launch/*')), ('share/configured_node/config', glob('config/*'))",
      [("config/params.yaml", "greeter:\n  ros__parameters:\n    greeting: bonjour\n"),
       ("launch/greeter.launch.py", """import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node
def generate_launch_description():
    cfg = os.path.join(get_package_share_directory('configured_node'), 'config', 'params.yaml')
    return LaunchDescription([Node(package='configured_node', executable='greeter', name='greeter', parameters=[cfg])])
""")])
pypkg("t18", "pipeline", {"source": """import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32
class N(Node):
    def __init__(self):
        super().__init__('source'); self.p = self.create_publisher(Int32, '/numbers', 10); self.i = 0; self.create_timer(0.1, self.t)
    def t(self):
        self.p.publish(Int32(data=self.i)); self.i += 1
""" + MAIN, "doubler": """import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32
class N(Node):
    def __init__(self):
        super().__init__('doubler'); self.p = self.create_publisher(Int32, '/doubled', 10)
        self.create_subscription(Int32, '/numbers', lambda m: self.p.publish(Int32(data=m.data * 2)), 10)
""" + MAIN}, ["rclpy", "std_msgs"])
pypkg("t19", "resettable_counter", {"counter": """import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32
from std_srvs.srv import Trigger
class N(Node):
    def __init__(self):
        super().__init__('counter'); self.p = self.create_publisher(Int32, '/counter', 10); self.i = 0
        self.create_timer(0.1, self.t); self.create_service(Trigger, '/reset', self.r)
    def t(self):
        self.p.publish(Int32(data=self.i)); self.i += 1
    def r(self, q, s):
        self.i = 0; s.success = True; s.message = 'reset'; return s
""" + MAIN}, ["rclpy", "std_msgs", "std_srvs"])
pypkg("t20", "speed_limiter", {"limiter": """import rclpy
from rclpy.node import Node
from rcl_interfaces.msg import SetParametersResult
from geometry_msgs.msg import Twist
class N(Node):
    def __init__(self):
        super().__init__('speed_limiter'); self.declare_parameter('max_speed', 1.0)
        self.add_on_set_parameters_callback(lambda ps: SetParametersResult(successful=all(not (p.name == 'max_speed' and p.value < 0) for p in ps), reason='max_speed must be >= 0'))
        self.p = self.create_publisher(Twist, '/cmd_out', 10); self.create_subscription(Twist, '/cmd_in', self.cb, 10)
    def cb(self, m):
        s = self.get_parameter('max_speed').value; m.linear.x = max(-s, min(s, m.linear.x)); self.p.publish(m)
""" + MAIN}, ["rclpy", "geometry_msgs", "rcl_interfaces"])
# t12 needs a real C++ component
d = TASK_DISTRO["t12"]
w(d, "scan_tools/package.xml", """<?xml version="1.0"?>
<package format="3"><name>scan_tools</name><version>0.0.1</version><description>ref</description>
<maintainer email="ref@example.com">ref</maintainer><license>Apache-2.0</license>
<buildtool_depend>ament_cmake</buildtool_depend><depend>rclcpp</depend><depend>rclcpp_components</depend>
<depend>sensor_msgs</depend><depend>std_msgs</depend><export><build_type>ament_cmake</build_type></export></package>""")
w(d, "scan_tools/CMakeLists.txt", """cmake_minimum_required(VERSION 3.8)
project(scan_tools)
find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rclcpp_components REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(std_msgs REQUIRED)
add_library(min_range_component SHARED src/min_range.cpp)
target_link_libraries(min_range_component rclcpp::rclcpp rclcpp_components::component ${sensor_msgs_TARGETS} ${std_msgs_TARGETS})
rclcpp_components_register_node(min_range_component PLUGIN "scan_tools::MinRange" EXECUTABLE min_range)
install(TARGETS min_range_component ARCHIVE DESTINATION lib LIBRARY DESTINATION lib RUNTIME DESTINATION bin)
ament_package()""")
w(d, "scan_tools/src/min_range.cpp", raw=True, text="""#include <limits>
#include "rclcpp/rclcpp.hpp"
#include "rclcpp_components/register_node_macro.hpp"
#include "sensor_msgs/msg/laser_scan.hpp"
#include "std_msgs/msg/float32.hpp"
namespace scan_tools {
class MinRange : public rclcpp::Node {
public:
  explicit MinRange(const rclcpp::NodeOptions & o) : Node("min_range", o) {
    pub_ = create_publisher<std_msgs::msg::Float32>("/min_range", 10);
    sub_ = create_subscription<sensor_msgs::msg::LaserScan>("/scan", rclcpp::SensorDataQoS(),
      [this](sensor_msgs::msg::LaserScan::SharedPtr s) {
        float best = std::numeric_limits<float>::infinity();
        for (float r : s->ranges) if (r >= s->range_min && r <= s->range_max && r < best) best = r;
        std_msgs::msg::Float32 m; m.data = best; pub_->publish(m); });
  }
private:
  rclcpp::Publisher<std_msgs::msg::Float32>::SharedPtr pub_;
  rclcpp::Subscription<sensor_msgs::msg::LaserScan>::SharedPtr sub_;
};
}
RCLCPP_COMPONENTS_REGISTER_NODE(scan_tools::MinRange)
""")
print("references written to", OUT)
