"""Build a ROS 2 package/node code dataset (chat JSONL) from official sources.

Sources (cloned under ./sources as <repo>-<branch>): ros2 examples, demos, documentation,
Nav2 (+tutorials, docs), MoveIt 2 (+tutorials), ros2_control (+controllers, demos).
Example kinds:
  package  - "create package X for <distro>"  -> every file of a small package + build commands
  file     - "write <file> for package X"     -> one node / launch / config / interface file
  doc      - "how do I <tutorial title>"      -> tutorial page or section converted to markdown
Identical content across distros is collapsed so it is not repeated 4 times.
"""
import difflib, hashlib, json, os, random, re, sys, collections
import xml.etree.ElementTree as ET

random.seed(7)
ROOT = os.path.dirname(os.path.abspath(__file__))                  # <repo>/dataset
REPO = os.path.dirname(ROOT)
SRC = os.environ.get("ROS2_SOURCES", os.path.join(ROOT, "sources"))   # filled by scripts/fetch_sources.sh
SYSTEM = "You are a ROS 2 expert who writes complete, buildable packages and nodes for the requested ROS 2 distribution."
NAMES = {"humble": "Humble", "jazzy": "Jazzy", "kilted": "Kilted", "lyrical": "Lyrical"}
# repo -> branch used for each distro (None = no source for that distro)
BR = {
    "examples": dict(humble="humble", jazzy="jazzy", kilted="kilted", lyrical="lyrical"),
    "demos": dict(humble="humble", jazzy="jazzy", kilted="kilted", lyrical="lyrical"),
    "ros2_documentation": dict(humble="humble", jazzy="jazzy", kilted="kilted", lyrical="lyrical"),
    "navigation2": dict(humble="humble", jazzy="jazzy", kilted="kilted", lyrical="lyrical"),
    "navigation2_tutorials": dict(humble="humble", jazzy="jazzy", kilted="kilted", lyrical="lyrical"),
    "docs.nav2.org": dict(humble=None, jazzy="jazzy", kilted=None, lyrical="lyrical"),
    "moveit2": dict(humble="humble", jazzy="jazzy", kilted="kilted", lyrical="main"),
    "moveit2_tutorials": dict(humble="humble", jazzy="main", kilted="main", lyrical="main"),
    "ros2_control": dict(humble="humble", jazzy="jazzy", kilted="kilted", lyrical="master"),
    "ros2_controllers": dict(humble="humble", jazzy="jazzy", kilted="kilted", lyrical="master"),
    "ros2_control_demos": dict(humble="humble", jazzy="jazzy", kilted="master", lyrical="master"),
}
CODE_REPOS = ["examples", "demos", "navigation2_tutorials", "ros2_control_demos", "moveit2_tutorials",
              "navigation2", "moveit2", "ros2_control", "ros2_controllers"]
DOC_DIRS = {"ros2_documentation": ["source"], "docs.nav2.org": [""], "moveit2_tutorials": ["doc"],
            "ros2_control": ["doc", "."], "ros2_controllers": ["doc", "."], "ros2_control_demos": ["doc", "."]}
TEXT_EXT = (".py", ".cpp", ".hpp", ".h", ".c", ".xml", ".cfg", ".yaml", ".yml", ".msg", ".srv", ".action",
            ".urdf", ".xacro", ".sdf", ".txt", ".json", ".toml")
SKIP_DIRS = {"test", "tests", ".git", "doc", "docs", "images", "media", "meshes", "maps", "worlds", "rviz", "resource",
             "benchmark", "benchmarks", "__pycache__"}
PKG_MAX, FILE_MAX, FILE_MIN, DOC_MAX, DOC_MIN = 20000, 14000, 200, 16000, 900
LANG = {".py": "python", ".cpp": "cpp", ".hpp": "cpp", ".h": "cpp", ".c": "c", ".xml": "xml", ".yaml": "yaml",
        ".yml": "yaml", ".urdf": "xml", ".xacro": "xml", ".sdf": "xml", ".txt": "cmake", ".cfg": "ini",
        ".json": "json", ".toml": "toml"}


def read(p):
    try:
        return open(p, encoding="utf-8").read()
    except Exception:
        return None


