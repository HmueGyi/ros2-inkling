"""Q&A dataset from https://github.com/ros2/ros2/releases (fetched 2026-11-27 via GitHub API)."""
import json, re, random, collections, datetime
random.seed(1)
SRC = "https://github.com/ros2/ros2/releases"
SYSTEM = "You are a helpful assistant with expertise in ROS 2 (Robot Operating System)."
FETCHED = "November 27, 2026"

def fmt(iso):
    d = datetime.date.fromisoformat(iso[:10]); return d.strftime("%B %-d, %Y")

def ask(q, a, cat, tag=None):
    return {"messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": q},
                         {"role": "assistant", "content": a}],
            "category": cat, "source": SRC + (f"/tag/{tag}" if tag else "")}

PLAT = [(r"windows-?(release|debug)?-?(amd64|AMD64)", lambda m: f"Windows {('('+m.group(1)+') ') if m.group(1) else ''}x86_64"),
        (r"macos-amd64", lambda m: "macOS x86_64"),
        (r"(centos|rhel\d*)-(amd64|x86_64)", lambda m: f"{m.group(1).upper().replace('CENTOS','CentOS').replace('RHEL','RHEL ')} x86_64".replace("RHEL  ", "RHEL ").strip()),
        (r"ubuntu(\d\d)(\d\d)-(x86_64|aarch64)", lambda m: f"Ubuntu {m.group(1)}.{m.group(2)} {m.group(3)}"),
        (r"linux-(\w+)-(amd64|arm64|armhf)", lambda m: (f"CentOS {m.group(1)[6:]} {m.group(2)}" if m.group(1).startswith("centos") else f"Ubuntu {m.group(1).capitalize()} {m.group(2)}")),
        (r"linux-(amd64|arm64)", lambda m: f"Linux {m.group(1)}")]
def platform(name):
    for pat, f in PLAT:
        m = re.search(pat, name)
        if m: return f(m)
    return None

raw = [json.loads(l) for l in open("source_github_releases.jsonl")]
helpers = [r for r in raw if r["tag_name"].endswith("-archives")]
rels = [r for r in raw if not r["tag_name"].endswith("-archives")]
rows = []

def distro_of(r):
    m = re.search(r"(Ardent Apalone|Bouncy Bolson|Crystal Clemmys|Dashing Diademata|Eloquent Elusor|Foxy Fitzroy|Galactic Geochelone|Humble Hawksbill|Iron Irwini|Jazzy Jalisco|Kilted Kaiju|Lyrical Luth?|Lyrical|Rolling)", r["name"])
    if m: return "Lyrical Luth" if m.group(1).startswith("Lyrical") else m.group(1)
    m = re.search(r"(Alpha|Beta) ?(\d)", r["name"], re.I)
    return f"{m.group(1).capitalize()} {m.group(2)}" if m else None

by_distro = collections.defaultdict(list)
for r in rels:
    name = " ".join(r["name"].split())
    d = distro_of(r); date = fmt(r["published_at"]); tag = r["tag_name"]
    by_distro[d].append(r)
    plats = sorted({p for a in r["assets"] if (p := platform(a["name"]))})
    assets = [a["name"] for a in r["assets"]]
    label = f'"{name}"'
    rows.append(ask(f"When was {name} published?", f"{name} was published on GitHub (ros2/ros2) on {date}. Its git tag is `{tag}`.", "release_date", tag))
    rows.append(ask(f"What is the git tag for {name}?", f"The tag for {name} in the ros2/ros2 repository is `{tag}`.", "tag", tag))
    if assets:
        rows.append(ask(f"Which binary packages are available for {name}?",
            f"The GitHub release for {name} provides these binary archives" + (f" ({', '.join(plats)})" if plats else "") + ":\n" + "\n".join(f"- `{a}`" for a in assets), "platforms", tag))
    if r["prerelease"]:
        rows.append(ask(f"Is {name} a stable release?", f"No. {name} is marked as a pre-release on GitHub. It was published on {date}.", "prerelease", tag))

