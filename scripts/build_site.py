"""Build the course as a static web site from the files in this repository.

The Markdown, the exercise headers and the docstrings stay the source of truth: nothing in the
site is written by hand. The output is plain files with no CDN. A sandboxed browser (Flatpak) may
not be allowed to read the folder from disk, so use --serve there.

Usage:
    uv run python scripts/build_site.py            # build into build/site
    python scripts/build_site.py --serve    # build, then serve on http://localhost:8000

The build fails if an internal link or anchor does not exist.
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import datetime as dt
import functools
import html
import http.server
import json
import os
import posixpath
import re
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

from markdown_it import MarkdownIt
from mdit_py_plugins.tasklists import tasklists_plugin
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build" / "site"
STATIC = ROOT / "site" / "static"

CONTENT_DIRS = ["docs", "modules", "projects", "solutions", "progress", "scripts", "docker", "src"]
ROOT_FILES = ["README.md", "Makefile", "pyproject.toml", "conftest.py"]
SOURCE_SUFFIXES = {".py", ".sql", ".kql", ".yml", ".yaml", ".tf", ".bicep", ".toml", ".json"}
SOURCE_NAMES = {"Makefile", "Dockerfile"}
LEXERS = {
    ".json": "json",
    ".py": "python",
    ".sql": "sql",
    ".kql": "kusto",
    ".yml": "yaml",
    ".yaml": "yaml",
    ".tf": "terraform",
    ".bicep": "bicep",
    ".toml": "toml",
    "Makefile": "make",
    "Dockerfile": "docker",
}
LANG_NAMES = {
    "sql": "SQL",
    "python": "Python",
    "bash": "Shell",
    "yaml": "YAML",
    "hcl": "Terraform",
    "bicep": "Bicep",
    "kusto": "KQL",
    "kql": "KQL",
}
SECTION_KINDS = {
    "why this matters": "why",
    "common mistakes": "mistakes",
    "recap": "recap",
    "check yourself": "check",
    "practice": "practice",
}
LEVELS = {"easy": "Easy", "medium": "Medium", "hard": "Hard", "transformations": "Hard"}
FAVICON = (
    "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'>"
    "<rect width='16' height='16' rx='3' fill='%23ff7800'/></svg>"
)
REFERENCE_DOCS = [
    ("docs/resources.md", "Resources"),
    ("docs/datasets.md", "Datasets"),
    ("docs/events.md", "Events"),
    ("progress/PROGRESS.md", "Progress tracker"),
]

esc = functools.partial(html.escape, quote=True)


@dataclass
class Page:
    url: str  # path inside the site, e.g. modules/01_x/index.html
    title: str
    body: str = ""
    kind: str = "doc"
    toc: list[tuple[int, str, str]] = field(default_factory=list)  # (level, anchor, text)
    crumbs: str = ""
    anchors: set[str] = field(default_factory=set)


@dataclass
class Module:
    dir: str  # modules/01_sql_for_data_engineering
    number: str
    title: str
    hands_on: str = ""
    certs: str = ""
    lessons: list[str] = field(default_factory=list)  # repo paths
    labs: list[str] = field(default_factory=list)
    cheatsheet: str | None = None
    exercises: bool = False


# ---------------------------------------------------------------------------- repository files


def wanted(path: Path) -> bool:
    rel = path.relative_to(ROOT)
    if any(p.startswith(".") or p == "__pycache__" or p.endswith(".egg-info") for p in rel.parts):
        return False
    return path.suffix == ".md" or path.suffix in SOURCE_SUFFIXES or path.name in SOURCE_NAMES


def repo_files() -> list[str]:
    files = [ROOT / f for f in ROOT_FILES]
    for d in CONTENT_DIRS:
        files += sorted((ROOT / d).rglob("*"))
    return [f.relative_to(ROOT).as_posix() for f in files if f.is_file() and wanted(f)]


def repo_dirs(files: list[str]) -> set[str]:
    dirs = set()
    for f in files:
        parent = posixpath.dirname(f)
        while parent:
            dirs.add(parent)
            parent = posixpath.dirname(parent)
    return dirs


def url_for(rel: str, dirs: set[str]) -> str:
    """Map a repository path (file or directory) to its page in the site."""
    if rel in ("", "."):
        return "index.html"
    if rel in dirs:
        return f"{rel}/index.html"
    if rel == "README.md":
        return "overview.html"
    if posixpath.basename(rel) == "README.md":
        return f"{posixpath.dirname(rel)}/index.html"
    if rel.endswith(".md"):
        return rel[:-3] + ".html"
    return rel + ".html"


def relative(from_url: str, to_url: str) -> str:
    return posixpath.relpath(to_url, posixpath.dirname(from_url) or ".")


def slugify(text: str) -> str:
    """GitHub's heading anchors, so links written for GitHub keep working."""
    return re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")


def plain(markdown_text: str) -> str:
    return re.sub(r"\[([^\]]*)\]\([^)]*\)|\*|`", lambda m: m.group(1) or "", markdown_text).strip()


