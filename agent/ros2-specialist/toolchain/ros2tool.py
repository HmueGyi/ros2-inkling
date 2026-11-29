#!/usr/bin/env python3
"""Tools the agent uses inside a ROS 2 Specialist workspace.

  ros2tool.py ref search "<keywords>" [-k N] [--distro D]
  ros2tool.py ref show <id> [--max CHARS]
  ros2tool.py check [package ...] [--distro D]
  ros2tool.py exec "<command>" [--timeout SECONDS]

The workspace is the current directory (or $HARNESS_WORKSPACE). Its distro comes from ros2.json.
Builds run in a long-lived container per workspace and distro, with the workspace mounted at /ws.
"""
import argparse, datetime, hashlib, json, os, re, shlex, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("ROS2GEN_CORPUS", os.path.join(HERE, "corpus.jsonl"))
sys.path.insert(0, HERE)
import ros2gen  # noqa: E402  (retrieval index and shell helpers)

WS = os.path.abspath(os.environ.get("HARNESS_WORKSPACE") or os.getcwd())
DISTROS = ros2gen.DISTROS


# Each workspace gets its own ROS 2 domain, so nodes from other workspaces (all containers share the host
# network) do not appear in its graph. Override with ROS_DOMAIN_ID.
DOMAIN = os.environ.get("ROS_DOMAIN_ID") or str(1 + int(hashlib.sha1(WS.encode()).hexdigest(), 16) % 100)


def in_box(box, d, script, timeout=3600):
    full = f"export ROS_DOMAIN_ID={DOMAIN}; source /opt/ros/{d}/setup.bash; {script}"
    try:
        return ros2gen.sh(f"docker exec {box} bash -c {shlex.quote(full)}", timeout)
    except subprocess.TimeoutExpired:
        return 124, "timed out"


def distro_of(arg=None):
    d = arg
    if not d:
        try:
            d = json.load(open(os.path.join(WS, "ros2.json"))).get("distro")
        except Exception:
            d = None
    d = (d or "jazzy").lower()
    if d not in DISTROS:
        sys.exit(f"unknown distro '{d}'. Use one of: {', '.join(DISTROS)} (set it in ros2.json)")
    return d


# ------------------------------------------------------------------ references
def short_id(doc):
    return doc["id"]


def cmd_ref(a):
    d = distro_of(a.distro)
    if a.action == "search":
        hits = ros2gen.Index(d).search(a.query, a.k)
        if not hits:
            print(f"no references matched for {d}. Try other keywords (API names, message types, concepts).")
            return 0
        print(f"References for ROS 2 {d} (show one with: ./tools/ros2ref show <id>):\n")
        for s, doc in hits:
            print(f"{doc['id']}\n    {doc['kind']}, {len(doc['text'])} chars: {doc['title'][:150]}")
        return 0
    want = a.query
    for line in open(os.environ["ROS2GEN_CORPUS"]):
        doc = json.loads(line)
        if doc["id"] == want or (":" not in want and doc["distro"] == d and doc["id"].endswith(want)):
            text = doc["text"]
            print(f"# {doc['title']}\n# source: {doc['origin']} (ROS 2 {doc['distro']})\n")
            print(text if len(text) <= a.max else text[:a.max] + f"\n... (truncated, {len(text)} chars in total; raise --max to see more)")
            return 0
    print(f"no reference with id '{want}'. Copy the id from ./tools/ros2ref search.")
    return 1


# ------------------------------------------------------------------ build container
def box_for(d):
    name = f"ros2ws-{d}-{hashlib.sha1(WS.encode()).hexdigest()[:8]}"
    rc, out = ros2gen.sh(f"docker ps -q -f name=^{name}$")
    if out.strip():
        return name
    if ros2gen.sh(f"docker start {name}")[0] == 0:
        return name
    rc, out = ros2gen.sh(f"docker run -d --name {name} --network host -v {shlex.quote(WS)}:/ws ros:{d}-ros-base sleep infinity")
    if rc:
        sys.exit("could not start the build container: " + out[-400:])
    print(f"[setup] first use of this workspace on {d}: preparing the build container ...", flush=True)
    ros2gen.sh(f"docker exec {name} bash -c 'apt-get update -qq; rosdep update --rosdistro {d} >/dev/null 2>&1'")
    return name


