start "ros2 run multiply_service multiply_server"; sleep 3
timeout 20 ros2 service call /multiply example_interfaces/srv/AddTwoInts "{a: 6, b: 7}" 2>&1 | tee /tmp/o | grep -q "sum=42" && pass || fail "6*7 should be 42: $(tail -2 /tmp/o)"
