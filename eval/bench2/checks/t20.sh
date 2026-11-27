start "ros2 run speed_limiter limiter"; sleep 3
feed /cmd_in geometry_msgs/msg/Twist "'[{\"linear\": {\"x\": 3.0}}]'" --rate 5 --duration 10; sleep 1
get /cmd_out geometry_msgs/msg/Twist --count 2 | expect "d['n']>=1 and all(abs(float(m['linear']['x'])-1.0)<1e-6 for m in d['msgs'])" || fail "linear.x 3.0 should be clamped to 1.0"
timeout 15 ros2 param set /speed_limiter max_speed -1.0 > /tmp/o 2>&1
grep -qi "fail" /tmp/o || fail "setting max_speed=-1.0 should be rejected: $(cat /tmp/o)"
timeout 15 ros2 param get /speed_limiter max_speed 2>&1 | grep -q "1.0" && pass || fail "max_speed should still be 1.0"
