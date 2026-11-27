start "ros2 run robot_status status_pub"; sleep 3
get /status robot_status/msg/Status --count 2 --timeout 6 | expect "d['n']>=1 and d['msgs'][0]['name']=='rover' and abs(float(d['msgs'][0]['battery'])-87.5)<1e-3 and d['msgs'][0]['ok'] in (True,'True','true')" && pass || fail "expected rover / 87.5 / true"
