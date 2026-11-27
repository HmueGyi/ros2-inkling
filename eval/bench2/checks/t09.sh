start "ros2 run countdown countdown_server"; sleep 3
timeout 30 ros2 action send_goal --feedback /countdown countdown/action/Countdown "{start: 3}" > /tmp/o 2>&1
grep -q "SUCCEEDED" /tmp/o && grep -qi "done: true" /tmp/o && grep -q "remaining" /tmp/o && pass || fail "expected feedback, SUCCEEDED and done: true: $(tail -6 /tmp/o | tr '\n' ' ')"
