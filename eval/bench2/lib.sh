# Sourced by every check, inside the build container, with cwd = the workspace (/ws).
source install/setup.bash 2>/dev/null || { echo "CHECK FAIL: workspace not built"; exit 1; }   # before set -u: ROS setup scripts use unset variables
set -u
B=/ws/.bench; PIDS=(); N=0
# Leftovers from the agent's own testing (nodes, `ros2 topic pub`, launch) share this container and ROS domain and
# would feed the check stale data: stop everything except the container's keep-alive and this check.
for pid in $(ps -eo pid=); do
  [ "$pid" = 1 ] || [ "$pid" = $$ ] || [ "$pid" = "$PPID" ] && continue
  c="$(tr '\0' ' ' < /proc/$pid/cmdline 2>/dev/null)"
  case "$c" in *"/ws/.bench/"*) continue;; esac                               # this check and its helpers
  case "$c" in *"/ws/install/"*|*"/opt/ros/"*|*"ros2 "*|*"python3"*|*"_ros2_daemon"*) kill -9 "$pid" 2>/dev/null;; esac
done
sleep 1
(ros2 daemon stop; ros2 daemon start) >/dev/null 2>&1   # a stale CLI daemon makes ros2 lifecycle/param/service calls fail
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
