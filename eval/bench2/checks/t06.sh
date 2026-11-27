start "ros2 run avg_filter filter"; sleep 3
feed /raw std_msgs/msg/Float64 "'[{\"data\": 3.0}, {\"data\": 6.0}, {\"data\": 9.0}]'" --rate 10 --duration 12; sleep 3
get /avg std_msgs/msg/Float64 --count 10 | expect "len(v)>=5 and all(abs(x-6.0)<1e-6 for x in v[-5:])" && pass || fail "average of a 3,6,9 cycle should be 6.0"
