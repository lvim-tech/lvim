#!/usr/bin/env python3
"""Build doc/lvim.txt of the LVIM config from README.md and docs/*.md.

The Markdown files are the source; the help file is generated and committed. Run after changing them:

    python3 scripts/gen_help.py          write doc/lvim.txt
    python3 scripts/gen_help.py --check  fail when doc/lvim.txt is out of date
"""

import re
import sys
import textwrap
from pathlib import Path

WIDTH = 78
root = Path(__file__).resolve().parent.parent
SOURCES = [
    ("README.md", "lvim-config-overview", "OVERVIEW"),
    ("docs/commands.md", "lvim-config-commands", "COMMANDS"),
    ("docs/keys.md", "lvim-config-keys", "KEYMAPS"),
    ("docs/plugins.md", "lvim-config-plugins", "PLUGINS"),
    ("docs/languages.md", "lvim-config-languages", "LANGUAGES"),
]
SKIP_SECTIONS = {"Documentation"}
LINKS = {Path(src).name: tag for src, tag, _ in SOURCES}
used = set()


def unique(tag):
    name, n = tag, 2
    while name in used:
        name, n = f"{tag}-{n}", n + 1
    used.add(name)
    return name


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def link(m):
    text, url = m.group(1), m.group(2)
    base = url.split("#")[0]
    if Path(base).name in LINKS:
        return f"|{LINKS[Path(base).name]}|"
    if url.startswith("#"):
        return text
    if "github.com/lvim-tech/" in url:
        return text
    return f"{text} <{url}>" if url.startswith("http") else text


def inline(text):
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]*)\]\(([^)]*)\)", link, text)
    parts = re.split(r"(`[^`]*`)", text)
    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r"\*\*(.+?)\*\*", r"\1", parts[i])
        parts[i] = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"\1", parts[i])
        parts[i] = parts[i].replace("<br>", " ").replace("\\|", "|")
    # A bare `a|b|c` reads as a link to `b` in a help file: quote the whole word. The links made above stay.
    parts = re.split(r"(`[^`]*`)", "".join(parts).replace("\\|", "|"))
    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r"(?!\|lvim-config)[^\s`]*\|[^\s`|]+\|[^\s`]*", lambda m: f"`{m.group(0)}`", parts[i])
    return "".join(parts)


def wrap(text, first="", rest=""):
    return textwrap.wrap(
        text, WIDTH, initial_indent=first, subsequent_indent=rest,
        break_long_words=False, break_on_hyphens=False,
    ) or [first.rstrip()]


def table(rows):
    cells = [[inline(c.strip()) for c in re.split(r"(?<!\\)\|", r.strip()[1:-1])] for r in rows]
    head, body = cells[0], cells[2:]
    cols = len(head)
    widths = [max(len(r[i]) for r in [head] + body) for i in range(cols)]
    out = []
    if sum(widths) + 2 * cols <= WIDTH:
        for n, r in enumerate([head] + body):
            line = "  " + "  ".join(r[i].ljust(widths[i]) for i in range(cols)).rstrip()
            out.append(line + (" ~" if n == 0 else ""))
        return out
    for r in body:
        out.append("  " + r[0])
        for i in range(1, cols):
            if r[i]:
                label = f"{head[i]}: " if cols > 2 else ""
                out += wrap(label + r[i], "      ", "      ")
    return out


def convert(path, tag):
    lines = path.read_text().split("\n")
    out, para, i, skipping = [], [], 0, False
    indent = ["", ""]

    def flush():
        if para:
            out.extend(wrap(inline(" ".join(para)), indent[0], indent[1]))
            para.clear()
            indent[0] = indent[1] = ""

    def blank():
        flush()
        if out and out[-1] != "":
            out.append("")

    while i < len(lines):
        line = lines[i]
        heading = re.match(r"(#{1,4})\s+(.*)", line)
        if line.startswith("```"):
            flush()
            lang = line[3:].strip()
            block = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                block.append(lines[i])
                i += 1
            if not skipping:
                out.append(">" + (lang if lang in ("lua", "sh", "vim") else ""))
                out += [("    " + b) if b else "" for b in block]
                out.append("<")
        elif heading:
            level, title = len(heading.group(1)), heading.group(2)
            if level <= 2:
                skipping = title in SKIP_SECTIONS
            if level > 1 and not skipping:
                blank()
                name = re.sub(r"`", "", inline(title))
                target = f"*{unique(tag + '-' + (slug(name) or 'section'))}*"
                if level == 2:
                    out.append("-" * WIDTH)
                label = name.upper() if level == 2 else name + " ~"
                if len(label) + len(target) + 1 > WIDTH:
                    out += [target.rjust(WIDTH), label]
                else:
                    out.append(label + target.rjust(WIDTH - len(label)))
                out.append("")
        elif skipping:
            pass
        elif line.startswith("|"):
            blank()
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1
            out += table(rows)
            out.append("")
            continue
        elif not line.strip() or re.match(r"\s*(---+|!\[|<)", line):
            blank()
        else:
            item = re.match(r"(\s*)([-*]|\d+\.)\s+(.*)", line)
            if item:
                flush()
                mark = "-" if item.group(2) in "-*" else item.group(2)
                indent[0] = "  " + item.group(1) + mark + " "
                indent[1] = " " * len(indent[0])
                para.append(item.group(3))
            else:
                para.append(re.sub(r"^>\s?", "", line.strip()))
        i += 1
    blank()
    return out


version = (root / ".version").read_text().strip()
used.update({"lvim.txt", "lvim-config", "lvim-config-contents"})
used.update(tag for _, tag, _ in SOURCES)
doc = [
    "*lvim.txt*  LVIM: the Neovim configuration built on lvim-tech",
    "",
    f"Version {version}".rjust(0),
    "",
    "=" * WIDTH,
    "CONTENTS".ljust(0) + "*lvim-config* *lvim-config-contents*".rjust(WIDTH - 8),
    "",
]
for n, (_, tag, title) in enumerate(SOURCES, 1):
    entry = f"{n}. {title.title()} "
    doc.append("  " + entry + "." * (WIDTH - 2 - len(entry) - len(tag) - 3) + f" |{tag}|")
doc += [
    "",
    "Every plugin has its own help as well: >vim",
    "    :help lvim-nvim",
    "    :help lvim-preview",
    "<",
]
for n, (src, tag, title) in enumerate(SOURCES, 1):
    label = f"{n}. {title}"
    doc += ["=" * WIDTH, label + f"*{tag}*".rjust(WIDTH - len(label)), ""]
    doc += convert(root / src, tag)
doc.append(" vim:tw=78:ts=8:noet:ft=help:norl:")

target = root / "doc" / "lvim.txt"
text = "\n".join(doc) + "\n"
if "--check" in sys.argv[1:]:
    if not target.exists() or target.read_text() != text:
        sys.exit("doc/lvim.txt is out of date: run python3 scripts/gen_help.py")
else:
    target.parent.mkdir(exist_ok=True)
    target.write_text(text)
