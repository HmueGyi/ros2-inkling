start "ros2 run resettable_counter counter"; sleep 4
get /counter std_msgs/msg/Int32 --count 3 | expect "len(v)>=3 and v[-1]>=15" || fail "counter should be well above 15 after 4 s at 10 Hz"
timeout 15 ros2 service call /reset std_srvs/srv/Trigger 2>&1 | tee /tmp/o | grep -q "success=True" || fail "reset should return success=True: $(tail -2 /tmp/o)"
get /counter std_msgs/msg/Int32 --count 1 | expect "len(v)==1 and v[0]<=6" && pass || fail "count should restart from 0 after reset"