def table_rows(text: str, header_start: str) -> list[list[str]]:
    """Cells of the Markdown table whose header line starts with ``header_start``."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith(header_start):
            rows = []
            for row in lines[i + 2 :]:
                if not row.startswith("|"):
                    break
                rows.append([c.strip() for c in row.strip().strip("|").split("|")])
            return rows
    return []


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def h1_of(rel: str) -> str:
    m = re.search(r"^# (.+)$", read(rel), re.M)
    return plain(m.group(1)) if m else posixpath.basename(rel)


# ---------------------------------------------------------------------------- code blocks


def highlight_code(code: str, lang: str) -> str:
    try:
        lexer = get_lexer_by_name(lang or "text")
    except ClassNotFound:
        lexer = get_lexer_by_name("text")
    return highlight(code, lexer, HtmlFormatter(nowrap=True))


def code_block(code: str, lang: str = "", label: str | None = None, copy: bool = True, cls: str = "") -> str:
    name = label if label is not None else LANG_NAMES.get(lang, "")
    button = '<button type="button" class="copy">Copy</button>' if copy else ""
    bar = f"<figcaption><span>{esc(name)}</span>{button}</figcaption>" if name or copy else ""
    return f'<figure class="code {cls}">{bar}<pre><code>{highlight_code(code, lang)}</code></pre></figure>\n'


def render_fence(renderer, tokens, idx, options, env) -> str:
    token = tokens[idx]
    lang, _, flag = token.info.strip().partition(" ")
    if lang in ("", "text"):
        return code_block(token.content, "", copy=False, cls="plain")
    name = LANG_NAMES.get(lang, lang)
    if flag == "setup":
        name += " · setup, runs before every example on this page"
    return code_block(token.content, lang, label=name, cls="example" if flag == "run" else "")


# ---------------------------------------------------------------------------- the builder


class Site:
    def __init__(self) -> None:
        self.files = repo_files()
        self.dirs = repo_dirs(self.files)
        self.pages: dict[str, Page] = {}
        self.links: list[tuple[str, str, str]] = []  # (from page, to page, anchor) to verify
        self.broken: list[str] = []
        self.search: list[dict] = []
        self.exercise_anchors: dict[str, dict[str, str]] = {}  # module dir -> name -> anchor
        self.md = MarkdownIt("commonmark", {"html": True, "linkify": True}).enable(["table", "linkify"])
        self.md.linkify.set({"fuzzy_link": False})  # otherwise "easy.py" becomes a link
        self.md.use(tasklists_plugin)
        self.md.add_render_rule("fence", render_fence)
        self.modules = self.find_modules()
        self.test_ids = self.find_test_ids()

    # -------------------------------------------------------------- discovery

    def find_modules(self) -> list[Module]:
        curriculum = {}
        for cells in table_rows(read("README.md"), "| # | Module"):
            title = re.match(r"\[([^\]]+)\]", cells[1])
            extra = cells[1].partition("·")[2].strip()
            curriculum[cells[0]] = (title.group(1) if title else plain(cells[1]), extra, cells[2], cells[3])
        modules = []
        for d in sorted(x for x in self.dirs if re.fullmatch(r"modules/\d\d_[^/]+", x)):
            number = d.split("/")[1][:2]
            title, extra, hands_on, certs = curriculum.get(number, (h1_of(f"{d}/README.md"), "", "", ""))
            m = Module(d, number, title, plain(hands_on), certs)
            if extra:
                m.hands_on = f"{m.hands_on} · {extra}"
            m.lessons = [f for f in self.files if f.startswith(f"{d}/lessons/") and f.endswith(".md")]
            m.labs = [f for f in self.files if f.startswith(f"{d}/labs/")]
            m.cheatsheet = f"{d}/cheatsheet.md" if f"{d}/cheatsheet.md" in self.files else None
            m.exercises = bool(self.exercise_files(d))
            modules.append(m)
        return modules

    def exercise_files(self, module_dir: str) -> list[str]:
        return [
            f
            for f in self.files
            if (f.startswith(f"{module_dir}/exercises/") or f == f"{module_dir}/exercises.sql")
            and not f.endswith((".md", "__init__.py"))
        ]

    def find_test_ids(self) -> dict[str, str]:
        """Test ids per module (function names and parametrized cases), to build `pytest -k` commands."""
        ids: dict[str, str] = {}
        for f in self.files:
            m = re.match(r"modules/([^/]+)/tests/test_\w+\.py$", f)
            if not m:
                continue
            found = re.findall(r"def (test_\w+)", read(f))
            if f.endswith("graded.py"):  # parametrized over the reference solutions
                solutions = [s for s in self.files if s.startswith(f"solutions/{m.group(1)}/")]
                for ref in solutions:
                    if ref.endswith(".sql"):
                        found.append(posixpath.basename(ref)[:-4])
                    elif ref.endswith(".py"):
                        found += re.findall(r"^def (\w+)", read(ref), re.M)
            module_dir = f"modules/{m.group(1)}"
            ids[module_dir] = f"{ids.get(module_dir, '')} {' '.join(found)}"
        return ids

    def test_command(self, module_dir: str, name: str) -> str:
        ids = self.test_ids.get(module_dir, "")
        numbered = re.match(r"([emh]\d\d)_(\w+)", name)
        key = name
        if numbered:  # graded cases are picked by number; the others by the words of their test
            graded = re.search(rf"(?<!\S){name}(?!\S)", ids) and f"test_{name[1:]}" not in ids
            key = numbered.group(1) if graded else numbered.group(2)
        return f"uv run pytest {module_dir}" + (f" -k {key}" if key in ids else "")

    # -------------------------------------------------------------- links

    def link(self, page_url: str, target: str, anchor: str = "") -> str:
        """Relative href from ``page_url`` to the site page ``target``; verified after the build."""
        self.links.append((page_url, target, anchor))
        return relative(page_url, target) + (f"#{anchor}" if anchor else "")

    def to(self, page_url: str, rel: str, anchor: str = "") -> str:
        return self.link(page_url, url_for(rel, self.dirs), anchor)

    def rewrite_href(self, href: str, source: str, page_url: str) -> str:
        if re.match(r"[a-z]+:", href):
            return href
        path, _, anchor = href.partition("#")
        if not path:
            self.links.append((page_url, page_url, anchor))
            return href
        rel = posixpath.normpath(posixpath.join(posixpath.dirname(source), path))
        if rel != "." and rel not in self.dirs and rel not in self.files:
            self.broken.append(f"{source}: link to missing file {href}")
            return href
        return self.to(page_url, rel, anchor)

    def code_reference(self, text: str, source: str, page_url: str) -> str | None:
        """Turn an inline `exercises/x.sql` or `h01_latest_record` into a link."""
        m = re.match(r"(modules/[^/]+)", source)
        module_dir = m.group(1) if m else None
        stem = posixpath.splitext(posixpath.basename(text))[0]
        anchors = self.exercise_anchors.get(module_dir or "", {})
        if stem in anchors and (text == stem or text.startswith("exercises/")):
            return self.link(page_url, f"{module_dir}/exercises.html", anchors[stem])
        if "/" not in text and "." not in text:
            return None
        for base in (posixpath.dirname(source), module_dir or "", ""):
            rel = posixpath.normpath(posixpath.join(base, text))
            if rel in self.files and rel != source:
                return self.to(page_url, rel)
        return None

    # -------------------------------------------------------------- markdown

    def render_markdown(self, text: str, source: str, page: Page) -> str:
        """Render one Markdown document into ``page``: anchors, links, sections and lesson header."""
        meta = ""
        m = re.search(r"^\*\*Time:\*\*\s*(.+?)\s*·\s*\*\*You will be able to:\*\*\s*(.+?)\n[ \t]*\n", text, re.M | re.S)
        if m:
            meta = (
                f'<dl class="meta"><div><dt>Time</dt><dd>{self.md.renderInline(m.group(1))}</dd></div>'
                f"<div><dt>You will be able to</dt><dd>{self.md.renderInline(' '.join(m.group(2).split()))}</dd></div>"
            )
            seed = re.search(r"<!-- seed: (\S+) -->", text)
            if seed:
                href = self.to(page.url, seed.group(1))
                name = posixpath.basename(seed.group(1))
                link = f'<a href="{href}"><code>{esc(name)}</code></a>'
                meta += f"<div><dt>Data</dt><dd>examples run on {link}</dd></div>"
            meta += "</dl>\n"
            text = text[: m.start()] + text[m.end() :]
        text = text.replace("<!-- result -->\n", '<div class="result">\n\n').replace("<!-- /result -->", "\n</div>")
        text = re.sub(r"<!--.*?-->\n?", "", text, flags=re.S)

        env: dict = {}
        tokens = self.md.parse(text, env)
        out, i, seen, section_open, has_h1 = [], 0, {}, False, False
        section = {"anchor": "", "title": "", "text": []}

        def flush_search() -> None:
            body = " ".join(" ".join(section["text"]).split())
            if body and page.kind != "solution":
                url = page.url + (f"#{section['anchor']}" if section["anchor"] else "")
                self.search.append({"u": url, "p": page.title, "s": section["title"], "t": body})

        while i < len(tokens):
            token = tokens[i]
            if token.type == "heading_open":
                inline = tokens[i + 1]
                title = plain(inline.content)
                slug = slugify(title)
                if slug in seen:
                    seen[slug] += 1
                    slug = f"{slug}-{seen[slug]}"
                else:
                    seen[slug] = 0
                if token.tag == "h1" and not has_h1:  # shown in the page header instead
                    has_h1, page.title = True, title
                    page.anchors.add(slug)
                    i += 3
                    continue
                token.attrSet("id", slug)
                page.anchors.add(slug)
                if token.tag in ("h2", "h3"):
                    page.toc.append((int(token.tag[1]), slug, title))
                if token.tag == "h2":
                    flush_search()
                    section = {"anchor": slug, "title": title, "text": []}
                    kind = SECTION_KINDS.get(re.sub(r"^[\d.]+\s*", "", title).lower(), "plain")
                    if section_open:
                        out.append(self.html_token("</section>\n"))
                    out.append(self.html_token(f'<section class="sec sec-{kind}">\n'))
                    section_open = True
            elif token.type == "hr" and (i + 1 == len(tokens) or tokens[i + 1].type == "heading_open" or not out):
                i += 1
                continue
            elif token.type == "inline":
                self.rewrite_inline(token, source, page.url)
                section["text"].append(plain(token.content))
            elif token.type == "fence":
                section["text"].append(token.content)
            out.append(token)
            i += 1
        if section_open:
            out.append(self.html_token("</section>\n"))
        flush_search()

        body = self.md.renderer.render(out, self.md.options, env)
        body = body.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
        return meta + body

    def html_token(self, content: str):
        token = self.md.parse("<div></div>")[0]
        token.content = content
        return token

    def rewrite_inline(self, token, source: str, page_url: str) -> None:
        children, depth = [], 0
        for child in token.children or []:
            if child.type == "link_open":
                depth += 1
                child.attrSet("href", self.rewrite_href(child.attrGet("href"), source, page_url))
            elif child.type == "link_close":
                depth -= 1
            elif child.type == "code_inline" and not depth:
                href = self.code_reference(child.content, source, page_url)
                if href:
                    opening, closing = self.md.parseInline("[x](y)")[0].children[::2]
                    opening.attrs = {"href": href, "class": "ref"}
                    children += [opening, child, closing]
                    continue
            children.append(child)
        token.children = children

    # -------------------------------------------------------------- pages

    def add(self, page: Page) -> Page:
        self.pages[page.url] = page
        return page

    def markdown_page(self, rel: str) -> Page:
        url = url_for(rel, self.dirs)
        kind = "solution" if rel.startswith("solutions/") else "doc"
        if "/lessons/" in rel:
            kind = "lesson"
        page = self.add(Page(url, h1_of(rel), kind=kind))
        page.body = self.render_markdown(read(rel), rel, page)
        if kind == "solution":
            page.body = gate(page.body)
        return page

    def source_page(self, rel: str) -> None:
        url = url_for(rel, self.dirs)
        name = posixpath.basename(rel)
        lang = LEXERS.get(posixpath.splitext(name)[1] or name, "text")
        solution = rel.startswith("solutions/")
        page = self.add(Page(url, name, kind="solution" if solution else "source"))
        body = f'<p class="path"><code>{esc(rel)}</code></p>' + code_block(read(rel), lang, cls="file")
        page.body = gate(body) if solution else body

    def listing_page(self, rel: str) -> None:
        url = f"{rel}/index.html"
        if url in self.pages:
            return
        page = self.add(Page(url, f"{rel}/", kind="listing"))
        children = sorted({f"{rel}/{f[len(rel) + 1 :].split('/')[0]}" for f in self.files if f.startswith(f"{rel}/")})
        items = ""
        for child in children:
            name = posixpath.basename(child) + ("/" if child in self.dirs else "")
            items += f'<li><a href="{self.to(url, child)}"><code>{esc(name)}</code></a></li>'
        page.body = f'<ul class="listing">{items}</ul>'

    # -------------------------------------------------------------- exercises

    def parse_exercises(self, module: Module) -> list[tuple[str, str, list[dict]]]:
        """(group title, group introduction, exercises) read from the headers and docstrings."""
        groups: dict[str, tuple[str, list[dict]]] = {}
        for rel in self.exercise_files(module.dir):
            name = posixpath.basename(rel)
            stem, suffix = posixpath.splitext(name)
            text = read(rel)
            if suffix == ".py":
                tree = ast.parse(text)
                items = []
                for node in tree.body:
                    public = isinstance(node, (ast.FunctionDef, ast.ClassDef)) and not node.name.startswith("_")
                    if public and not given(node):
                        items.append(
                            {
                                "name": node.name,
                                "file": rel,
                                "doc": ast.get_docstring(node) or "",
                                "signature": signature(node),
                                "lesson": None,
                                "note": "",
                            }
                        )
                title = LEVELS.get(stem, stem.replace("_", " ").capitalize())
                intro = (ast.get_docstring(tree) or "").split("\n\n")[0]
                groups.setdefault(title, (intro, []))[1].extend(items)
                continue
            if suffix == ".json":  # a Data Factory pipeline: the task is its description
                props = json.loads(text)["properties"]
                lesson = re.search(r"lesson (\d+)", " ".join(props.get("annotations", [])))
                fields = [("Task", props.get("description", ""))]
                for key in ("parameters", "variables"):
                    if key in props:
                        fields.append((key.capitalize(), ", ".join(props[key])))
                fields.append(("Try it", f"uv run python -m de_course.adf {rel}"))
                level = posixpath.basename(posixpath.dirname(rel))
                groups.setdefault(LEVELS.get(level, level), ("", []))[1].append(
                    {
                        "name": stem,
                        "file": rel,
                        "fields": fields,
                        "signature": "",
                        "lesson": int(lesson.group(1)) if lesson else None,
                        "note": "",
                    }
                )
                continue
            header = comment_header(text, "//" if suffix == ".kql" else "--")
            first = re.match(r"(\w+) \((easy|medium|hard)\) · (.+)", header[0]) if header else None
            if first:
                stem_, level, rest = first.groups()
                lesson = re.fullmatch(r"lesson (\d+)", rest)
                item = {
                    "name": stem_,
                    "file": rel,
                    "fields": sql_fields(header[1:]),
                    "signature": "",
                    "lesson": int(lesson.group(1)) if lesson else None,
                    "note": "" if lesson else rest,
                }
                groups.setdefault(LEVELS[level], ("", []))[1].append(item)
            else:
                body = text if suffix in (".sql", ".kql") else "\n".join(header)
                groups.setdefault(stem.replace("_", " ").capitalize(), ("", []))[1].append(
                    {
                        "name": stem,
                        "file": rel,
                        "code": body,
                        "lang": LEXERS.get(suffix, "text"),
                        "signature": "",
                        "lesson": None,
                        "note": "",
                    }
                )
        order = ["Easy", "Medium", "Hard"]
        return [
            (title, *groups[title])
            for title in sorted(groups, key=lambda t: order.index(t) if t in order else len(order))
        ]

    def exercises_page(self, module: Module) -> None:
        url = f"{module.dir}/exercises.html"
        page = self.add(Page(url, f"Exercises · {module.title}", kind="exercises"))
        parts = [
            '<p class="lead">Write your answer in the file shown under each exercise, then run its test. '
            "A reference solution stays closed until you ask for it; try first.</p>"
        ]
        for title, intro, items in self.parse_exercises(module):
            slug = slugify(title)
            page.anchors.add(slug)
            page.toc.append((2, slug, f"{title} ({len(items)})"))
            parts.append(f'<section class="sec"><h2 id="{slug}">{esc(title)}</h2>')
            if intro:
                parts.append(f'<p class="muted">{esc(intro)}</p>')
            for item in items:
                parts.append(self.exercise_html(module, page, item))
            parts.append("</section>")
        page.body = "\n".join(parts)

    def exercise_html(self, module: Module, page: Page, item: dict) -> str:
        name = item["name"]
        page.anchors.add(name)
        page.toc.append((3, name, name))
        tags = ""
        if item["lesson"] and item["lesson"] <= len(module.lessons):
            href = self.to(page.url, module.lessons[item["lesson"] - 1])
            tags = f'<a href="{href}">Lesson {item["lesson"]}</a>'
        elif item["note"]:
            tags = f"<span>{esc(item['note'])}</span>"
        if "fields" in item:
            seed = next((f for f in self.files if f.startswith(f"{module.dir}/data/") and f.endswith(".sql")), "")
            data = self.to(page.url, seed) if seed else ""
            rows = []
            for key, value in item["fields"]:
                shown = esc(value)
                if data:
                    local = seed.removeprefix(f"{module.dir}/")
                    shown = shown.replace(local, f'<a href="{data}">{local}</a>')
                layout = ' class="mono"' if "\n" in value or key.startswith(("Table", "Try it")) else ""
                rows.append(f"<dt>{esc(key)}</dt><dd{layout}>{shown}</dd>")
            statement = f'<dl class="spec">{"".join(rows)}</dl>'
            text = " ".join(v for _, v in item["fields"])
        elif "code" in item:
            statement = code_block(item["code"], item["lang"], cls="file")
            text = item["code"]
        else:
            statement = code_block(item["signature"], "python", label="Signature", copy=False, cls="signature")
            statement += f'<div class="docstring">{docstring_html(item["doc"])}</div>'
            text = item["doc"]

        command = ""
        if f"{module.dir}/tests" in self.dirs and "code" not in item:
            command = self.test_command(module.dir, name)
        href = self.to(page.url, item["file"])
        footer = f'<div class="where"><span>Write in</span><a href="{href}"><code>{esc(item["file"])}</code></a></div>'
        if command:
            button = '<button type="button" class="copy">Copy</button>'
            footer += f'<div class="run"><code>{esc(command)}</code>{button}</div>'

        solution = self.solution_for(module.dir, item["file"])
        if solution:
            footer += f'<p class="solution"><a href="{self.to(page.url, solution)}">Reference solution</a></p>'

        self.search.append({"u": f"{page.url}#{name}", "p": page.title, "s": name, "t": " ".join(text.split())})
        return (
            f'<article class="exercise" id="{name}"><header><h3>{esc(name)}</h3><span class="tags">{tags}</span>'
            f'<label class="done-box"><input type="checkbox" data-done="{page.url}#{name}"> Solved</label></header>'
            f"{statement}<footer>{footer}</footer></article>"
        )

    def solution_for(self, module_dir: str, exercise: str) -> str | None:
        folder = "solutions/" + posixpath.basename(module_dir)
        inside = exercise.removeprefix(f"{module_dir}/exercises/").removeprefix(f"{module_dir}/")
        for name in (inside, inside.replace("_exercises", "_solutions"), inside.replace("exercises", "solutions")):
            if f"{folder}/{name}" in self.files:
                return f"{folder}/{name}"
        return None

    def add_file_list(self, directory: str) -> None:
        """End a module or project page with links to its code, so none of it is hidden."""
        files = [
            f
            for f in self.files
            if f.startswith(f"{directory}/")
            and not f.endswith((".md", "__init__.py"))
            and not f.startswith((f"{directory}/exercises", f"{directory}/lessons/"))
        ]
        if not files:
            return
        page = self.pages[url_for(directory, self.dirs)]
        items = "".join(
            f'<li><a href="{self.to(page.url, f)}"><code>{esc(f.removeprefix(directory + "/"))}</code></a></li>'
            for f in files
        )
        page.anchors.add("files-here")
        page.toc.append((2, "files-here", "Files"))
        page.body += f'<section class="sec"><h2 id="files-here">Files</h2><ul class="listing">{items}</ul></section>'

    # -------------------------------------------------------------- home

    def home_page(self) -> None:
        url = "index.html"
        readme = read("README.md")
        page = self.add(Page(url, h1_of("README.md"), kind="home"))
        intro = readme.split("\n\n")[1]
        parts = [f'<p class="lead">{self.md.renderInline(" ".join(intro.split()))}</p>']
        parts.append('<p class="continue" id="continue" hidden></p>')

        parts.append('<section class="sec"><h2 id="modules">Modules</h2><ol class="modules">')
        page.anchors.add("modules")
        page.toc.append((2, "modules", "Modules"))
        for m in self.modules:
            lessons = " ".join(url_for(f, self.dirs) for f in m.lessons)
            count = f'<span class="count" data-lessons="{lessons}"></span>' if lessons else ""
            parts.append(
                f'<li><span class="num">{m.number}</span><div><a href="{self.to(url, m.dir)}">{esc(m.title)}</a>'
                f'<p>{esc(m.hands_on)}</p></div><span class="certs">{esc(m.certs)}{count}</span></li>'
            )
        parts.append("</ol></section>")

        how = read("docs/how-to-study.md")
        weeks = table_rows(how, "| Week |")
        parts.append('<section class="sec"><h2 id="plan">Study plan</h2><ol class="plan">')
        page.anchors.add("plan")
        page.toc.append((2, "plan", "Study plan"))
        for week, dates, study, build, milestone in weeks:
            attrs, label = "", week.capitalize()
            span = week_span(dates)
            if week.isdigit() and span:
                attrs, label = f' data-start="{span[0]}" data-end="{span[1]}"', f"Week {week}"
            rows = "".join(
                f"<dt>{k}</dt><dd>{self.plan_cell(v, url)}</dd>"
                for k, v in (("Study", study), ("Build", build), ("Milestone", milestone))
                if v
            )
            parts.append(f"<li{attrs}><h3>{esc(label)} <span>{esc(dates)}</span></h3><dl>{rows}</dl></li>")
        parts.append("</ol></section>")

        parts.append('<section class="sec"><h2 id="projects">Projects</h2><ol class="projects">')
        page.anchors.add("projects")
        page.toc.append((2, "projects", "Projects"))
        for d in self.project_dirs():
            title = h1_of(f"{d}/README.md")
            parts.append(f'<li><a href="{self.to(url, d)}">{esc(title)}</a></li>')
        parts.append("</ol></section>")
        page.body = "\n".join(parts)

    def plan_cell(self, cell: str, page_url: str) -> str:
        """Render a cell of the plan table, linking module numbers such as '01 SQL'."""
        by_number = {m.number: m for m in self.modules}

        def module_link(m: re.Match) -> str:
            mod = by_number.get(m.group(1))
            return f"[{m.group(0)}](../{mod.dir}/)" if mod else m.group(0)

        cell = re.sub(r"(?<![\w\[/])(\d\d) (?:Data Factory|[A-Za-z]+(?:/[A-Za-z]+)?)", module_link, cell)
        token = self.md.parseInline(cell)[0]
        self.rewrite_inline(token, "docs/how-to-study.md", page_url)
        return self.md.renderer.render([token], self.md.options, {})

    def project_dirs(self) -> list[str]:
        return sorted(x for x in self.dirs if re.fullmatch(r"projects/p\d_[^/]+", x))

    # -------------------------------------------------------------- navigation

    def nav_groups(self) -> list[tuple[str, list]]:
        """(group, entries). An entry is (url, label) or (module, [(url, label)])."""

        def doc(rel: str, label: str | None = None) -> tuple[str, str]:
            return url_for(rel, self.dirs), label or h1_of(rel)

        start = [
            ("index.html", "Home"),
            doc("README.md", "Course overview"),
            doc("docs/how-to-study.md", "How to study"),
            doc("docs/setup.md", "Setup"),
            doc("docs/free-labs.md", "Free labs"),
        ]
        modules = []
        for m in self.modules:
            items = [doc(f"{m.dir}/README.md", "Overview")]
            for n, lesson in enumerate(m.lessons, 1):
                title = re.sub(r"^Lesson \d+ · ", "", h1_of(lesson))
                items.append((url_for(lesson, self.dirs), f"{n}. {title}"))
            items += [doc(f, h1_of(f)) for f in m.labs if f.endswith(".md")]
            if m.cheatsheet:
                items.append(doc(m.cheatsheet, "Cheat sheet"))
            if m.exercises:
                items.append((f"{m.dir}/exercises.html", "Exercises"))
            code_labs = [f for f in m.labs if not f.endswith(".md")]
            items += [(url_for(f, self.dirs), posixpath.basename(f)) for f in code_labs]
            modules.append((m, items))
        projects = [doc("projects/README.md", "All projects")]
        projects += [doc(f"{d}/README.md") for d in self.project_dirs()]
        certs = [doc("docs/certifications/README.md", "Roadmap")]
        certs += [
            doc(f, h1_of(f).split(" · ")[0])
            for f in self.files
            if f.startswith("docs/certifications/") and not f.endswith("README.md")
        ]
        interview = [doc("docs/interview-prep/README.md", "Overview")]
        interview += [
            doc(f) for f in self.files if f.startswith("docs/interview-prep/") and not f.endswith("README.md")
        ]
        reference = [doc(f, label) for f, label in REFERENCE_DOCS]
        return [
            ("Start", start),
            ("Modules", modules),
            ("Projects", projects),
            ("Certifications", certs),
            ("Interview prep", interview),
            ("Reference", reference),
        ]

    # -------------------------------------------------------------- output

    def build(self) -> None:
        # Exercise anchors first, so lessons can link to the exercises they mention.
        for m in self.modules:
            self.exercise_anchors[m.dir] = {
                item["name"]: item["name"] for _, _, items in self.parse_exercises(m) for item in items
            }
        for rel in self.files:
            if rel.endswith(".md"):
                self.markdown_page(rel)
            else:
                self.source_page(rel)
        for m in self.modules:
            if m.exercises:
                self.exercises_page(m)
        for d in sorted(self.dirs):
            self.listing_page(d)
        for d in [m.dir for m in self.modules] + self.project_dirs():
            self.add_file_list(d)
        self.home_page()

        for from_url, to_url, anchor in self.links:
            if to_url not in self.pages:
                self.broken.append(f"{from_url}: link to missing page {to_url}")
            elif anchor and anchor not in self.pages[to_url].anchors:
                self.broken.append(f"{from_url}: missing anchor {to_url}#{anchor}")

    def write(self) -> None:
        shutil.rmtree(OUT, ignore_errors=True)
        groups = self.nav_groups()
        order, labels = [], {}
        for _, entries in groups:
            for first, second in entries:
                for url, label in second if isinstance(first, Module) else [(first, second)]:
                    order.append(url)
                    labels[url] = f"{first.title}: {label}" if isinstance(first, Module) else label
        module_of = {url: m for m in self.modules for url in self.pages if url.startswith(f"{m.dir}/")}
        for url, page in self.pages.items():
            target = OUT / url
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(self.layout(page, groups, order, labels, module_of.get(url)), encoding="utf-8")
        shutil.copytree(STATIC, OUT / "assets")
        data = json.dumps(self.search, ensure_ascii=False)
        (OUT / "assets" / "search-index.js").write_text(f"window.SEARCH_INDEX={data};\n", encoding="utf-8")

    def layout(self, page: Page, groups, order, labels, module: Module | None) -> str:
        url = page.url
        root = relative(url, "index.html")[: -len("index.html")]

        def item(target: str, label: str) -> str:
            current = ' aria-current="page"' if target == url else ""
            return f'<li><a href="{relative(url, target)}" data-url="{target}"{current}>{esc(label)}</a></li>'

        nav = []
        for name, entries in groups:
            nav.append(f"<h2>{name}</h2><ul>")
            for first, second in entries:
                if isinstance(first, Module):
                    is_open = " open" if first is module else ""
                    links = "".join(item(u, label) for u, label in second)
                    nav.append(
                        f'<li><details{is_open}><summary><span class="num">{first.number}</span>{esc(first.title)}'
                        f"</summary><ul>{links}</ul></details></li>"
                    )
                else:
                    nav.append(item(first, second))
            nav.append("</ul>")

        crumbs = [f'<a href="{root}index.html">Course</a>']
        if module:
            crumbs.append(f'<a href="{relative(url, module.dir + "/index.html")}">Module {module.number}</a>')
            lessons = [url_for(f, self.dirs) for f in module.lessons]
            if url in lessons:
                crumbs.append(f"Lesson {lessons.index(url) + 1} of {len(lessons)}")

        toc = ""
        if len(page.toc) > 1:
            items = "".join(f'<li class="l{lvl}"><a href="#{a}">{esc(t)}</a></li>' for lvl, a, t in page.toc)
            toc = f'<aside class="toc"><h2>On this page</h2><ul>{items}</ul></aside>'

        pager = ""
        if url in order:
            i = order.index(url)
            prev = order[i - 1] if i > 0 else None
            nxt = order[i + 1] if i + 1 < len(order) else None
            for target, rel_name, word in ((prev, "prev", "Previous"), (nxt, "next", "Next")):
                if target:
                    pager += (
                        f'<a rel="{rel_name}" href="{relative(url, target)}">'
                        f"<small>{word}</small>{esc(labels[target])}</a>"
                    )
            pager = f'<nav class="pager">{pager}</nav>'

        done = ""
        if page.kind == "lesson":
            box = f'<input type="checkbox" data-done="{url}">'
            done = f'<label class="studied">{box} I have studied this lesson</label>'
        predict = ""
        if 'class="result"' in page.body:
            predict = (
                '<button type="button" id="predict" aria-pressed="false" '
                'title="Hide every output so you can predict it first">Hide outputs</button>'
            )

        return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(page.title)} · Data Engineering</title>
<script>try{{const t=localStorage.getItem("theme");if(t)document.documentElement.dataset.theme=t;
if(localStorage.getItem("focus")==="1")document.documentElement.classList.add("focus")}}catch(e){{}}</script>
<link rel="stylesheet" href="{root}assets/style.css">
<link rel="icon" href="{FAVICON}">
</head>
<body data-root="{root}" data-url="{url}" data-kind="{page.kind}">
<a class="skip" href="#main">Skip to content</a>
<header class="topbar">
  <button type="button" id="menu" aria-label="Course menu">Menu</button>
  <a class="brand" href="{root}index.html">Data Engineering</a>
  <span class="crumbs">{" <i>/</i> ".join(crumbs)}</span>
  <span class="tools">
    <button type="button" id="search-open">Search <kbd>/</kbd></button>
    {predict}
    <button type="button" id="focus" aria-pressed="false" title="Hide the side panels (f)">Focus <kbd>f</kbd></button>
    <button type="button" id="theme" title="Switch between light and dark">Theme</button>
  </span>
</header>
<div class="layout">
<nav class="sidebar" aria-label="Course">{"".join(nav)}</nav>
<main id="main">
<article class="prose kind-{page.kind}">
<h1>{esc(page.title)}</h1>
{page.body}
{done}
</article>
{pager}
</main>
{toc}
</div>
<dialog id="search" aria-label="Search the course">
  <input type="search" placeholder="Search lessons, exercises, docs" autocomplete="off" spellcheck="false">
  <ul></ul>
  <p>Enter opens · ↑ ↓ moves · Esc closes</p>
</dialog>
<script src="{root}assets/app.js" defer></script>
</body>
</html>
"""


