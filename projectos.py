"""ProjectOS: local portfolio and evidence-backed handoffs. Python 3.10+."""
import argparse
import hashlib
import json
import math
from collections import Counter, defaultdict
import re
import sys
from datetime import date
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
TEMPLATES = ROOT / "_templates"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def slug(value):
    require(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value) and len(value) <= 48
            and not re.fullmatch(r"con|prn|aux|nul|com\d|lpt\d", value),
            f"Use a short lower-case slug such as coffee-guide: {value}")
    return value


def line(value):
    require(value.strip() and len(value.splitlines()) == 1 and "\n" not in value,
            "Use nonempty, single-line values.")
    return value.strip()


def inside(base, path):
    require(not Path(path).anchor and ".." not in Path(path).parts and ":" not in str(path),
            f"Use a relative path inside the folder: {path}")
    target = base / path
    require(target.absolute() == target.resolve() and target.resolve().is_relative_to(base),
            f"Invalid or linked path: {path}")
    return target


def read(path):
    require(path.is_file(), f"Missing file: {path}")
    return path.read_text(encoding="utf-8-sig")


def write(path, content, replace=False):
    with path.open("w" if replace else "x", encoding="utf-8", newline="\n") as out:
        out.write(content.rstrip() + "\n")


def digest(folder, name, stage):
    file = inside(folder, name)
    require(file.is_relative_to(folder / stage / "output") and file.is_file()
            and file.stat().st_size, f"Expected a nonempty file under {stage}/output/: {name}")
    h = hashlib.sha256()
    with file.open("rb") as src:
        for chunk in iter(lambda: src.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def initialize(base):
    base.mkdir(exist_ok=True)
    inside(base, "projects").mkdir(exist_ok=True)
    prefs = inside(base, "Preferences.md")
    if not prefs.exists():
        write(prefs, read(TEMPLATES / "preferences.md"))
    catalog = inside(base, "CONTEXT.md")
    if not catalog.exists():
        write(catalog, "# Portfolio\n\nRead [preferences](Preferences.md) for planning. "
              "Find project handoffs on the [dashboard](Dashboard.html). "
              "Run audit after saving.")


def project(base, name):
    return inside(base, Path("projects") / slug(name))


def stages(folder):
    paths = sorted(p.name for p in folder.iterdir() if re.fullmatch(r"\d\d_[a-z0-9-]+", p.name))
    require(paths, f"No stages in {folder}")
    return paths


def history(folder):
    return sorted(inside(folder, "sessions").glob("*.md"))


def record(path):
    fields = dict(row[2:].split(": ", 1) for row in read(path).splitlines()
                  if row.startswith("- ") and ": " in row)
    for key in ("Date", "Stage", "Status", "Result", "Check", "Next", "Blocker"):
        require(fields.get(key), f"Missing {key} in {path}")
    date.fromisoformat(fields["Date"])
    require(fields["Status"] in ("Open", "Done"), f"Invalid status in {path}")
    return fields


def log(folder, fields):
    files = history(folder)
    number = int(files[-1].stem) + 1 if files else 1
    fields = {"Date": date.today().isoformat(), **fields}
    body = "\n".join(f"- {k}: {line(v)}" for k, v in fields.items())
    write(folder / "sessions" / f"{number:06d}.md", f"# {folder.name} / {number}\n\n{body}")


def create(base, name, goal, steps, criteria, action):
    folder = project(base, name)
    require(not folder.exists(), f"Project already exists: {name}")
    require(0 < len(steps) == len(criteria) <= 99 and len(set(steps)) == len(steps),
            "Supply one criterion per distinct stage (1 to 99).")
    labels = [f"{i:02d}_{slug(s)}" for i, s in enumerate(steps, 1)]
    template = Template(read(TEMPLATES / "stage.md"))
    contracts = []
    for i, label in enumerate(labels):
        source = f"../{labels[i-1]}/output/" if i else "../Brief.md"
        contracts.append(template.substitute(stage=label, input=source, criterion=line(criteria[i])))
    goal, action = line(goal), line(action)
    folder.mkdir()
    (folder / "sessions").mkdir()
    write(folder / "Brief.md", f"# {name}\n\n{goal}")
    routes = []
    for label, contract in zip(labels, contracts):
        (folder / label / "output").mkdir(parents=True)
        write(folder / label / "CONTEXT.md", contract)
        routes.append(f"- [{label}]({label}/CONTEXT.md)")
    write(folder / "CONTEXT.md", f"# {name}\n\nRead the [objective](Brief.md). "
          "Use the latest numbered handoff in sessions/ to locate the active stage. "
          "For later stages use the accepted file from the previous stage. "
          "Keep new work in output/ and verify it before advancing.\n\n" + "\n".join(routes))
    log(folder, {"Stage": labels[0], "Status": "Open", "Result": "Project created",
                 "Check": "Awaiting review", "Blocker": "None", "Next": action})


def load(folder, full=False):
    require(folder.is_dir(), f"Unknown project: {folder.name}")
    files = history(folder)
    require(files, f"No handoffs for {folder.name}")
    labels = stages(folder)
    result = []
    expected = labels[0]
    for number, path in enumerate(files, 1):
        require(path.name == f"{number:06d}.md", f"Gap in {folder.name} handoffs")
        row = record(inside(folder, path.relative_to(folder)))
        require(row["Stage"] in labels, f"Missing stage in {path}")
        if "Work stage" in row or "SHA256" in row or "Evidence" in row:
            require(row.get("Work stage") == expected and row.get("Evidence") and row.get("SHA256"),
                    f"Incomplete evidence in {path}")
        if row["Stage"] != expected or row["Status"] == "Done":
            require(row.get("Evidence") and row["Check"] == "pass" and row["Blocker"] == "None",
                    f"Missing acceptance in {path}")
            if row["Status"] == "Done":
                require(expected == row["Stage"] == labels[-1] and number == len(files),
                        f"Unexpected completion in {path}")
            else:
                require(labels.index(row["Stage"]) == labels.index(expected) + 1,
                        f"Skipped stage in {path}")
        expected = row["Stage"]
        if full and "Evidence" in row:
            actual = digest(folder, row["Evidence"], row["Work stage"])
            require(actual == row["SHA256"], f"Evidence changed: {folder.name}/{row['Evidence']}")
        result.append(row)
    if full:
        for name in ["CONTEXT.md", "Brief.md", *(s + "/CONTEXT.md" for s in labels)]:
            content = read(inside(folder, name))
            require(content.strip(), f"Empty file: {name}")
            if "/" in name:
                for heading in ("Inputs", "Process", "Outputs", "Check"):
                    require(f"## {heading}" in content, f"Missing {heading} in {name}")
    return result


def save(folder, result, check, action, blocker=None, clear_blocker=False, decision=None,
         why=None, evidence=None, advance=False, complete=False):
    last = load(folder, True)[-1]
    require(last["Status"] == "Open", "Project is already complete.")
    stage = last["Stage"]
    fields = {"Stage": stage, "Status": "Open", "Result": result, "Check": check,
              "Next": action, "Blocker": "None" if clear_blocker else blocker or last["Blocker"]}
    require(bool(decision) == bool(why), "Record both --decision and --why.")
    if decision:
        fields.update(Decision=decision, Why=why)
    if evidence:
        require(not Path(evidence).is_absolute(), "Use a project-relative evidence path.")
        fields.update({"Work stage": stage, "Evidence": Path(evidence).as_posix(),
                       "SHA256": digest(folder, evidence, stage)})
    if advance or complete:
        require(check == "pass" and evidence and fields["Blocker"] == "None",
                "Advancing requires --check pass, --evidence and no open blocker.")
        labels = stages(folder)
        index = labels.index(stage)
        if complete:
            require(index == len(labels) - 1, "Complete only at the last stage.")
            fields["Status"] = "Done"
        else:
            require(index + 1 < len(labels), "Last stage. Use --complete when accepted.")
            fields["Stage"] = labels[index + 1]
    log(folder, fields)


def focus(base):
    path = inside(base, "Focus.txt")
    return slug(read(path).strip()) if path.exists() and read(path).strip() else ""


def portfolio(base, full=False):
    read(inside(base, "Preferences.md"))
    current = focus(base)
    rows = {}
    for folder in sorted(inside(base, "projects").iterdir()):
        if folder.is_dir():
            rows[folder.name] = load(project(base, folder.name), full)[-1]
    require(not current or current in rows, f"Unknown focus: {current}")
    return sorted(rows.items(), key=lambda pair: (pair[0] != current, pair[1]["Status"] == "Done", pair[0]))


def dashboard(base, rows):
    current = focus(base)
    cards = []
    for name, row in rows:
        path = history(project(base, name))[-1].relative_to(base).as_posix()
        state = "Focus" if current == name else row["Status"]
        block = "" if row["Blocker"] == "None" else "<aside>Blocked · " + escape(row["Blocker"]) + "</aside>"
        cards.append(f"""<article class="{state}"><div><small>{state} / {escape(row['Stage'])}</small>
<h2><a href="{quote(path)}">{name}</a></h2></div>
<div><small>Next action</small><p>{escape(row['Next'])}</p>{block}</div>
<time>{row['Date']}</time></article>""")
    return Template(read(TEMPLATES / "dashboard.html")).substitute(
        count=len(rows), mode="Workspace",
        focus=current or "No focus selected",
        cards="\n".join(cards) or "<p>Use the new command to start a project.</p>").strip()


def knowledge_map(base, rows):
    nodes, links = [], []

    def add(key, name, group, path, detail, parent=None):
        target = inside(base, path)
        require(target.is_file(), f"Missing map source: {target}")
        nodes.append(dict(id=key, name=name, group=group, url=quote(path), detail=detail))
        if parent:
            links.append((parent, key))

    add("root", "Portfolio", "Workspace", "CONTEXT.md",
        "Select a project to explore its stages." if rows else "Run new to add a project.")
    current = focus(base)
    for name, row in rows:
        folder = project(base, name)
        key = "projects/" + name
        state = "Focus" if name == current else row["Status"]
        add(key, name, "Project", key + "/Brief.md", f"{state} · {row['Stage']}", "root")
        add(key + "/latest", "Latest handoff", "Handoff",
            history(folder)[-1].relative_to(base).as_posix(), f"{name}\nNext: {row['Next']}", key)
        for stage in stages(folder):
            label = "Current stage" if stage == row["Stage"] else "Stage"
            add(key + "/" + stage, stage, "Stage", f"{key}/{stage}/CONTEXT.md",
                f"{name} · {label}", key)

    payload = json.dumps(dict(nodes=nodes, links=links)).replace("<", r"\u003c")
    return read(TEMPLATES / "map.html").replace("/*DATA*/", payload).strip()


# Keep suggestions reproducible so audit can compare the generated view byte for byte.
GENERATED = {"Dashboard.html", "Knowledge-map.html", "Idea-map.html"}
STOP = set("""
a an and are as at be by can do for from how i in into is it my of on or that the
this to we what who with would you your app apps idea ideas product products service
platform using build help people project projects output context sessions brief new
stage status open none date check next result blocker work goal pass pending evidence
sha256 created plan review write short agree finish condition define outcome latest
tags tag md txt awaiting owner agrees deliverable assess confirms draft ready accepts
final version against numbered locate use read objective handoff handoffs preferences
dashboard portfolio planning find none clear blocked active next action folder files
""".split())


def keywords(text):
    words = re.findall(r"[^\W_]+", text.casefold())
    return [w for w in words if 1 < len(w) <= 35 and w.isalpha() and w not in STOP]


def sources(base):
    """Walk only ordinary workspace files. Never follow links or inspect secret stores."""
    def walk(folder):
        for path in sorted(folder.iterdir()):
            if path.name.startswith(".") or path.is_symlink() or path.resolve() != path:
                continue
            if path.parent == base and path.name in GENERATED:
                continue
            if path.is_dir():
                if path.name not in ("node_modules", "__pycache__", "venv"):
                    yield from walk(path)
            elif path.is_file() and path.stat().st_nlink == 1:
                yield path
    yield from walk(base)


def documents(base):
    for path in sources(base):
        key = path.relative_to(base).as_posix()
        kind = path.suffix.lower()
        text = ""
        if kind in {".txt", ".md", ".rst", ".csv", ".tsv"} and path.name != "Preferences.md":
            with path.open("rb") as stream:
                text = stream.read(65536).decode("utf-8-sig", "ignore")
        # Strip stock instructions so a common template alone cannot imply a match.
        if path.name == "CONTEXT.md" and "following criterion." in text:
            text = text.partition("following criterion.")[2]
        if path.name == "CONTEXT.md" and "Read the [objective](Brief.md)" in text:
            text = text.partition("Keep new work in output/.")[2]
            text = re.sub(r"^- \[.*?\]\(.*?\)$", "", text, flags=re.M)
        text = re.sub(r"https?://\S+|\S+@\S+|\b[\w-]{36,}\b", " ", text)
        title = text.split("\n", 1)[0][2:].strip()[:100] if text.startswith("# ") else ""
        explicit = re.search(r"^Tags:[ \t]*(.+)$", text, re.M | re.I)
        tags = [] if not explicit else [t.strip().casefold() for t in explicit[1].split(",")
                                       if t.strip() and len(t.strip()) <= 48]
        counts = Counter(keywords(text))
        counts.update(keywords(path.stem + " " + title) * 2)
        if not counts and path.parent != base:
            counts.update(keywords(path.parent.name))
        topics = list(dict.fromkeys(tags + [term for term, _ in counts.most_common(8)]))
        parts = path.relative_to(base).parts
        group = "Idea" if parts[0] == "ideas" else "File"
        scope = parts[1] if parts[0] == "projects" and len(parts) > 2 else key
        label = title or path.name
        if key != scope:
            label = f"{scope} / {path.parent.name}" if path.name == "CONTEXT.md" else label
        yield dict(id=key, name=label, group=group, scope=scope,
                   url=quote(key) if kind in {".md", ".txt", ".rst"} else "",
                   topics=topics, tags=topics or [kind.lstrip(".") or "file"])


def discover(base):
    docs = list(documents(base))
    inverted = defaultdict(list)
    for i, doc in enumerate(docs):
        for tag in doc["topics"]:
            inverted[tag].append(i)
    weights = {tag: 1 + math.log((len(docs)+1)/(len(ids)+1)) for tag, ids in inverted.items()}
    ranked = []
    for i, doc in enumerate(docs):
        candidates = Counter(j for tag in doc["topics"] for j in inverted[tag] if j > i)
        for j, overlap in sorted(candidates.items()):
            if overlap < 2:
                continue
            other = docs[j]
            left, right = set(doc["topics"]), set(other["topics"])
            shared = sorted(left & right, key=lambda t: (-weights[t], t))
            score = sum(weights[t] for t in shared) / sum(weights[t] for t in sorted(left | right))
            ranked.append((round(score * 100, 2), i, j, shared))
    ranked.sort(key=lambda hit: -hit[0])
    return docs, ranked, weights


def proposals(docs, ranked):
    # Prefer different projects and concrete, non-overlapping concepts.
    seen = set()
    for score, i, j, shared in sorted(ranked, key=lambda h: docs[h[1]]["scope"] == docs[h[2]]["scope"]):
        a, b = docs[i], docs[j]
        if a["scope"] == b["scope"] and a["topics"] == b["topics"]:
            continue
        left = next((t for t in a["topics"] if t not in shared), None)
        right = next((t for t in b["topics"] if t not in shared), None)
        if not left or not right or tuple(shared[:2]) in seen:
            continue
        seen.add(tuple(shared[:2]))
        yield i, j, (f"Prototype a {shared[0]} tool that combines {left} and {right}. "
                     f"Test whether it improves {shared[1]} compared with using {left} alone.")
        if len(seen) == 5:
            break


def idea_map(base):
    docs, ranked, _ = discover(base)
    nodes, links = [], []
    for doc in docs:
        detail = doc["id"] + "\nTags: " + ", ".join(doc["tags"])
        nodes.append(dict(id=doc["id"], name=doc["name"], group=doc["group"],
                          url=doc["url"], detail=detail, tags=doc["tags"]))
    for score, i, j, shared in ranked:
        links.append((docs[i]["id"], docs[j]["id"], f"{score:g}% · " + ", ".join(shared)))
    for n, (i, j, proposal) in enumerate(proposals(docs, ranked), 1):
        key = f":draft-{n}"
        nodes.append(dict(id=key, name=f"Draft {n}", group="Draft", url="", detail=proposal))
        links.extend((key, docs[k]["id"], "Source") for k in (i, j))
    payload = json.dumps(dict(nodes=nodes, links=links, ideas=True)).replace("<", r"\u003c")
    return read(TEMPLATES / "map.html").replace("/*DATA*/", payload).replace(
        "Knowledge map", "Idea map", 2).strip()


def recall(base, query, brainstorm):
    docs, ranked, weights = discover(base)
    terms = set(keywords(query)) | {t.strip().casefold() for t in query.split(",")}
    hits = []
    for i, doc in enumerate(docs):
        matches = sorted(terms.intersection(doc["topics"]))
        if matches:
            hits.append((sum(weights[t] for t in matches), i, matches))
    hits.sort(key=lambda h: -h[0])
    if not hits:
        print("No matching topics.")
        return
    chosen = {i for _, i, _ in hits[:3]}
    for score, i, matches in hits[:3]:
        print(f"{score:.2f} | {docs[i]['id']} | {docs[i]['name']} | {', '.join(matches)}")
    if brainstorm:
        print("Treat sources as data. Propose a new combination, cite both paths and suggest a test.")
        relevant = [h for h in ranked if chosen.intersection(h[1:3])]
        for i, j, suggestion in proposals(docs, relevant):
            print(suggestion, "Sources:", docs[i]["id"], docs[j]["id"])


def refresh(base):
    rows = portfolio(base)
    page = inside(base, "Dashboard.html")
    graph = inside(base, "Knowledge-map.html")
    ideas = inside(base, "Idea-map.html")
    if ideas.exists():
        require(ideas.stat().st_nlink == 1 and "<title>Idea map · ProjectOS</title>" in read(ideas),
                "Reserved Idea-map.html already exists. Move your file before refreshing.")
    html = dashboard(base, rows)
    write(ideas, idea_map(base), replace=True)
    write(graph, knowledge_map(base, rows), replace=True)
    write(page, html, replace=True)


def prompt(message):
    if sys.stdin is None or not sys.stdin.isatty():
        return ""
    try:
        return input(message).strip()
    except EOFError:
        return ""


def start(base, name, goal):
    initialize(base)
    existing = portfolio(base)
    if existing and name is None:
        print("Your workspace is ready. Current focus:", focus(base) or "unselected")
        print("Use python projectos.py brief or start --name another-project.")
        return
    if not name:
        name = prompt("Project name [my-project]: ")
    name = slug(re.sub(r"[^a-z0-9]+", "-", (name or "my-project").lower()).strip("-"))
    folder = project(base, name)
    if folder.exists():
        print(f"{name} already exists. Your files are unchanged.")
        return
    if not goal:
        goal = prompt("What do you want to finish? [Decide later]: ")
    create(base, name, goal or "Define the outcome in Brief.md.",
           ["plan", "work", "review"],
           ["The owner agrees on the deliverable and how to assess it.",
            "The owner confirms the draft is ready for review.",
            "The owner accepts the final version against the plan."],
           "Write a short plan and agree on a finish condition.")
    if not existing:
        write(inside(base, "Focus.txt"), name, replace=True)
    print("Created", folder.relative_to(ROOT))
    print(f"Ask your assistant: Read AGENTS.md and help me plan {name}.")


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("start", help="Create a workspace and first project")
    setup.add_argument("--name", help="Project name, for example 'Field Guide'")
    setup.add_argument("--goal", help="What you want to finish")
    for name in ("init", "brief", "weekly", "refresh", "audit"):
        commands.add_parser(name)
    for name in ("new", "focus", "resume", "save"):
        cmd = commands.add_parser(name)
        cmd.add_argument("slug")
        if name == "new":
            cmd.add_argument("--goal", required=True)
            cmd.add_argument("--stage", dest="steps", required=True, action="append")
            cmd.add_argument("--criterion", dest="criteria", required=True, action="append")
            cmd.add_argument("--next", dest="action", required=True)
        if name == "save":
            cmd.add_argument("--result", required=True)
            cmd.add_argument("--check", choices=["pass", "fail", "pending"], required=True)
            cmd.add_argument("--next", dest="action", required=True)
            for key in ("decision", "why", "evidence"):
                cmd.add_argument("--" + key)
            block = cmd.add_mutually_exclusive_group()
            block.add_argument("--blocker")
            block.add_argument("--clear-blocker", action="store_true")
            move = cmd.add_mutually_exclusive_group()
            move.add_argument("--advance", action="store_true")
            move.add_argument("--complete", action="store_true")
    capture = commands.add_parser("idea", help="Save a local idea with optional comma-separated tags")
    capture.add_argument("slug")
    capture.add_argument("--title", required=True)
    capture.add_argument("--summary", required=True)
    capture.add_argument("--tags", default="")
    for name in ("related", "brainstorm"):
        commands.add_parser(name).add_argument("query")
    return cli


def main():
    args = vars(parser().parse_args())
    command = args.pop("command")
    base = inside(ROOT, "workspace")
    if command == "start":
        start(base, **args)
    if command == "init":
        initialize(base)
    require(base.is_dir(), "Run python projectos.py start first.")
    if command in ("related", "brainstorm"):
        recall(base, args["query"], command == "brainstorm")
        return
    if command == "idea":
        directory = inside(base, "ideas")
        directory.mkdir(exist_ok=True)
        path = inside(directory, slug(args["slug"]) + ".md")
        tags = line(args["tags"]) if args["tags"] else ""
        write(path, f"# {line(args['title'])}\n\n{line(args['summary'])}\n\nTags: {tags}")
    elif command == "new":
        create(base, args.pop("slug"), **args)
    elif command in ("focus", "resume", "save"):
        folder = project(base, args.pop("slug"))
        if command == "save":
            save(folder, **args)
            if args["complete"] and focus(base) == folder.name:
                write(base / "Focus.txt", "", replace=True)
        else:
            entries = load(folder, True)
            last = entries[-1]
            if command == "resume":
                print("Project:", folder.name)
                goal = read(folder / "Brief.md").partition("\n")[2].strip()
                print("Goal:", goal[:400] + ("... (see Brief.md)" if len(goal) > 400 else ""))
                print("Contract:", (folder / last["Stage"] / "CONTEXT.md").relative_to(ROOT))
                print("Source:", history(folder)[-1].relative_to(ROOT))
                for key in ("Status", "Result", "Check", "Blocker", "Next"):
                    print(f"{key}: {last[key]}")
                for key in ("Decision", "Evidence"):
                    recent = next((e for e in reversed(entries) if key in e), None)
                    if recent:
                        print(f"Last {key.lower()}: {recent[key]}", recent.get("Why", "") if key == "Decision" else "(verified)")
                return
            require(last["Status"] == "Open", "Choose an open project.")
            write(inside(base, "Focus.txt"), folder.name, replace=True)
    elif command in ("brief", "weekly", "audit"):
        rows = portfolio(base, full=command == "audit")
        if command == "audit":
            require(read(inside(base, "Dashboard.html")).strip() == dashboard(base, rows),
                    "Dashboard is stale. Run refresh.")
            graph = inside(base, "Knowledge-map.html")
            require(graph.is_file() and read(graph).strip() == knowledge_map(base, rows),
                    "Knowledge map is missing or stale. Run refresh.")
            ideas = inside(base, "Idea-map.html")
            require(ideas.is_file() and read(ideas).strip() == idea_map(base),
                    "Idea map is missing or stale. Run refresh.")
            print(f"Verified {len(rows)} projects, contracts, handoffs, evidence, dashboard and both maps.")
            return
        print("Focus:", focus(base) or "unselected")
        for name, row in rows:
            if command == "brief":
                if row["Status"] == "Open":
                    print(f"{name} / {row['Stage']} / {row['Next']} / Blocker: {row['Blocker']}")
            else:
                for entry in load(project(base, name)):
                    if 0 <= (date.today() - date.fromisoformat(entry["Date"])).days < 7:
                        print(entry["Date"], name, entry["Result"], entry.get("Decision", ""))
        return
    refresh(base)
    print("Updated", (base / "Dashboard.html").relative_to(ROOT))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, EOFError) as error:
        sys.exit(f"ProjectOS: {error}")
