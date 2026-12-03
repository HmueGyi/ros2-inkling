#!/usr/bin/env python3
"""ros2gen: retrieval-augmented ROS 2 package generator with a build-and-fix loop.

  ros2gen.py search --distro jazzy "lifecycle node python"
  ros2gen.py gen    --distro jazzy "Create a Python package with a talker that publishes String on /chatter at 2 Hz"
  ros2gen.py bench  tasks.jsonl --distro jazzy [--no-rag]

How `gen` works:
  1. find the best-matching official examples/tutorials for that ROS 2 distro (BM25 over corpus.jsonl)
  2. ask the model (OpenAI-compatible endpoint, e.g. vLLM) for the complete package, with those examples as context
  3. write the files into a workspace and run `colcon build` inside the ros:<distro> Docker image
  4. start each executable for a few seconds to catch crashes at startup
  5. on any failure, send the error output back to the model and apply its corrected files (up to --fix rounds)

Python standard library only. Needs Docker on this machine.
"""
import argparse, collections, json, math, os, re, shlex, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.environ.get("ROS2GEN_CORPUS", os.path.join(HERE, "corpus.jsonl"))
API = os.environ.get("ROS2GEN_API", "http://localhost:8000/v1")
API_KEY = os.environ.get("ROS2GEN_API_KEY", "")
MODEL = os.environ.get("ROS2GEN_MODEL")
if not MODEL:
    try:
        headers = {"Authorization": f"Bearer {API_KEY}"} if API_KEY else {}
        req = urllib.request.Request(API + "/models", headers=headers)
        MODEL = json.load(urllib.request.urlopen(req, timeout=5))["data"][0]["id"]
    except Exception:
        MODEL = "thinkingmachines/Inkling-2-Mini"
WS_ROOT = os.environ.get("ROS2GEN_WS", os.path.expanduser("~/ros2gen_ws"))
DISTROS = ["humble", "jazzy", "kilted", "lyrical"]

# ----------------------------------------------------------------------------- retrieval
STOP = set("a an the of to in for and or with on at is are be it this that as by from into your you i we my me "
           "ros ros2 create write make package node please using use need want should will can".split())


def toks(text):
    out = []
    for w in re.findall(r"[A-Za-z_][A-Za-z0-9_]*|\d+", text):
        lw = w.lower()
        out.append(lw)
        parts = [p for p in re.split(r"_|(?<=[a-z0-9])(?=[A-Z])", w) if p]
        if len(parts) > 1:
            out += [p.lower() for p in parts]
    return [t for t in out if t not in STOP and len(t) > 1]


class Index:
    """BM25 over the documents of one distro. Title terms count three times."""

    def __init__(self, distro):
        self.docs = [d for d in (json.loads(l) for l in open(CORPUS)) if d["distro"] == distro]
        self.tf, self.len, df = [], [], collections.Counter()
        for d in self.docs:
            c = collections.Counter(toks(d["title"]) * 3 + toks(d["origin"]) * 2 + toks(d["text"]))
            self.tf.append(c); self.len.append(sum(c.values())); df.update(c.keys())
        n = len(self.docs)
        self.avg = sum(self.len) / max(n, 1)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, query, k=8, kinds=None):
        q = collections.Counter(toks(query))
        scored = []
        for i, c in enumerate(self.tf):
            if kinds and self.docs[i]["kind"] not in kinds:
                continue
            s = 0.0
            for t in q:
                f = c.get(t)
                if f:
                    s += self.idf[t] * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * self.len[i] / self.avg))
            if s > 0:
                scored.append((s, i))
        scored.sort(reverse=True)
        return [(s, self.docs[i]) for s, i in scored[:k]]


def retrieve(index, query, budget=26000, per_doc=8000):
    """Pick a mixed set of references: packages first, then files and tutorials, within a character budget."""
    picked, used, seen_pkg = [], 0, set()
    pools = [index.search(query, 3, {"package"}), index.search(query, 3, {"doc"}),
             index.search(query, 6, {"file", "skeleton"})]
    order = [x for trio in zip(*[p + [None] * 6 for p in pools]) for x in trio if x]
    for s, d in order:
        pkg = d["origin"].split("#")[0]
        base = "/".join(pkg.split("/")[:3])
        if d["id"] in {p["id"] for p in picked} or (d["kind"] != "doc" and base in seen_pkg and d["kind"] != "file"):
            continue
        text = d["text"] if len(d["text"]) <= per_doc else d["text"][:per_doc] + "\n... (truncated)"
        if used + len(text) > budget:
            continue
        picked.append(dict(d, text=text, score=round(s, 1))); used += len(text)
        if d["kind"] == "package":
            seen_pkg.add(base)
    return picked


