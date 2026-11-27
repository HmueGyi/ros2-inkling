start "ros2 run geo_server distance_server"; sleep 3
timeout 20 ros2 service call /distance geo_interfaces/srv/Distance "{x1: 0.0, y1: 0.0, x2: 3.0, y2: 4.0}" 2>&1 | tee /tmp/o | grep -q "distance=5.0" && pass || fail "distance (0,0)-(3,4) should be 5.0: $(tail -2 /tmp/o)"