# ---------------------------------------------------------------------------- exercise helpers


def gate(body: str) -> str:
    return (
        '<div class="gate"><p>This is a reference solution. Try the exercise first; after reading it, close it '
        'and write it again from memory.</p><button type="button">Show solution</button></div>'
        f'<div class="gated" hidden>{body}</div>'
    )


def given(node: ast.FunctionDef | ast.ClassDef) -> bool:
    """Exception classes come with the exercise file; they are not something to write."""
    return isinstance(node, ast.ClassDef) and any(ast.unparse(b).endswith(("Error", "Exception")) for b in node.bases)


def signature(node: ast.FunctionDef | ast.ClassDef) -> str:
    if isinstance(node, ast.ClassDef):
        methods = [
            signature(n)
            for n in node.body
            if isinstance(n, ast.FunctionDef) and (n.name == "__init__" or not n.name.startswith("_"))
        ]
        return "\n".join([f"class {node.name}:", *("    " + m for m in methods)])
    returns = f" -> {ast.unparse(node.returns)}" if node.returns else ""
    return f"def {node.name}({ast.unparse(node.args)}){returns}"


def docstring_html(doc: str) -> str:
    """Prose is re-flowed; lists and indented examples keep their lines; ``code`` becomes <code>."""
    out = []
    for block in re.split(r"\n\s*\n", doc):
        if not block.strip():
            continue
        block = re.sub(r"(?<=[^\n:])\n(?![ \t]|- |\d+\. )", " ", block)  # undo source line wrapping
        shown = re.sub(r"``?([^`]+)``?", r"<code>\1</code>", esc(block))
        out.append(f"<p>{shown}</p>")
    return "".join(out)