# ----------------------------------------------------------------------------- model
def chat(messages, max_tokens=6000, effort="low", temperature=0.2):
    body = json.dumps({"model": MODEL, "messages": messages, "max_tokens": max_tokens, "temperature": temperature,
                       "reasoning_effort": effort}).encode()
    headers = {"Content-Type": "application/json"}
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"
    req = urllib.request.Request(API + "/chat/completions", body, headers)
    t = time.time()
    try:
        r = json.load(urllib.request.urlopen(req, timeout=1800))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"model endpoint returned {e.code}: {e.read().decode()[:500]}")
    u = r.get("usage", {})
    return r["choices"][0]["message"]["content"] or "", dict(seconds=round(time.time() - t, 1),
                                                           prompt_tokens=u.get("prompt_tokens"), completion_tokens=u.get("completion_tokens"))


def keywords(request):
    """Ask the model for the technical search terms behind a request (plain wording alone retrieves poorly)."""
    try:
        text, _ = chat([{"role": "user", "content":
                         "List up to 8 search keywords for finding ROS 2 example code for the request below: ROS 2 concepts "
                         "(e.g. lifecycle, action server, composable, QoS), API or class names, package names and message types. "
                         "Reply with one comma-separated line and nothing else.\n\nRequest: " + request}],
                       max_tokens=600, effort="none", temperature=0.0)
        kws = [k.strip(" `.\n") for k in text.strip().split("\n")[-1].split(",")]
        return [k for k in kws if 1 < len(k) < 40][:8]
    except Exception:
        return []


SYSTEM = """You are a ROS 2 {D} expert. You write complete packages that build with colcon on ROS 2 {D} without edits.

Output format, exactly:
PACKAGE: <package_name>
=== FILE: <path relative to the package root> ===
```<language>
<full file content>
```
(repeat the FILE block for every file)
=== END ===
After === END === you may add at most five short lines of usage notes.

Rules:
- Give every file in full. Never use placeholders or "...".
- package.xml uses format 3 and lists every dependency the code imports or links.
- Python packages (ament_python): include package.xml, setup.py, setup.cfg, resource/<package_name> (an empty file),
  <package_name>/__init__.py (empty) and the node modules; register each node in console_scripts.
- C++ packages (ament_cmake): include package.xml, CMakeLists.txt and the sources; install targets to lib/${{PROJECT_NAME}}.
- Install launch/ and config/ directories when you add them.
- Use only APIs that exist in ROS 2 {D}. The reference material below is from the official {D} sources; prefer its patterns.
- An empty file is written as an empty code block."""


def parse_files(text):
    m = re.search(r"^PACKAGE:\s*`?([A-Za-z][A-Za-z0-9_]*)`?", text, re.M)
    files = {}
    for path, body in re.findall(r"={2,} *FILE: *`?([^\n`=]+?)`? *(?:={2,})?[ \t]*\n+```[^\n]*\n(.*?)\n?```", text, re.S):
        path = path.strip().lstrip("./")
        if path.startswith("/") or ".." in path.split("/"):
            continue
        files[path] = body if body.endswith("\n") or body == "" else body + "\n"
    return (m.group(1) if m else None), files


# ----------------------------------------------------------------------------- build sandbox
def sh(cmd, timeout=3600):
    p = subprocess.run(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=timeout)
    return p.returncode, p.stdout


def builder(distro):
    """A long-lived container per distro, so apt/rosdep installs are reused between runs."""
    name = f"ros2gen-{distro}"
    root = os.path.join(WS_ROOT, distro); os.makedirs(root, exist_ok=True)
    rc, out = sh(f"docker ps -q -f name=^{name}$")
    if not out.strip() and sh(f"docker start {name}")[0] == 0:      # stopped (e.g. after a reboot): reuse it
        return name
    if not out.strip():
        sh(f"docker rm -f {name}")
        rc, out = sh(f"docker run -d --name {name} --network host -v {shlex.quote(root)}:/ws ros:{distro}-ros-base sleep infinity")
        if rc:
            raise RuntimeError("could not start build container: " + out[-400:])
        print(f"[setup] preparing {name} (apt update, rosdep update) ...", flush=True)
        rc, out = sh(f"docker exec {name} bash -c 'apt-get update -qq && rosdep update --rosdistro {distro} 2>&1 | tail -2'")
        if rc:
            print("[setup] warning:", out[-300:])
    return name


