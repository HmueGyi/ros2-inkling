# Sourced by every check, inside the build container, with cwd = the workspace (/ws).
source install/setup.bash 2>/dev/null || { echo "CHECK FAIL: workspace not built"; exit 1; }   # before set -u: ROS setup scripts use unset variables
set -u
B=/ws/.bench; PIDS=(); N=0
start() { N=$((N+1)); setsid bash -c "$1" > "$B/node$N.log" 2>&1 & PIDS+=($!); }      # background a node/launch
feed()  { start "python3 $B/bench_pub.py $*"; }                                          # background input publisher
get()   { python3 $B/bench_get.py "$@"; }                                                # JSON of received messages
cleanup() { for p in "${PIDS[@]:-}"; do kill -TERM -- "-$p" 2>/dev/null; done; sleep 1
            for p in "${PIDS[@]:-}"; do kill -KILL -- "-$p" 2>/dev/null; done; }
trap cleanup EXIT
pass() { echo "CHECK PASS"; exit 0; }
fail() { echo "CHECK FAIL: $*"; for f in "$B"/node*.log; do [ -s "$f" ] && { echo "--- $f"; tail -n 8 "$f"; }; done; exit 1; }
# expect '<python expression using d>' '<message>' : evaluates against JSON on stdin (d = parsed JSON)
expect() { python3 -c "
import json, sys
d = json.loads(sys.stdin.read() or '{}')
v = [m.get('data') for m in d.get('msgs', [])] if isinstance(d, dict) else None
ok = $1
print('' if ok else 'got: ' + json.dumps(d)[:400])
sys.exit(0 if ok else 1)"; }
tf_xyz() { timeout 8 ros2 run tf2_ros tf2_echo "$1" "$2" 2>&1 | grep -m1 -o "Translation: \[[^]]*\]" | grep -o "\[.*\]"; }