def strip_license(text, ext):
    """Drop a leading licence/copyright comment block."""
    lines = text.split("\n")
    if ext in (".py", ".txt", ".yaml", ".yml", ".cfg", ".msg", ".srv", ".action", ".toml"):
        i = 0
        shebang = [lines[0]] if lines and lines[0].startswith("#!") else []
        i = len(shebang)
        j = i
        while j < len(lines) and (lines[j].startswith("#") or (lines[j].strip() == "" and j + 1 < len(lines) and lines[j + 1].startswith("#"))):
            j += 1
        if re.search(r"copyright|licen[sc]e", "\n".join(lines[i:j]), re.I):
            return "\n".join(shebang + lines[j:]).lstrip("\n")
    elif ext in (".cpp", ".hpp", ".h", ".c"):
        m = re.match(r"\s*((//[^\n]*\n)+|/\*.*?\*/\s*\n)", text, re.S)
        if m and re.search(r"copyright|licen[sc]e", m.group(0), re.I):
            return text[m.end():].lstrip("\n")
    elif ext in (".xml", ".urdf", ".xacro", ".sdf"):
        m = re.search(r"<!--.*?-->\s*\n", text[:3000], re.S)
        if m and re.search(r"copyright|licen[sc]e", m.group(0), re.I):
            return text[:m.start()] + text[m.end():]
    return text


def pkg_info(pkg_dir):
    try:
        r = ET.parse(os.path.join(pkg_dir, "package.xml")).getroot()
    except Exception:
        return None
    name = (r.findtext("name") or "").strip()
    desc = " ".join("".join(r.find("description").itertext()).split()) if r.find("description") is not None else ""
    bt = r.findtext("export/build_type") or ""
    return dict(name=name, desc=desc, build_type=bt.strip())


def pkg_files(pkg_dir):
    out = []
    for dp, dn, fn in os.walk(pkg_dir):
        dn[:] = sorted(d for d in dn if d not in SKIP_DIRS and not d.startswith("."))
        if dp != pkg_dir and "package.xml" in fn:   # nested package
            dn[:] = []
            continue
        for f in sorted(fn):
            ext = os.path.splitext(f)[1]
            if ext not in TEXT_EXT or f in ("CHANGELOG.rst", "LICENSE.txt") or f.startswith("."):
                continue
            if ext == ".txt" and f != "CMakeLists.txt":
                continue
            p = os.path.join(dp, f)
            t = read(p)
            if t is None or not t.strip():
                continue
            out.append((os.path.relpath(p, pkg_dir), strip_license(t, ext).rstrip() + "\n"))
    return out


def fence(rel, text):
    ext = os.path.splitext(rel)[1]
    lang = "python" if rel.endswith(".launch.py") else LANG.get(ext, "")
    return f"**`{rel}`**\n```{lang}\n{text.rstrip()}\n```"


def executables(files):
    ex = []
    for rel, t in files:
        if rel == "setup.py":
            ex += re.findall(r"['\"]\s*([\w\-]+)\s*=\s*[\w\.]+:\w+['\"]", t)
        if rel == "CMakeLists.txt":
            ex += re.findall(r"add_executable\(\s*([\w\-]+)", t)
    return [e for e in dict.fromkeys(ex) if not e.startswith("$")]


def lang_of(info, files):
    if info["build_type"] == "ament_python" or any(r == "setup.py" for r, _ in files):
        return "Python"
    if any(r.endswith((".cpp", ".hpp")) for r, _ in files):
        return "C++"
    if any(r.endswith((".msg", ".srv", ".action")) for r, _ in files):
        return "interface"
    return "ament_cmake"


def build_cmds(info, files):
    name = info["name"]
    ex = executables(files)
    launches = [r for r, _ in files if "launch" in r and r.endswith((".py", ".xml", ".yaml"))]
    s = f"Build and run:\n```bash\ncd ~/ros2_ws\ncolcon build --packages-select {name}\nsource install/setup.bash\n"
    for e in ex[:3]:
        s += f"ros2 run {name} {e}\n"
    for l in launches[:2]:
        s += f"ros2 launch {name} {os.path.basename(l)}\n"
    return s + "```"