# Per-distro summaries
for d, rs in by_distro.items():
    if not d or d.startswith(("Alpha", "Beta")) or d == "Rolling": continue
    rs = sorted(rs, key=lambda r: r["published_at"])
    stable = [r for r in rs if not r["prerelease"]]
    patches = [r for r in stable if "Patch Release" in r["name"]]
    first = stable[0]; last = stable[-1]
    lines = "\n".join(f"- {' '.join(r['name'].split())}: {fmt(r['published_at'])} (`{r['tag_name']}`)" for r in rs)
    rows.append(ask(f"List all GitHub releases of ROS 2 {d}.", f"Releases of {d} on github.com/ros2/ros2 (as of {FETCHED}), oldest first:\n{lines}", "list"))
    rows.append(ask(f"When was the first release of ROS 2 {d} published on GitHub?",
                    f"The first stable {d} release on GitHub, \"{' '.join(first['name'].split())}\", was published on {fmt(first['published_at'])} (tag `{first['tag_name']}`).", "release_date"))
    rows.append(ask(f"What is the latest release of ROS 2 {d}?",
                    f"As of {FETCHED}, the latest {d} release on GitHub is \"{' '.join(last['name'].split())}\", published {fmt(last['published_at'])} (tag `{last['tag_name']}`).", "latest"))
    if patches:
        rows.append(ask(f"How many patch releases does ROS 2 {d} have on GitHub?",
                        f"As of {FETCHED}, github.com/ros2/ros2 lists {len(patches)} {d} releases titled as patch releases, the latest being \"{' '.join(patches[-1]['name'].split())}\" ({fmt(patches[-1]['published_at'])}).", "count"))
    pre = [r for r in rs if r["prerelease"]]
    if pre:
        rows.append(ask(f"Were there beta or pre-releases of ROS 2 {d}?",
                        f"Yes. Before the final {d} release, these pre-releases were published:\n" + "\n".join(f"- {' '.join(r['name'].split())} ({fmt(r['published_at'])})" for r in pre), "prerelease"))

# Alpha/beta overview
early = sorted([r for r in rels if (distro_of(r) or "").startswith(("Alpha", "Beta"))], key=lambda r: r["published_at"])
rows.append(ask("List the ROS 2 alpha and beta releases on GitHub.",
    "ROS 2 pre-1.0 releases on github.com/ros2/ros2:\n" + "\n".join(f"- {' '.join(r['name'].split())}: {fmt(r['published_at'])}" for r in early), "history"))

# Facts from release notes
notes = [
 ("What Ubuntu version does ROS Lyrical Luth target?", "Lyrical Luth provides Debian packages for Ubuntu 26.04 (Resolute) and RPM packages for RHEL 10. Its binary archives cover Ubuntu 26.04 (x86_64 and aarch64), RHEL 10 x86_64 and Windows AMD64.", "release-lyrical-20260522"),
 ("When was ROS Lyrical Luth released?", "ROS Lyrical Luth was released on May 22, 2026 (tag `release-lyrical-20260522`). It was preceded by beta releases on April 29 and April 30, 2026, and followed by Patch Release 1 (June 23, 2026) and Patch Release 2 (August 7, 2026).", "release-lyrical-20260522"),
 ("Why are there no Windows binaries for recent ROS 2 Humble patch releases?", "Humble targets Windows 10, which is now end-of-life, so the recent Humble patch releases (such as Patch Release 15, September 14, 2026) ship no Windows binaries. Linux binaries for Ubuntu Jammy (amd64, arm64) and CentOS amd64 are still provided.", "release-humble-20260914"),
 ("Do the \"Source code\" links on ros2/ros2 GitHub releases contain the ROS 2 source?", "No. GitHub auto-generates those Source code archives, and they don't contain the source code for ROS 2. Download the binary package for your platform instead, or follow the building-from-source instructions in the ROS 2 docs.", None),
 ("What are the ROS 2 Rolling nightlies on GitHub?", "The `release-rolling-nightlies` GitHub release holds ROS 2 Rolling binary packages that are rebuilt nightly, as long as all jobs have \"not failed\", to keep the operating systems in sync. It provides archives for Windows amd64, Linux amd64, Linux arm64 and RHEL amd64.", "release-rolling-nightlies"),
 ("Is there a problem with the release-eloquent-20200124 tag?", "Yes. The `release-eloquent-20200124` tag points to the wrong commit for Eloquent Patch Release 1. It was left as-is to avoid breaking existing binary URLs. To build Eloquent Patch Release 1 from source, use the tag `release-eloquent-20200124-1` instead.", "release-eloquent-20200124"),
 ("What are the non-ROS releases like psutil-archives in the ros2/ros2 repo?", "They host helper Windows binaries used by the ROS 2 build, not ROS 2 itself: " + ", ".join(f"{r['name']} (`{r['tag_name']}`)" for r in helpers) + ".", None),
 ("What is the newest ROS 2 distribution on GitHub?", f"As of {FETCHED}, the newest distribution on github.com/ros2/ros2 is ROS Lyrical Luth, released May 22, 2026. Its latest update is Patch Release 2 (August 7, 2026). Rolling also continues as the nightly development distribution.", None),
 ("Which ROS 2 distributions released on GitHub in 2025 and 2026?", "Kilted Kaiju was released on May 23, 2025, after betas on April 30 and May 7, 2025. Lyrical Luth was released on May 22, 2026, after betas on April 29 and April 30, 2026.", None),
]
for q, a, t in notes:
    rows.append(ask(q, a, "release_notes", t))

random.shuffle(rows)
n_eval = max(1, len(rows) // 10)
for fn, part in [("github_train.jsonl", rows[n_eval:]), ("github_eval.jsonl", rows[:n_eval])]:
    with open(fn, "w") as f:
        for r in part: f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(rows), "total;", len(rows)-n_eval, "train;", n_eval, "eval")
print(dict(collections.Counter(r["category"] for r in rows)))
print("distros:", sorted(k for k in by_distro if k))
