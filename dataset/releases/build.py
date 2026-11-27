"""Build a Q&A fine-tuning dataset from the ROS 2 (Foxy docs) Releases page.
Source: https://docs.ros.org/en/foxy/Releases.html
(fetched as ros2/ros2_documentation@foxy:source/Releases.rst)"""
import json, random
random.seed(0)

SRC = "https://docs.ros.org/en/foxy/Releases.html"
SYSTEM = "You are a helpful assistant with expertise in ROS 2 (Robot Operating System)."

# (full name, codename, release date, EOL date, kind)
DISTROS = [
    ("Iron Irwini", "Iron", "May 23rd, 2023", "November 2024", "distro"),
    ("Humble Hawksbill", "Humble", "May 23rd, 2022", "May 2027", "distro"),
    ("Galactic Geochelone", "Galactic", "May 23rd, 2021", "December 9th, 2022", "distro"),
    ("Foxy Fitzroy", "Foxy", "June 5th, 2020", "June 20th, 2023", "distro"),
    ("Eloquent Elusor", "Eloquent", "November 22nd, 2019", "November 2020", "distro"),
    ("Dashing Diademata", "Dashing", "May 31st, 2019", "May 2021", "distro"),
    ("Crystal Clemmys", "Crystal", "December 14th, 2018", "December 2019", "distro"),
    ("Bouncy Bolson", "Bouncy", "July 2nd, 2018", "July 2019", "distro"),
    ("Ardent Apalone", "Ardent", "December 8th, 2017", "December 2018", "distro"),
    ("beta3", "beta3", "September 13th, 2017", "December 2017", "pre"),
    ("beta2", "beta2", "July 5th, 2017", "September 2017", "pre"),
    ("beta1", "beta1", "December 19th, 2016", "July 2017", "pre"),
    ("alpha1 - alpha8", "alpha", "August 31st, 2015", "December 2016", "pre"),
]

def ask(q, a, cat):
    return {"messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": q},
                         {"role": "assistant", "content": a}],
            "category": cat, "source": SRC}

rows = []
for full, code, rel, eol, kind in DISTROS:
    label = f"ROS 2 {full}"
    for q in [f"When was ROS 2 {full} released?",
              f"What is the release date of ROS 2 {code}?" if kind == "distro" else f"When did ROS 2 {full} come out?"]:
        rows.append(ask(q, f"{label[0].upper()+label[1:]} was released on {rel}.", "release_date"))
    for q in [f"When is the end of life for ROS 2 {full}?",
              f"What is the EOL date for ROS 2 {code}?" if kind == "distro" else f"What was the EOL date of ROS 2 {full}?"]:
        rows.append(ask(q, f"The end-of-life (EOL) date for {label} is {eol}.", "eol_date"))
    rows.append(ask(f"Give me the release and EOL dates for ROS 2 {full}.",
                    f"{label[0].upper()+label[1:]}: released {rel}, end of life {eol}.", "summary"))
    if kind == "distro":
        rows.append(ask(f"What is the full name of the ROS 2 distribution codenamed \"{code}\"?",
                        f"The ROS 2 \"{code}\" distribution's full name is {full}.", "naming"))

named = [d for d in DISTROS if d[4] == "distro"]
chron = list(reversed(named))
for (a, b) in zip(chron, chron[1:]):
    rows.append(ask(f"Which ROS 2 distribution came after {a[0]}?",
                    f"{b[0]} (released {b[2]}) came after {a[0]} (released {a[2]}).", "ordering"))
    rows.append(ask(f"Which ROS 2 distribution came before {b[0]}?",
                    f"{a[0]} (released {a[2]}) came right before {b[0]}.", "ordering"))

table = "\n".join(f"| {d[0]} | {d[2]} | {d[3]} |" for d in DISTROS)
rows.append(ask("List all ROS 2 distributions with their release and EOL dates.",
    "Here are the ROS 2 releases listed in the documentation (newest first):\n\n| Distro | Release date | EOL date |\n|---|---|---|\n" + table, "list"))
rows.append(ask("List the named ROS 2 distributions in chronological order.",
    "In chronological order: " + ", ".join(f"{d[0]} ({d[2]})" for d in chron) + ".", "list"))
rows.append(ask("What was the first named ROS 2 distribution?",
    "The first named ROS 2 distribution was Ardent Apalone, released on December 8th, 2017. It came after a series of pre-releases: alpha1–alpha8 (from August 31st, 2015), beta1 (December 19th, 2016), beta2 (July 5th, 2017) and beta3 (September 13th, 2017).", "history"))