def file_hint(rel, text):
    """A short description of what the file contains, derived from the code itself."""
    bits = []
    m = re.search(r'^\s*(?:"""|\'\'\')(.+?)(?:"""|\'\'\')', text, re.S)
    if m and len(m.group(1).strip()) > 15:
        bits.append(" ".join(m.group(1).split())[:300])
    cls = re.findall(r"^class\s+(\w+)\s*(?:\(([^)]*)\))?", text, re.M) if rel.endswith(".py") else \
        re.findall(r"^class\s+(\w+)\s*(?::\s*public\s+([\w:<>]+))?", text, re.M)
    if cls:
        bits.append("It defines " + ", ".join(f"`{c}`" + (f" (extends `{b.strip()}`)" if b.strip() else "") for c, b in cls[:4]) + ".")
    feats = []
    for pat, label in [(r"create_publisher|create_publisher<", "a publisher"), (r"create_subscription", "a subscription"),
                       (r"create_service", "a service server"), (r"create_client", "a service client"),
                       (r"ActionServer|create_server", "an action server"), (r"ActionClient|create_client<.*action", "an action client"),
                       (r"create_timer|create_wall_timer", "a timer"), (r"declare_parameter", "parameters"),
                       (r"LifecycleNode", "a lifecycle node"), (r"RCLCPP_COMPONENTS_REGISTER_NODE|ComposableNode", "composable nodes"),
                       (r"TransformBroadcaster", "a TF broadcaster"), (r"TransformListener", "a TF listener"),
                       (r"hardware_interface::", "a ros2_control hardware interface"), (r"controller_interface::", "a ros2_control controller"),
                       (r"MoveGroupInterface|moveit::", "the MoveIt API"), (r"nav2_core::|BasicNavigator|NavigateToPose", "the Nav2 API"),
                       (r"PLUGINLIB_EXPORT_CLASS", "a pluginlib export")]:
        if re.search(pat, text):
            feats.append(label)
    if feats:
        bits.append("It uses " + ", ".join(feats[:6]) + ".")
    if rel.endswith((".launch.py", ".launch.xml", ".launch.yaml")) or "/launch/" in "/" + rel:
        nodes = re.findall(r"executable\s*=\s*['\"]([\w\-\.]+)['\"]", text) + re.findall(r'exec="([\w\-\.]+)"', text)
        if nodes:
            bits.append("It launches " + ", ".join(f"`{n}`" for n in dict.fromkeys(nodes[:6])) + ".")
    return " ".join(bits)


def is_interesting(rel, text):
    if rel in ("package.xml", "CMakeLists.txt", "setup.py", "setup.cfg"):
        return False
    if rel.endswith((".msg", ".srv", ".action")):
        return True
    return FILE_MIN <= len(text) <= FILE_MAX


CORE_REPOS = {"navigation2", "moveit2", "ros2_control", "ros2_controllers"}


def keep_core(rel, text):
    """Library repos: keep launch files, configs, interfaces, python nodes, plugins and examples; drop internals."""
    low = rel.lower()
    if rel.endswith((".msg", ".srv", ".action", ".yaml", ".yml", ".xacro", ".urdf")) or "launch" in low:
        return True
    if rel.endswith(".xml"):
        return "plugin" in low or "behavior_tree" in low or "<class " in text or "<root" in text
    if rel.endswith(".py"):
        return "rclpy" in text or "launch" in text
    if rel.endswith(".cpp"):
        return ("PLUGINLIB_EXPORT_CLASS" in text or "RCLCPP_COMPONENTS_REGISTER_NODE" in text
                or "int main(" in text or any(k in low for k in ("example", "demo", "tutorial")))
    return False


PKG_Q = ["Create a ROS 2 {D} {lang} package named `{name}`. {desc}",
         "I'm on ROS 2 {D}. Write the complete `{name}` package ({lang}): {desc}",
         "Write every file needed for a ROS 2 {D} package called `{name}`. {desc}",
         "Generate a buildable ROS 2 {D} {lang} package `{name}`. {desc}"]
FILE_Q = ["For ROS 2 {D}, write `{rel}` in the `{name}` package. {hint}",
          "I'm using ROS 2 {D}. Write the file `{rel}` for the package `{name}` ({desc}). {hint}",
          "Write `{rel}` for a ROS 2 {D} package named `{name}`. {hint}"]
SKEL_Q = ["Write the `package.xml` and build files for the ROS 2 {D} {lang} package `{name}`. {desc}",
          "What do `package.xml` and the build configuration look like for the `{name}` package on ROS 2 {D}? {desc}"]
DOC_Q = ["How do I do this in ROS 2 {D}: {title}?", "Walk me through \"{title}\" for ROS 2 {D}.",
         "ROS 2 {D}: {title}. Show the steps and code.", "Explain {title} in ROS 2 {D}, with the code and commands."]

