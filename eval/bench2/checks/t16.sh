start "ros2 launch twin_talkers twin.launch.py"; sleep 5
get /left/chatter std_msgs/msg/String --count 2 --timeout 6 | expect "d['n']>=2" || fail "nothing on /left/chatter"
get /right/chatter std_msgs/msg/String --count 2 --timeout 6 | expect "d['n']>=2" && pass || fail "nothing on /right/chatter"
