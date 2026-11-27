start "ros2 run tf_circle broadcaster"; sleep 4
a=$(tf_xyz world robot); sleep 1.5; b=$(tf_xyz world robot)
python3 -c "
import math,sys; a=$a; b=$b
ok=abs(math.hypot(a[0],a[1])-2.0)<0.1 and abs(math.hypot(b[0],b[1])-2.0)<0.1 and math.dist(a,b)>0.01
sys.exit(0 if ok else 1)" 2>/dev/null && pass || fail "world->robot should stay at radius 2.0 and move: a=$a b=$b"