# ---- collect raw items: key -> {distro: (kind, question-fields, answer)} ----
items = collections.defaultdict(dict)


def add(key, distro, kind, fields, answer, origin):
    items[key][distro] = (kind, fields, answer, origin)


for repo in CODE_REPOS:
    for d, br in BR[repo].items():
        base = os.path.join(SRC, f"{repo}-{br}") if br else None
        if not base or not os.path.isdir(base):
            continue
        for dp, dn, fn in os.walk(base):
            dn[:] = [x for x in dn if x != ".git"]
            if "package.xml" not in fn:
                continue
            info = pkg_info(dp)
            if not info or not info["name"]:
                continue
            files = pkg_files(dp)
            if not files:
                continue
            lang = lang_of(info, files)
            desc = info["desc"] or f"It is part of {repo}."
            relpkg = os.path.relpath(dp, base)
            total = sum(len(t) for _, t in files)
            origin = f"{repo}/{relpkg}"
            common = dict(name=info["name"], desc=desc, lang=lang)
            if total <= PKG_MAX and len(files) <= 25:
                tree = "\n".join(f"{info['name']}/{r}" for r, _ in files)
                ans = f"Package layout:\n```\n{tree}\n```\n\n" + "\n\n".join(fence(r, t) for r, t in files) + "\n\n" + build_cmds(info, files)
                add(("pkg", repo, relpkg), d, "package", common, ans, origin)
            else:
                skel = [(r, t) for r, t in files if r in ("package.xml", "CMakeLists.txt", "setup.py", "setup.cfg")]
                if skel and sum(len(t) for _, t in skel) <= FILE_MAX:
                    add(("skel", repo, relpkg), d, "skeleton", common,
                        "\n\n".join(fence(r, t) for r, t in skel) + "\n\n" + build_cmds(info, files), origin)
            # per-file examples (for small packages too: teaches single-file requests)
            for r, t in files:
                if not is_interesting(r, t):
                    continue
                if repo in CORE_REPOS and not keep_core(r, t):
                    continue
                hint = file_hint(r, t)
                if r.endswith((".yaml", ".yml", ".xml", ".urdf", ".xacro", ".json", ".cfg", ".sdf", ".toml")) and not ("launch" in r):
                    if len(t) < 300:
                        continue
                    hint = hint or "It is the configuration/description file used by this package."
                add(("file", repo, relpkg, r), d, "file", dict(common, rel=r, hint=hint), fence(r, t), origin + "/" + r)


