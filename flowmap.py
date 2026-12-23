#!/usr/bin/env python3
"""Turn a plain text file into one HTML page with a clickable map of a product.

    python3 flowmap.py examples/approval-queue.txt            writes approval-queue.html next to it
    python3 flowmap.py examples/approval-queue.txt out.html
    python3 flowmap.py --check examples/approval-queue.txt    only looks for mistakes

The format is described in README.md. Python 3.9 or newer, nothing to install.
"""
import difflib
import html
import json
import re
import sys
from pathlib import Path

# word in the text file -> short code the page uses
KINDS = {
    "page": "P", "section": "S", "button": "B", "link": "T", "component": "C",
    "filter": "F", "select": "D", "tabs": "TB", "toast": "TO", "dialog": "PU",
    "service": "I", "process": "PR", "external": "X",
}


def guess(word, options):
    close = difflib.get_close_matches(word, options, n=1)
    return f' Did you mean "{close[0]}"?' if close else ""


def parse(text):
    """Returns (data, mistakes). Reads to the end, so every mistake shows up in one run."""
    meta, groups, nodes, order, mistakes = {}, [], {}, [], []
    stack, column, counter = [], None, 0

    def wrong(line, message):
        mistakes.append(f"line {line}: {message}")

    def make(line, kind, name, fields):
        node = {"id": "", "t": KINDS.get(kind), "l": name, "d": "", "note": "", "ask": "",
                "later": False, "to": [], "kids": [], "p": None, "depth": 0, "col": column, "line": line}
        if not node["t"]:
            wrong(line, f'"{kind}" is not a kind.{guess(kind, KINDS)}')
            node["t"] = "S"
        if not name:
            wrong(line, f"this {kind} has no name.")
        for field in fields:
            key, equals, value = field.partition("=")
            if field == "later":
                node["later"] = True
            elif equals and key == "to":
                node["to"] = [target.strip() for target in value.split(",") if target.strip()]
            elif equals and key in ("id", "note", "ask"):
                node[key] = value.strip()
            elif not node["d"]:
                node["d"] = field
            else:
                wrong(line, f'"{field}" is a second description. Use note= for the extra text.')
        return node

    def add(node):
        if node["id"] in nodes:
            wrong(node["line"], f'the id "{node["id"]}" is already used on line {nodes[node["id"]]["line"]}.')
            node["id"] += f"-{node['line']}"
        nodes[node["id"]] = node
        order.append(node["id"])

    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("//"):
            continue
        parts = [part.strip() for part in re.split(r"\s\|\s", line)]

        if line.startswith("## "):
            kind, _, name_id = parts[0][3:].strip().partition(" ")
            if not groups:
                wrong(number, "a column needs a group above it, for example: # Main flow")
                groups.append({"id": "g1", "label": "", "row": 1, "cols": []})
            if not name_id or len(parts) < 2:
                wrong(number, "a column looks like this: ## page home | Home | What it is for")
                continue
            column = name_id.strip()
            node = make(number, kind, parts[1], parts[2:])
            node["id"] = node["col"] = column
            add(node)
            column = node["col"] = node["id"]
            groups[-1]["cols"].append(column)
            stack, counter = [column], 0
        elif line.startswith("# "):
            row = groups[-1]["row"] if groups else 1
            for field in parts[1:]:
                if re.fullmatch(r"row=\d+", field):
                    row = int(field[4:])
                else:
                    wrong(number, f'a group only takes row=, not "{field}".')
            groups.append({"id": f"g{len(groups) + 1}", "label": parts[0][2:].strip(), "row": row, "cols": []})
            stack = []
        elif not groups and re.match(r"(title|intro):", line):
            key, _, value = line.partition(":")
            meta[key] = value.strip()
        elif not stack:
            wrong(number, "this line is not inside a column. Start one with ## page id | Name")
        else:
            spaces = len(raw) - len(raw.lstrip(" "))
            depth = spaces // 2
            if spaces % 2 or depth < 1 or depth > len(stack) or "\t" in raw[:len(raw) - len(raw.lstrip())]:
                wrong(number, "indent with two spaces for each level, one level at a time.")
                depth = max(1, min(depth, len(stack)))
            kind, _, name = parts[0].partition(" ")
            node = make(number, kind, name.strip(), parts[1:])
            counter += 1
            node["id"] = node["id"] or f"{column}-{counter}"
            node["depth"], node["p"] = depth, stack[depth - 1]
            add(node)
            nodes[node["p"]]["kids"].append(node["id"])
            stack = stack[:depth] + [node["id"]]

    for node in nodes.values():
        for target in list(node["to"]):
            if target not in nodes:
                wrong(node["line"], f'to={target} leads nowhere.{guess(target, nodes)}')
                node["to"].remove(target)
    if not order:
        mistakes.append("the file has no columns yet. Start with: # Main flow, then ## page home | Home")

    cols = [{"id": col, "group": group["id"]} for group in groups for col in group["cols"]]
    return {"meta": meta, "groups": groups, "cols": cols, "order": order, "nodes": nodes}, mistakes


def render(data):
    title = html.escape(data["meta"].get("title", "Flow map"))
    intro = html.escape(data["meta"].get("intro", ""))
    # "<" is escaped so a name in the text file cannot close the script tag.
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    page = (Path(__file__).parent / "template.html").read_text(encoding="utf-8")
    return page.replace("{{title}}", title).replace("{{intro}}", intro).replace("/*DATA*/null", payload)


def main(arguments):
    check = "--check" in arguments
    files = [argument for argument in arguments if argument != "--check"]
    if not files or len(files) > 2 or files[0].startswith("-"):
        sys.exit(__doc__.strip())
    source = Path(files[0])
    data, mistakes = parse(source.read_text(encoding="utf-8"))
    if mistakes:
        sys.exit("\n".join(f"{source}, {mistake}" for mistake in mistakes))
    links = sum(len(node["to"]) for node in data["nodes"].values())
    summary = f'{len(data["cols"])} columns, {len(data["order"])} items, {links} links'
    if check:
        print(f"{source}: no mistakes. {summary}.")
        return
    target = Path(files[1]) if len(files) == 2 else source.with_suffix(".html")
    target.write_text(render(data), encoding="utf-8")
    print(f"{target}: {summary}.")


if __name__ == "__main__":
    main(sys.argv[1:])