def in_box(box, distro, script, timeout=3600):
    full = f"source /opt/ros/{distro}/setup.bash; {script}"
    try:
        return sh(f"docker exec {box} bash -c {shlex.quote(full)}", timeout)
    except subprocess.TimeoutExpired:
        return 124, "timed out"


def build_and_check(box, distro, run, pkg):
    ws = f"/ws/{run}"
    rc, dep = in_box(box, distro, f"cd {ws} && rosdep install --from-paths src --ignore-src -y -r --rosdistro {distro} 2>&1 | tail -15")
    rc, out = in_box(box, distro, f"cd {ws} && rm -rf build install log && set -o pipefail && "
                                  f"colcon build --event-handlers console_cohesion+ 2>&1 | tail -n 160")
    if rc != 0:
        unresolved = "\n".join(l for l in dep.split("\n") if "Cannot locate rosdep" in l or "ERROR" in l)
        return False, "build", (unresolved + "\n" + out).strip()[-7000:], []
    rc, exes = in_box(box, distro, f"cd {ws} && source install/setup.bash && ros2 pkg executables {pkg}")
    exes = [l.split()[1] for l in exes.strip().split("\n") if len(l.split()) == 2 and l.split()[0] == pkg]
    for e in exes[:4]:
        # still running after 6 s (killed, rc 137) or clean exit = fine; early non-zero exit = crash at startup
        rc, out = in_box(box, distro, f"cd {ws} && source install/setup.bash && set -o pipefail && "
                                      f"timeout -s KILL 6 ros2 run {pkg} {e} 2>&1 | tail -n 40", 120)
        crashed = rc in (126, 127, 134, 139) or re.search(
            r"Traceback \(most recent call last\)|terminate called|Segmentation fault|symbol lookup error|"
            r"ModuleNotFoundError|ImportError|No executable found|cannot open shared object", out)
        # a non-zero exit without a crash signature is usually a usage message (e.g. a client that needs arguments)
        if rc not in (0, 137) and crashed:
            return False, f"run:{e}", f"`ros2 run {pkg} {e}` exited with code {rc} right after start:\n{out[-5000:]}", exes
    return True, "ok", "", exes


def write_files(distro, run, pkg, files):
    base = os.path.join(WS_ROOT, distro, run, "src", pkg)
    for path, body in files.items():
        p = os.path.join(base, path); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w").write(body)
    return base