# ---- docs ----
def rst_to_md(t):
    t = re.sub(r"^\.\. (redirect-from|_[^\n]*:|contents|toctree)::?[^\n]*\n(?:[ \t]+[^\n]*\n|\n(?=[ \t]))*", "", t, flags=re.M)
    lines, out, i = t.split("\n"), [], 0
    while i < len(lines):
        l = lines[i]
        m = re.match(r"^(\s*)\.\. (?:code-block|code|sourcecode)::\s*(\S*)", l)
        lit = re.match(r"^(\s*)\.\. literalinclude::\s*(\S+)", l)
        if m or (l.rstrip().endswith("::") and not l.strip().startswith("..") and i + 1 < len(lines) and lines[i + 1].strip() == ""):
            ind = len(m.group(1)) if m else len(l) - len(l.lstrip())
            lang = (m.group(2) if m else "") or ""
            lang = {"console": "bash", "C++": "cpp", "c++": "cpp"}.get(lang, lang)
            if not m:
                out.append(l.rstrip()[:-1] if not l.rstrip().endswith(" ::") else l.rstrip()[:-3])
            i += 1
            while i < len(lines) and (lines[i].strip() == "" or re.match(r"^\s+:[\w-]+:", lines[i])):
                i += 1
            block = []
            while i < len(lines) and (lines[i].strip() == "" or len(lines[i]) - len(lines[i].lstrip()) > ind):
                block.append(lines[i]); i += 1
            while block and not block[-1].strip():
                block.pop()
            if block:
                mi = min(len(b) - len(b.lstrip()) for b in block if b.strip())
                out += [" " * ind + f"```{lang}"] + [" " * ind + b[mi:] if b.strip() else "" for b in block] + [" " * ind + "```", ""]
            continue
        if lit:
            out.append(f"(see `{lit.group(2)}`)"); i += 1
            while i < len(lines) and re.match(r"^\s+:[\w-]+:", lines[i]):
                i += 1
            continue
        if i + 1 < len(lines) and re.fullmatch(r"([=\-~^\"#*+])\1{2,}", lines[i + 1].strip() or "x") and l.strip() and len(lines[i + 1].strip()) >= len(l.strip()) - 1:
            lvl = {"=": "#", "#": "#", "*": "#", "-": "##", "^": "###", "~": "###", '"': "####", "+": "####"}[lines[i + 1].strip()[0]]
            out.append(f"{lvl} {l.strip()}"); i += 2
            continue
        if re.fullmatch(r"([=\-~^\"#*+])\1{2,}", l.strip() or "x"):
            i += 1
            continue
        g = re.match(r"^(\s*)\.\. (?:group-tab|tab)::\s*(.+)", l)
        if g:
            out.append(f"{g.group(1)}**{g.group(2).strip()}**"); i += 1
            continue
        if re.match(r"^\s*\.\. (tabs|image|figure|raw|youtube|only|include|spelling)::", l):
            i += 1
            while i < len(lines) and re.match(r"^\s+:[\w-]+:", lines[i]):
                i += 1
            continue
        a = re.match(r"^(\s*)\.\. (note|warning|tip|important|attention|caution|hint)::\s*(.*)", l)
        if a:
            out.append(f"{a.group(1)}**{a.group(2).capitalize()}:** {a.group(3)}".rstrip()); i += 1
            continue
        out.append(l); i += 1
    t = "\n".join(out)
    t = re.sub(r":(?:doc|ref|term|download)[^:`]*:`([^`<]+?)\s*<[^`>]+>`", r"\1", t)
    t = re.sub(r":(?:doc|ref|term|download)[^:`]*:`([^`]+)`", lambda m: m.group(1).split("/")[-1].replace("-", " "), t)
    t = re.sub(r":(?:kbd|guilabel|file|code|command|program|envvar)[^:`]*:`([^`]+)`", r"`\1`", t)
    t = re.sub(r"`([^`<]+?)\s*<(https?://[^`>]+)>`__?", r"[\1](\2)", t)
    t = re.sub(r"(?<!`)``(?!`)([^`\n]+?)``(?!`)", r"`\1`", t)
    t = re.sub(r"^\.\. _[^\n]*:\s*\n", "", t, flags=re.M)
    t = re.sub(r"^\.\. \|[^\n]*\n", "", t, flags=re.M)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def split_sections(md):
    """-> (title, [(section_title, text)])"""
    m = re.search(r"^# (.+)$", md, re.M)
    title = m.group(1).strip() if m else None
    parts = re.split(r"^(## .+)$", md, flags=re.M)
    secs = []
    for k in range(1, len(parts), 2):
        secs.append((parts[k][3:].strip(), parts[k] + parts[k + 1]))
    return title, secs


DOC_SKIP = re.compile(r"(^|/)(Releases|_internal|The-ROS2-Project|Contributing|Citations|Contact|Glossary|Related-Projects|"
                      r"Package-Docs|index|Marketing|release_notes|migration|CHANGELOG|README|roadmap|about|commander_api|"
                      r"getting_started|build_instructions|development_guides)", re.I)
for repo, subs in DOC_DIRS.items():
    for d, br in BR[repo].items():
        base = os.path.join(SRC, f"{repo}-{br}") if br else None
        if not base or not os.path.isdir(base):
            continue
        seen = set()
        for sub in subs:
            top = os.path.join(base, sub)
            for dp, dn, fn in os.walk(top):
                dn[:] = [x for x in dn if x not in (".git", "_build", "node_modules")]
                for f in fn:
                    if not f.endswith(".rst"):
                        continue
                    p = os.path.join(dp, f)
                    rel = os.path.relpath(p, base)
                    if p in seen or DOC_SKIP.search(rel):
                        continue
                    seen.add(p)
                    raw = read(p)
                    if not raw or "```" in raw:
                        continue
                    md = rst_to_md(raw)
                    for ph in ("{REPOS_FILE_BRANCH}", "{DISTRO}", "{GIT_BRANCH}"):
                        md = md.replace(ph, d)
                    md = md.replace("{DISTRO_TITLE}", NAMES[d]).replace("{DISTRO_TITLE_FULL}", NAMES[d])
                    if "```" not in md:      # keep only pages that contain code/commands
                        continue
                    title, secs = split_sections(md)
                    if not title or len(title) > 120:
                        continue
                    if DOC_MIN <= len(md) <= DOC_MAX:
                        add(("doc", repo, rel), d, "doc", dict(title=title), md, f"{repo}/{rel}")
                    elif len(md) > DOC_MAX:
                        for st, body in secs:
                            if DOC_MIN <= len(body) <= DOC_MAX and "```" in body and st.lower() not in ("summary", "next steps", "background", "prerequisites", "related content"):
                                add(("doc", repo, rel, st), d, "doc", dict(title=f"{title} — {st}"), body.strip(), f"{repo}/{rel}#{st}")

