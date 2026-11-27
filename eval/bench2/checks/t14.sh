start "ros2 run static_frames static_pub"; sleep 3
t=$(tf_xyz base_link laser)
python3 -c "import sys; t=$t; sys.exit(0 if max(abs(x-y) for x,y in zip(t,[0.1,0.0,0.2]))<1e-3 else 1)" 2>/dev/null && pass || fail "base_link->laser should be [0.1, 0.0, 0.2]: ${t:-none}"
