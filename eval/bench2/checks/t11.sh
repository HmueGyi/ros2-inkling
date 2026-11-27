start "ros2 run managed_heartbeat heartbeat"; sleep 4
get /heartbeat std_msgs/msg/String --count 1 --timeout 3 | expect "d['n']==0" || fail "published before activation"
timeout 15 ros2 lifecycle set /heartbeat configure >/tmp/o 2>&1 && timeout 15 ros2 lifecycle set /heartbeat activate >>/tmp/o 2>&1 || fail "lifecycle transitions failed: $(cat /tmp/o)"
sleep 1; get /heartbeat std_msgs/msg/String --count 4 --timeout 6 | expect "len(v)>=3 and all(x=='alive' for x in v) and 1.5<=d['rate']<=2.6" && pass || fail "expected alive at about 2 Hz once active"
