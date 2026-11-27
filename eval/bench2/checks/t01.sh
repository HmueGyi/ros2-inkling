start "ros2 run counter_pub counter"; sleep 4
get /count std_msgs/msg/Int32 --count 8 | expect "len(v)>=8 and all(b==a+1 for a,b in zip(v,v[1:])) and 3.5<=d['rate']<=6.5" && pass || fail "need 8+ messages incrementing by 1 at about 5 Hz"
