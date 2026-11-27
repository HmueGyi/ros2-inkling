start "ros2 run managed_temp temp_node"; sleep 3
get /temperature sensor_msgs/msg/Temperature --count 1 --timeout 3 | expect "d['n']==0" || fail "published before activation"
timeout 15 ros2 lifecycle set /temp_node configure >/tmp/o 2>&1 && timeout 15 ros2 lifecycle set /temp_node activate >>/tmp/o 2>&1 || fail "lifecycle transitions failed: $(cat /tmp/o)"
sleep 1; get /temperature sensor_msgs/msg/Temperature --count 10 --timeout 6 | expect "d['n']>=8 and 4.0<=d['rate']<=6.5" && pass || fail "expected about 5 Hz once active"
