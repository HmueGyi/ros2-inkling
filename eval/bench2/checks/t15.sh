start "ros2 run latched_map map_status"; sleep 5
get /map_status std_msgs/msg/String --latched --count 1 --timeout 6 | expect "v==['map_ready']" && pass || fail "a late subscriber should still get map_ready"
