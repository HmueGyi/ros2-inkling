start "ros2 run rate_param talker"; sleep 3
get /tick std_msgs/msg/String --count 6 --timeout 8 | expect "len(v)>=5 and all(x=='tick' for x in v) and 1.5<=d['rate']<=2.6" || fail "expected tick at about 2 Hz"
timeout 15 ros2 param set /rate_talker rate_hz 10.0 >/tmp/o 2>&1 || fail "param set failed: $(cat /tmp/o)"; sleep 2
get /tick std_msgs/msg/String --count 20 --timeout 6 | expect "len(v)>=15 and 7.5<=d['rate']<=12.5" && pass || fail "after rate_hz=10 expected about 10 Hz"
