start "ros2 run pipeline source"; start "ros2 run pipeline doubler"; sleep 4
get /doubled std_msgs/msg/Int32 --count 8 | expect "len(v)>=8 and all(x%2==0 for x in v) and all(b-a==2 for a,b in zip(v,v[1:]))" && pass || fail "/doubled should be consecutive even numbers"