# ---- retrieval corpus: every item for every distro (no collapsing), used by the RAG index ----
with open(os.path.join(REPO, "rag", "corpus.jsonl"), "w") as fc:
    nc = 0
    for key, per in items.items():
        for d, (kind, fields, ans, origin) in per.items():
            title = {"package": "Package `{name}` ({lang}): {desc}", "skeleton": "Build files of package `{name}` ({lang}): {desc}",
                     "file": "`{rel}` in package `{name}`: {hint}", "doc": "{title}"}[kind].format(**fields)
            fc.write(json.dumps({"id": f"{d}:{'/'.join(map(str, key))}", "distro": d, "kind": kind, "origin": origin,
                                 "title": " ".join(title.split()), "text": ans}, ensure_ascii=False) + "\n")
            nc += 1
print("rag corpus documents:", nc)

# ---- collapse identical answers across distros, emit examples ----
rows, stats = [], collections.Counter()
for key, per in items.items():
    groups, reps = collections.defaultdict(list), []
    for d, (kind, fields, ans, origin) in sorted(per.items()):
        for h, ref in reps:
            if ref == ans or (abs(len(ref) - len(ans)) < 0.1 * len(ans) and
                              difflib.SequenceMatcher(None, ref.split("\n"), ans.split("\n"), autojunk=False).ratio() >= 0.93):
                groups[h].append(d)
                break
        else:
            h = hashlib.sha1(ans.encode()).hexdigest(); reps.append((h, ans)); groups[h].append(d)
    for h, ds in groups.items():
        kind0 = per[ds[0]][0]
        n_pick = 2 if kind0 in ("package", "doc") else 1     # same content on several distros: 1-2 copies
        pick = random.sample(ds, min(len(ds), n_pick))
        for d in pick:
            kind, fields, ans, origin = per[d]
            tpl = random.choice({"package": PKG_Q, "skeleton": SKEL_Q, "file": FILE_Q, "doc": DOC_Q}[kind])
            q = " ".join(tpl.format(D=NAMES[d], **fields).split())
            if len(ds) > 1 and kind != "doc" and random.random() < 0.3:
                ans = ans + f"\n\nThis is the same on ROS 2 {', '.join(NAMES[x] for x in sorted(ds))}."
            rows.append({"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": q},
                                      {"role": "assistant", "content": ans}],
                         "kind": kind, "distro": d, "origin": origin, "group": "/".join(map(str, key)),
                         "version_specific": len(groups) > 1})
            stats[(kind, d)] += 1

# split by group so the same file never lands in both train and eval
gs = sorted({r["group"] for r in rows}); random.shuffle(gs)
ev = set(gs[: max(50, len(gs) // 40)])
random.shuffle(rows)
out = os.path.join(ROOT, "out"); os.makedirs(out, exist_ok=True)
n = {"train": 0, "eval": 0}; chars = 0
with open(f"{out}/train.jsonl", "w") as ft, open(f"{out}/eval.jsonl", "w") as fe:
    for r in rows:
        which = "eval" if r["group"] in ev else "train"
        (fe if which == "eval" else ft).write(json.dumps(r, ensure_ascii=False) + "\n")
        n[which] += 1; chars += sum(len(m["content"]) for m in r["messages"])
print("examples:", n, "| approx tokens:", f"{chars/3.6/1e6:.1f}M", "| version-specific:", sum(r["version_specific"] for r in rows))
tab = collections.defaultdict(dict)
for (k, d), c in stats.items():
    tab[k][d] = c
for k in tab:
    print(f"  {k:9s}", {d: tab[k].get(d, 0) for d in NAMES}, "total", sum(tab[k].values()))
byrepo = collections.Counter(r["origin"].split("/")[0] for r in rows)
print("  by source:", dict(byrepo.most_common()))
