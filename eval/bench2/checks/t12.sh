timeout 20 ros2 component types 2>/dev/null | grep -q "scan_tools::MinRange" || fail "scan_tools::MinRange is not registered as a component"
start "ros2 run scan_tools min_range"; sleep 3
feed /scan sensor_msgs/msg/LaserScan "'[{\"range_min\": 0.5, \"range_max\": 10.0, \"ranges\": [3.0, 0.2, 1.5, 20.0, 2.0]}]'" --rate 5 --duration 12; sleep 1
get /min_range std_msgs/msg/Float32 --count 2 | expect "len(v)>=1 and all(abs(x-1.5)<1e-4 for x in v)" && pass || fail "min valid range should be 1.5 (0.2 and 20.0 are out of range)"