# ----------------------------------------------------------------------------- generate
def generate(request, distro, use_rag=True, fix_rounds=3, effort="low", index=None, quiet=False):
    def say(*a):
        if not quiet:
            print(*a, flush=True)
    D = distro.capitalize()
    refs = []
    if use_rag:
        index = index or Index(distro)
        kws = keywords(request)
        refs = retrieve(index, request + " " + " ".join(kws * 3))
        say(f"[retrieve] keywords: {', '.join(kws)}")
        say(f"[retrieve] {len(refs)} references for {D}:")
        for r in refs:
            say(f"    {r['score']:6.1f}  {r['kind']:8s} {r['origin']}")
    ctx = "".join(f"\n\n--- Reference {i+1} ({r['kind']}, {r['origin']}): {r['title'][:200]} ---\n{r['text']}" for i, r in enumerate(refs))
    system = SYSTEM.format(D=D)
    user = f"Request (ROS 2 {D}): {request}" + (f"\n\nReference material from the official ROS 2 {D} sources:{ctx}" if refs else "")
    log = dict(request=request, distro=distro, rag=use_rag, references=[r["id"] for r in refs], rounds=[])
    t0 = time.time()
    text, usage = chat([{"role": "system", "content": system}, {"role": "user", "content": user}], effort=effort)
    pkg, files = parse_files(text)
    say(f"[generate] {usage['completion_tokens']} tokens in {usage['seconds']}s -> package {pkg}, {len(files)} files")
    run = time.strftime("%Y%m%d-%H%M%S") + ("-rag" if use_rag else "-plain")
    result = dict(success=False, stage="parse", package=pkg, files=sorted(files), run=run)
    if not pkg or "package.xml" not in files:
        log["rounds"].append(dict(stage="parse", usage=usage)); log.update(result, raw=text[:3000], seconds=round(time.time() - t0))
        d = os.path.join(WS_ROOT, distro, run); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "raw_reply.txt"), "w").write(text)
        say(f"[fail] the model did not return a package in the expected format (reply saved to {d}/raw_reply.txt)")
        return log
    box = builder(distro)
    path = write_files(distro, run, pkg, files)
    for rnd in range(fix_rounds + 1):
        ok, stage, err, exes = build_and_check(box, distro, run, pkg)
        log["rounds"].append(dict(stage=stage, ok=ok, usage=usage, error=err[-1500:]))
        say(f"[check {rnd}] {'PASS' if ok else 'FAIL at ' + stage}" + (f"  executables: {', '.join(exes)}" if ok and exes else ""))
        if ok or rnd == fix_rounds:
            break
        say("    " + "\n    ".join(err.strip().split("\n")[-8:]))
        cur = "\n".join(f"=== FILE: {p} ===\n```\n{b}```" for p, b in sorted(files.items()))
        fix = (f"Request (ROS 2 {D}): {request}\n\nYou wrote the package `{pkg}` below, and it failed at the {stage.split(':')[0]} step.\n\n"
               f"Current files:\n{cur}\n\nError output:\n```\n{err}\n```\n\n"
               f"Fix the problem. Reply in the same format (PACKAGE line, FILE blocks, === END ===) with the complete "
               f"content of every file you change or add. Unchanged files can be left out." +
               (f"\n\nReference material from the official ROS 2 {D} sources:{ctx[:12000]}" if refs else ""))
        text, usage = chat([{"role": "system", "content": system}, {"role": "user", "content": fix}], effort=effort)
        _, new = parse_files(text)
        say(f"[fix {rnd+1}] {usage['completion_tokens']} tokens in {usage['seconds']}s -> {len(new)} files changed: {', '.join(sorted(new))}")
        if not new:
            break
        files.update(new); write_files(distro, run, pkg, new)
    log.update(success=ok, stage=stage, package=pkg, files=sorted(files), executables=exes, run=run, path=path,
               fixes=len(log["rounds"]) - 1, seconds=round(time.time() - t0))
    json.dump(log, open(os.path.join(WS_ROOT, distro, run, "result.json"), "w"), indent=1)
    say(f"[done] {'SUCCESS' if ok else 'FAILED'} after {log['fixes']} fix round(s), {log['seconds']}s. Package at {path}")
    if ok:
        say(f"       try it: docker exec -it ros2gen-{distro} bash -c 'source /ws/{run}/install/setup.bash && ros2 run {pkg} {exes[0] if exes else '<executable>'}'")
    return log


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search"); s.add_argument("query"); s.add_argument("--distro", default="jazzy", choices=DISTROS); s.add_argument("-k", type=int, default=8)
    g = sub.add_parser("gen"); g.add_argument("request"); g.add_argument("--distro", default="jazzy", choices=DISTROS)
    g.add_argument("--no-rag", action="store_true"); g.add_argument("--fix", type=int, default=3); g.add_argument("--effort", default="low")
    b = sub.add_parser("bench"); b.add_argument("tasks"); b.add_argument("--distro", default=None, choices=DISTROS)
    b.add_argument("--no-rag", action="store_true"); b.add_argument("--fix", type=int, default=3); b.add_argument("--effort", default="low")
    b.add_argument("--out", default=None)
    a = ap.parse_args()
    if a.cmd == "search":
        for sc, d in Index(a.distro).search(a.query, a.k):
            print(f"{sc:6.1f}  {d['kind']:8s} {d['origin']}\n        {d['title'][:140]}")
    elif a.cmd == "gen":
        r = generate(a.request, a.distro, not a.no_rag, a.fix, a.effort)
        sys.exit(0 if r["success"] else 1)
    else:
        tasks = [json.loads(l) for l in open(a.tasks) if l.strip()]
        out = a.out or f"bench_{'plain' if a.no_rag else 'rag'}_{time.strftime('%H%M%S')}.jsonl"
        idx = {}
        res = []
        for i, t in enumerate(tasks):
            d = a.distro or t.get("distro", "jazzy")
            if not a.no_rag and d not in idx:
                idx[d] = Index(d)
            print(f"\n===== task {i+1}/{len(tasks)} [{d}] {t['request'][:90]}", flush=True)
            try:
                r = generate(t["request"], d, not a.no_rag, a.fix, a.effort, idx.get(d))
            except Exception as e:
                r = dict(success=False, stage="error", error=str(e)[:500], request=t["request"], distro=d, fixes=0)
                print("[error]", e)
            res.append(r); open(out, "a").write(json.dumps(r) + "\n")
        n = len(res); ok = sum(r["success"] for r in res); first = sum(r["success"] and r.get("fixes", 0) == 0 for r in res)
        print(f"\n===== {'plain' if a.no_rag else 'RAG'}: {ok}/{n} packages build and start; {first}/{n} on the first try. Details in {out}")


if __name__ == "__main__":
    main()
