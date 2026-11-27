start "ros2 launch configured_node greeter.launch.py"; sleep 5
get /greeting std_msgs/msg/String --count 2 --timeout 6 | expect "len(v)>=1 and all(x=='bonjour' for x in v)" && pass || fail "the launch file should load greeting=bonjour"
