start "ros2 run echo_upper upper"; sleep 3
feed /in std_msgs/msg/String "'[{\"data\": \"hello ros\"}]'" --rate 5 --duration 12; sleep 1
get /out std_msgs/msg/String --count 2 | expect "len(v)>=1 and all(x=='HELLO ROS' for x in v)" && pass || fail "/out should be HELLO ROS"