rows.append(ask("What were the ROS 2 pre-releases before Ardent?",
    "Before Ardent Apalone, ROS 2 went through these pre-releases: alpha1 – alpha8 (first released August 31st, 2015, EOL December 2016), beta1 (December 19th, 2016, EOL July 2017), beta2 (July 5th, 2017, EOL September 2017), and beta3 (September 13th, 2017, EOL December 2017).", "history"))
rows.append(ask("Which ROS 2 distribution has the longest support window?",
    "Of the distributions in the table, Humble Hawksbill has the longest support window: it was released May 23rd, 2022 with an EOL of May 2027, which is five years. The upcoming Jazzy Jalisco (May 2024, EOL May 2029) is also planned for five years.", "comparison"))
rows.append(ask("How long was ROS 2 Foxy supported?",
    "Foxy Fitzroy was released on June 5th, 2020 and reached end of life on June 20th, 2023, so it was supported for about three years.", "comparison"))

concept = [
 ("What is a ROS distribution?", "distribution",
  "A ROS distribution is a versioned set of ROS packages. Distributions are similar to Linux distributions such as Ubuntu. They let developers work against a relatively stable codebase until they are ready to roll everything forward."),
 ("What changes are allowed in a ROS 2 distribution after it is released?", "policy",
  "Once a distribution is released, changes to the core packages (everything under ros-desktop-full) are limited to bug fixes and non-breaking improvements. That generally applies to the whole community. For \"higher\" level packages the rules are less strict, so it falls to each package's maintainers to avoid breaking changes."),
 ("Why does ROS have distributions?", "distribution",
  "Distributions let developers work against a relatively stable codebase until they are ready to roll everything forward. After a release, core packages only get bug fixes and non-breaking improvements."),
 ("How often are new ROS 2 distributions released?", "cadence",
  "A new ROS 2 distribution is released every year on May 23rd, which is World Turtle Day."),
 ("Why are ROS 2 distributions released on May 23rd?", "cadence",
  "May 23rd is World Turtle Day. ROS 2 distributions are released yearly on that date (turtles are a long-running ROS mascot theme)."),
 ("What is the next ROS 2 distribution after Iron?", "future",
  "According to the Foxy-era documentation, the next distribution was Jazzy Jalisco, planned for release in May 2024 with an EOL date of May 2029. See the ROS 2 roadmap for details on upcoming features."),
 ("When is ROS 2 Jazzy Jalisco's end of life?", "eol_date",
  "Jazzy Jalisco was planned for release in May 2024 with an end-of-life date of May 2029."),
 ("What is ROS 2 Rolling Ridley?", "rolling",
  "ROS 2 Rolling Ridley is the rolling development distribution of ROS 2. It is described in REP 2002 (https://www.ros.org/reps/rep-2002.html) and was first introduced in June 2020."),
 ("What is the purpose of the ROS 2 Rolling distribution?", "rolling",
  "Rolling serves two purposes:\n1. It is a staging area for future stable ROS 2 distributions.\n2. It is a collection of the most recent development releases."),
 ("Should I use ROS 2 Rolling for my project?", "rolling",
  "For most people, no. Rolling is continuously updated and can have in-place updates that include breaking changes. The ROS 2 documentation recommends that most people use the most recent stable distribution instead."),
 ("Can ROS 2 Rolling have breaking changes?", "rolling",
  "Yes. As the name implies, Rolling is continuously updated and can have in-place updates that include breaking changes."),
 ("Which REP describes the ROS 2 Rolling distribution?", "rolling",
  "The Rolling distribution is described in REP 2002: https://www.ros.org/reps/rep-2002.html"),
 ("When was ROS 2 Rolling introduced?", "rolling",
  "ROS 2 Rolling Ridley was first introduced in June 2020."),
 ("If I release a package into ROS 2 Rolling, what happens to future distributions?", "rolling",
  "Packages released into Rolling are automatically released into future stable ROS 2 distributions. Releasing into Rolling follows the same procedure as releasing into any other ROS 2 distribution."),
 ("Is releasing a package into Rolling different from other ROS 2 distributions?", "rolling",
  "No. Releasing a ROS 2 package into Rolling follows the same procedures as all other ROS 2 distributions. Packages released into Rolling are also automatically released into future stable distributions."),
]
for q, cat, a in concept:
    rows.append(ask(q, a, cat))

random.shuffle(rows)
n_eval = max(1, len(rows) // 10)
for name, part in [("train.jsonl", rows[n_eval:]), ("eval.jsonl", rows[:n_eval])]:
    with open(name, "w") as f:
        for r in part:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(rows), "total;", len(rows) - n_eval, "train;", n_eval, "eval")
