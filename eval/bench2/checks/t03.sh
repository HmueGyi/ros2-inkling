start "ros2 run sum_service sum_server"; sleep 3
timeout 20 ros2 service call /sum_ints example_interfaces/srv/AddTwoInts "{a: 7, b: 5}" 2>&1 | tee /tmp/o | grep -q "sum=12" && pass || fail "7+5 should be 12: $(tail -2 /tmp/o)"
