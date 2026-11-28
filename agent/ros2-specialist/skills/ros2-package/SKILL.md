---
name: ros2-package
description: Layouts and rules for writing ROS 2 packages (Python and C++), nodes, interfaces and launch files that build with colcon. Use whenever you create or fix a ROS 2 package in this workspace.
---

# ros2-package

## Commands

```bash
./tools/ros2ref search "lifecycle node python"     # find references for the workspace distro
./tools/ros2ref show jazzy:pkg/demos/lifecycle_py   # print one (ids come from search)
./tools/ros2check                                   # build + start-check everything in src/
./tools/ros2check my_pkg                            # only one package (and what it depends on)
./tools/ros2exec "ros2 interface show std_msgs/msg/String"
./tools/ros2exec "ros2 pkg executables my_pkg"
```

## Python package (ament_python)

```
src/my_pkg/
  package.xml            format 3, <build_type>ament_python</build_type>, exec_depend on rclpy and every message package
  setup.py               data_files installs resource/my_pkg and package.xml; console_scripts registers each node
  setup.cfg              [develop] script_dir=$base/lib/my_pkg  and  [install] install_scripts=$base/lib/my_pkg
  resource/my_pkg        empty file, required
  my_pkg/__init__.py     empty file, required
  my_pkg/my_node.py      def main(args=None): rclpy.init(args=args) ... rclpy.shutdown()
  launch/x.launch.py     add ('share/' + package_name + '/launch', glob('launch/*')) to data_files
```

## C++ package (ament_cmake)

```
src/my_pkg/
  package.xml            <buildtool_depend>ament_cmake</buildtool_depend>, <depend> for every find_package
  CMakeLists.txt         find_package each dependency; add_executable; link; install(TARGETS ... DESTINATION lib/${PROJECT_NAME})
  src/my_node.cpp
  include/my_pkg/...     install(DIRECTORY include/ DESTINATION include) when there are headers
```

End `CMakeLists.txt` with `ament_package()`.

## Mistakes that break builds

- **`package.xml` without `<export><build_type>ament_cmake</build_type></export>`** (or `ament_python`): colcon then builds
  it as a ROS 1 catkin package and `ros2 run` cannot find it. `<build_type>` belongs inside `<export>`, nowhere else.
- **Launch files** must load: `./tools/ros2check` starts each one. Use `launch.substitutions` (`LaunchConfiguration`,
  `PathJoinSubstitution`) and `launch_ros.substitutions.FindPackageShare`; never pass substitutions to `os.path.join`.

- **A dependency used in code but missing** from `package.xml`, or from `find_package` and the target's link step.
  Every `#include <x/...>` or `import x` needs both.
- **Components**: `find_package(rclcpp_components REQUIRED)`, build the node as a `SHARED` library, link
  `rclcpp_components`, and call `rclcpp_components_register_node(<target> PLUGIN "ns::Class" EXECUTABLE <name>)`.
- **Messages, services or actions defined in the same package** as the node: use `rosidl_generate_interfaces`, then
  `rosidl_get_typesupport_target(cpp_typesupport_target ${PROJECT_NAME} "rosidl_typesupport_cpp")` and link that
  target. Never `find_package` the package itself. `package.xml` needs `rosidl_default_generators` (buildtool),
  `rosidl_default_runtime` (exec) and `<member_of_group>rosidl_interface_packages</member_of_group>`.
  Search the references for `Single-Package-Define-And-Use-Interface`.
- **Plugins** (Nav2 layers, ros2_control hardware, controllers): a plugin description XML,
  `pluginlib_export_plugin_description_file(<base_package> plugin.xml)` in CMake, and
  `PLUGINLIB_EXPORT_CLASS(ns::Class, base::Class)` in the source.
- **Python**: a node missing from `console_scripts`, a missing `resource/<pkg>` file, or a launch folder that is
  not in `data_files`.
- **Launch files** must be installed, or `ros2 launch` cannot find them.

## Runtime mistakes that build and start fine (check for each before finishing)

- **Object lifetime (C++).** Keep publishers, subscriptions, timers, services, TF broadcasters and
  `StaticTransformBroadcaster` as class members, never locals in the constructor. In `main`, keep the node alive:
  `auto node = std::make_shared<MyNode>(); executor.add_node(node); executor.spin();` (the executor holds only a weak
  reference, so `executor.add_node(std::make_shared<MyNode>())` destroys the node at once). Simplest: `rclcpp::spin(node)`.
- **Writing into empty containers (C++).** `std::transform(in.begin(), in.end(), out.begin(), f)` needs `out` sized
  first: `std::string out = in;` or `out.resize(in.size())`, or use `std::back_inserter(out)`.
- **Blocking loops (Python).** Never `while rclpy.ok(): ...; rate.sleep()` without a spinning executor: `Rate.sleep()`
  blocks forever. Use `self.create_timer(period, callback)` and `rclpy.spin(node)`.
- **Use the message's own fields** (`scan.range_min`, `scan.range_max`, `header.frame_id`), not hard-coded constants,
  unless the request gives fixed values.
- **Names exactly as requested**: package, executable, node name, topic and service names (absolute `/name` when given).