def comment_header(text: str, mark: str) -> list[str]:
    lines = []
    for line in text.splitlines():
        if not line.startswith(mark):
            break
        lines.append(line[len(mark) :].removeprefix(" "))
    return lines


def sql_fields(lines: list[str]) -> list[tuple[str, str]]:
    """Split an exercise header into (label, text) pairs such as Data, Task and Output columns."""
    fields: list[list[str]] = []
    for line in lines:
        if line.startswith(("Write your query", "Your answer below")):
            continue
        m = re.match(r"(Data|Task|Output columns|ORDER BY|Tables?):\s*(.*)", line)
        if m:
            fields.append([m.group(1), m.group(2)])
        elif not fields or (fields[-1][0].startswith("Table") and not re.match(r"\s|\w+\(", line)):
            fields.append(["Task", line])  # prose after a table list starts the task
        elif line.startswith(" ") or fields[-1][0].startswith("Table"):
            fields[-1][1] += "\n" + line
        else:
            fields[-1][1] += " " + line
    return [(k, v.strip("\n")) for k, v in fields]


def week_span(dates: str) -> tuple[str, str] | None:
    """'Jan 4 to 10' -> ISO start and end dates of the 2027 plan."""
    m = re.fullmatch(r"([A-Z][a-z]{2}) (\d+) to (?:([A-Z][a-z]{2}) )?(\d+)", dates)
    if not m:
        return None
    month, first, end_month, last = m.groups()
    parse = lambda mon, day: dt.datetime.strptime(f"{day} {mon} 2027", "%d %b %Y").date().isoformat()  # noqa: E731
    return parse(month, first), parse(end_month or month, last)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--serve", action="store_true", help="serve the built site on localhost")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()

    site = Site()
    site.build()
    if site.broken:
        print("Broken links:", *sorted(set(site.broken)), sep="\n  ")
        return 1
    site.write()
    print(f"{len(site.pages)} pages -> {os.path.relpath(OUT, ROOT)}/index.html")
    if args.serve:
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
        host = os.environ.get("DE_SITE_HOST", "127.0.0.1")
        with http.server.ThreadingHTTPServer((host, args.port), handler) as server:
            print(f"http://localhost:{args.port}  (Ctrl+C to stop)")
            with contextlib.suppress(KeyboardInterrupt):
                server.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