def write_verdict(ready, summary, findings, build_state, run_state, artifact=None):
    os.makedirs(os.path.join(WS, ".harness"), exist_ok=True)
    v = {"spec": 1, "ready": ready, "summary": summary, "findings": findings,
         "phases": [{"id": "write", "name": "Write", "state": "done"},
                    {"id": "build", "name": "Build", "state": build_state},
                    {"id": "run", "name": "Start check", "state": run_state}],
         "updatedAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    if artifact:
        v["artifact"] = artifact
    tmp = os.path.join(WS, ".harness", "verdict.json.tmp")
    json.dump(v, open(tmp, "w"), indent=1)
    os.replace(tmp, os.path.join(WS, ".harness", "verdict.json"))


def packages():
    found = {}
    for dp, dn, fn in os.walk(os.path.join(WS, "src")):
        dn[:] = [x for x in dn if not x.startswith(".")]
        if "package.xml" in fn:
            m = re.search(r"<name>\s*([^<\s]+)\s*</name>", open(os.path.join(dp, "package.xml")).read())
            if m:
                found[m.group(1)] = os.path.relpath(dp, WS)
            dn[:] = []
    return found


START_HELPER = r"""
import os, signal, subprocess, sys, time
pkg, exe, log = sys.argv[1], sys.argv[2], sys.argv[3]
p = subprocess.Popen(["ros2", "run", pkg, exe], stdin=subprocess.DEVNULL, stdout=open(log, "w"),
                     stderr=subprocess.STDOUT, start_new_session=True)
def cpu_ticks():
    total = 0
    for d in os.listdir("/proc"):
        if not d.isdigit():
            continue
        try:
            f = open(f"/proc/{d}/stat").read().rsplit(")", 1)[1].split()
        except OSError:
            continue
        if int(f[3]) == p.pid:                   # field 6 (session id) after the command name
            total += int(f[11]) + int(f[12])     # utime + stime
    return total
time.sleep(2); t0, c0 = time.time(), cpu_ticks(); time.sleep(4); t1, c1 = time.time(), cpu_ticks()
alive = p.poll() is None
cpu = int(100 * (c1 - c0) / os.sysconf("SC_CLK_TCK") / (t1 - t0)) if alive else 0
if alive:
    os.killpg(p.pid, signal.SIGKILL)
rc = p.wait()
print(f"__START cpu={cpu} alive={int(alive)} rc={137 if alive else (rc if rc >= 0 else 128 - rc)}")
"""


def recent_packages(pkgs, hours=3.0):
    """Packages with a file changed in the last `hours` (build outputs and hidden folders ignored)."""
    now, out = time.time(), []
    for name, rel in pkgs.items():
        newest = 0.0
        for dp, dn, fn in os.walk(os.path.join(WS, rel)):
            dn[:] = [x for x in dn if not x.startswith(".") and x not in ("build", "install", "log", "__pycache__")]
            for f in fn:
                try:
                    newest = max(newest, os.path.getmtime(os.path.join(dp, f)))
                except OSError:
                    pass
        if now - newest < hours * 3600:
            out.append(name)
        ages = getattr(recent_packages, "ages", {}); ages[name] = newest; recent_packages.ages = ages
    if not out and getattr(recent_packages, "ages", None):        # nothing changed lately: the newest package
        out = [max(recent_packages.ages, key=recent_packages.ages.get)]
    return sorted(out)


def cmd_check(a):
    d = distro_of(a.distro)
    pkgs = packages()
    if not pkgs:
        print("FAIL: no package found. Put packages in src/<package_name>/ with a package.xml.")
        write_verdict(False, "No packages yet", [], "pending", "pending")
        return 1
    unknown = [p for p in a.packages if p not in pkgs]
    if unknown:
        print(f"FAIL: no package named {', '.join(unknown)} in src/. Packages here: {', '.join(sorted(pkgs))}")
        return 1
    chosen = a.packages or ([] if a.all else recent_packages(pkgs))
    skipped = sorted(set(pkgs) - set(chosen)) if chosen else []
    if chosen and skipped:
        print(f"[check] checking {', '.join(chosen)} (changed recently); not checking {', '.join(skipped)}. "
              f"Use ./tools/ros2check --all for every package.", flush=True)
    a.packages = chosen
    box = box_for(d)
    uid = f"{os.getuid()}:{os.getgid()}"
    sel = f"--packages-up-to {' '.join(shlex.quote(p) for p in a.packages)}" if a.packages else ""
    rc, dep = in_box(box, d, f"cd /ws && rosdep install --from-paths src --ignore-src -y -r --rosdistro {d} 2>&1 | tail -15")
    rc, out = in_box(box, d, "cd /ws && set -o pipefail && "
                             f"colcon build {sel} --event-handlers console_cohesion+ 2>&1 | tail -n 140; rc=$?; "
                             f"chown -R {uid} build install log 2>/dev/null; exit $rc")
    if rc != 0:
        unresolved = "\n".join(l for l in dep.split("\n") if "Cannot locate rosdep" in l)
        err = (unresolved + "\n" + out).strip()[-6000:]
        failed = re.findall(r"^Failed\s+<<< (\S+)", out, re.M)
        print(f"FAIL at build (ROS 2 {d})" + (f": {', '.join(failed)}" if failed else "") + "\n\n" + err)
        write_verdict(False, f"Build failed on {d}" + (f": {', '.join(failed)}" if failed else ""),
                      [{"severity": "error", "kind": "build", "message": l.strip()[:300]}
                       for l in err.split("\n") if re.search(r"error|Error|No such file|Could not find", l)][:8],
                      "active", "pending")
        return 1
    targets = a.packages or sorted(pkgs)
    report, problems = [], []
    for p in targets:
        # colcon builds a package even when ROS rejects its package.xml (it falls back to plain Python/CMake),
        # but then `ros2 run`/`ros2 launch` cannot find it. Treat that as a failure and show the parser's reason.
        rc, _ = in_box(box, d, f"cd /ws && source install/setup.bash && ros2 pkg prefix {shlex.quote(p)} >/dev/null 2>&1")
        if rc != 0:
            _, why = in_box(box, d, "python3 -c " + shlex.quote(
                "from catkin_pkg.package import parse_package\n"
                f"try:\n p = parse_package('/ws/{pkgs[p]}/package.xml'); bt = [e.content for e in p.exports if e.tagname == 'build_type']\n"
                " print('package.xml has no <export><build_type>ament_cmake or ament_python</build_type></export>: colcon built it as a ROS 1 catkin package' if not bt"
                " else 'package.xml build_type is ' + bt[0] + '; the package is not registered for ROS 2 (ament_package() missing from CMakeLists.txt?)')\n"
                "except Exception as e: print(e)"))
            problems.append((p, "package", 1, f"ROS cannot find package {p} after the build. package.xml problem:\n{why.strip()}"))
            report.append(f"  {p}: NOT FOUND by ROS (invalid package.xml)")
            continue
        rc, exes = in_box(box, d, f"cd /ws && source install/setup.bash && ros2 pkg executables {shlex.quote(p)}")
        exes = [l.split()[1] for l in exes.strip().split("\n") if len(l.split()) == 2 and l.split()[0] == p]
        for e in exes[:6]:
            # start it alone, let it settle, measure its CPU use with no input, then stop its whole process group
            log = f"/tmp/start_{p}_{e}.log"
            _, o = in_box(box, d, f"cd /ws && source install/setup.bash && "
                                  f"r=$(python3 -c {shlex.quote(START_HELPER)} {shlex.quote(p)} {shlex.quote(e)} {log}); "
                                  f"tail -n 40 {log}; echo \"$r\"", 120)
            m = re.search(r"__START cpu=(\d+) alive=(\d) rc=(\d+)", o)
            cpu, alive, rc = (int(m.group(1)), m.group(2) == "1", int(m.group(3))) if m else (0, False, 1)
            o = o.split("__START")[0]
            crashed = rc in (126, 127, 134, 139) or re.search(
                r"Traceback \(most recent call last\)|terminate called|Segmentation fault|symbol lookup error|"
                r"ModuleNotFoundError|ImportError|No executable found|cannot open shared object", o)
            if not alive and rc != 0 and crashed:
                problems.append((p, e, rc, o[-3500:]))
                report.append(f"  {p} {e}: CRASHED at start")
            elif alive and cpu >= 85:
                problems.append((p, f"busy {e}", cpu, o[-1500:]))
                report.append(f"  {p} {e}: running but uses {cpu}% CPU with no input (busy loop)")
            else:
                report.append(f"  {p} {e}: " + (f"running ({cpu}% CPU)" if alive else "exited cleanly" if rc == 0
                                                else f"exited with code {rc} (no crash; may need arguments)"))
        if not exes:
            report.append(f"  {p}: built (no executables)")
        # launch files: start each for a few seconds; an error while loading the file is a failure
        rc, lf = in_box(box, d, f"cd /ws && source install/setup.bash && d=$(ros2 pkg prefix {shlex.quote(p)} 2>/dev/null)/share/{shlex.quote(p)}/launch && "
                                f"[ -d \"$d\" ] && find \"$d\" -maxdepth 1 \\( -name '*.launch.py' -o -name '*.launch.xml' -o -name '*.launch.yaml' -o -name '*_launch.py' \\) -printf '%f\\n'")
        for f in [x for x in lf.split() if x][:4]:
            rc, o = in_box(box, d, f"cd /ws && source install/setup.bash && timeout -s INT 8 ros2 launch {shlex.quote(p)} {shlex.quote(f)} 2>&1 | head -n 300", 120)
            o = re.split(r"user interrupted with ctrl-c|signal_handler\(signum=2\)|SIGINT", o)[0]   # shutdown noise after our Ctrl+C is not a failure
            bad = re.search(r"Caught exception in launch|Traceback \(most recent call last\)|InvalidLaunchFileError|"
                            r"InvalidFrontendLaunchFileError|SubstitutionFailure|PackageNotFoundError|executable .* not found", o)
            if bad:
                problems.append((p, f"launch {f}", 1, o[-3500:]))
            report.append(f"  {p} launch {f}: " + ("FAILED to load" if bad else "loaded"))
    if problems:
        p, e, rc, o = problems[0]
        what = (f"`ros2 {e.replace('launch ', 'launch ' + p + ' ', 1)}` failed to load" if e.startswith("launch ")
                else f"package {p} is not usable by ROS" if e == "package"
                else (f"`ros2 run {p} {e[5:]}` uses {rc}% CPU while idle: a loop without a sleep or timer (busy loop). "
                      f"Use create_timer / create_wall_timer and spin, or block on input with a timeout") if e.startswith("busy ")
                else f"`ros2 run {p} {e}` exited with code {rc} right after start")
        print(f"FAIL at start check (ROS 2 {d}): {what}\n\n{o}\n\nAll executables and launch files:\n" + "\n".join(report))
        write_verdict(False, f"{p} {e} crashes at start", [{"severity": "error", "kind": "run", "message": f"ros2 run {p} {e} exited with code {rc}"}], "done", "active")
        return 1
    print(f"PASS (ROS 2 {d}): {len(targets)} package(s) built and started\n" + "\n".join(report) +
          f"\n\nRun one with: ./tools/ros2exec \"ros2 run <package> <executable>\"")
    write_verdict(True, f"{len(targets)} package(s) build and start on {d}", [], "done", "done", pkgs.get(targets[0]))
    return 0


def cmd_exec(a):
    d = distro_of(a.distro)
    box = box_for(d)
    src = "source install/setup.bash 2>/dev/null; " if os.path.exists(os.path.join(WS, "install", "setup.bash")) else ""
    cleanup = "" if a.keep else (
        "; for q in $(ps -eo pid=); do case \" $before \" in *\" $q \"*) continue;; esac; [ $q = $$ ] && continue; "
        "c=$({ tr '\\0' ' ' < /proc/$q/cmdline; } 2>/dev/null); case \"$c\" in *_ros2_daemon*|\"sleep infinity\"*|\"\") ;; "
        "*/ws/install/*|*ros2\\ *|*python3*|*/opt/ros/*) kill -9 $q 2>/dev/null;; esac; done")
    rc, out = in_box(box, d, f"before=$(ps -eo pid= | tr '\\n' ' '); cd /ws && {src}set -o pipefail && "
                             f"timeout -s KILL {a.timeout} bash -c {shlex.quote(a.command)} 2>&1 | tail -n 120; rc=$?"
                             f"{cleanup}; exit $rc", a.timeout + 60)
    print(out.rstrip())
    if rc == 137:
        print(f"\n(stopped after {a.timeout} seconds; the process was still running)")
        return 0
    return rc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("ref"); r.add_argument("action", choices=["search", "show"]); r.add_argument("query")
    r.add_argument("-k", type=int, default=8); r.add_argument("--max", type=int, default=14000); r.add_argument("--distro")
    c = sub.add_parser("check"); c.add_argument("packages", nargs="*"); c.add_argument("--distro")
    c.add_argument("--all", action="store_true", help="check every package, not only recently changed ones")
    e = sub.add_parser("exec"); e.add_argument("command"); e.add_argument("--timeout", type=int, default=20); e.add_argument("--distro")
    e.add_argument("--keep", action="store_true", help="leave processes the command started running")
    a = ap.parse_args()
    sys.exit({"ref": cmd_ref, "check": cmd_check, "exec": cmd_exec}[a.cmd](a))


if __name__ == "__main__":
    main()
