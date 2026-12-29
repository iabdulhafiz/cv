#!/usr/bin/env python3
"""Render Ibrahim Abdulhafiz's CV from cv.yaml into every output format.

Inputs
------
cv.yaml                 canonical, LLM-friendly source of truth
assets/cv.css           stylesheet inlined into the HTML render
llms.txt                LLM entry point (copied into dist/)

Outputs (written to dist/ unless noted)
---------------------------------------
Ibrahim_Abdulhafiz_CV.pdf   LaTeX-compiled PDF (skipped if pdflatex is missing)
preview.png                 page-1 preview rendered from the PDF
index.html                  standalone, responsive, print-ready HTML
cv.md                       Markdown rendering (LLM friendly)
cv.json                     structured JSON with derived display fields
cv.txt                      plain-text rendering (LLM friendly)
cv.tex                      generated LaTeX (also kept in build/)
llms.txt                    copy of the root llms.txt

Usage
-----
    python scripts/build.py [--skip-pdf] [--out DIST]
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit(
        "PyYAML is required to render the CV.\n"
        "Run `make render` (creates a .venv automatically) or "
        "`pip install -r requirements.txt`."
    )

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "cv.yaml"
CSS = ROOT / "assets" / "cv.css"
LLMS = ROOT / "llms.txt"
BUILD = ROOT / "build"

PDF_NAME = "Ibrahim_Abdulhafiz_CV.pdf"

MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


# ---------------------------------------------------------------------------
# Dates
# ---------------------------------------------------------------------------

def fmt_date(value) -> str:
    """'2024' -> '2024'; '2021-05' -> 'May 2021'; 'present' -> 'Present'."""
    if value is None:
        return ""
    s = str(value).strip()
    if s.lower() in ("present", "now"):
        return "Present"
    m = re.fullmatch(r"(\d{4})-(\d{1,2})(?:-\d{1,2})?", s)
    if m:
        month = int(m.group(2))
        return f"{MONTHS[month - 1]} {m.group(1)}"
    return s


def fmt_period(start=None, end=None, dash="–") -> str:
    a, b = fmt_date(start), fmt_date(end)
    if not b or a == b:
        return a
    return f"{a} {dash} {b}"


# ---------------------------------------------------------------------------
# Light inline Markdown: [text](url), **bold**, *italic*
# ---------------------------------------------------------------------------

INLINE_RE = re.compile(
    r"\[(?P<ltext>.+?)\]\((?P<lurl>(?:https?://|mailto:|#)[^)\s]+)\)"
    r"|\*\*(?P<bold>.+?)\*\*"
    r"|(?<![\w*])\*(?![\s*])(?P<ital>[^*\n]+?)(?<![\s*])\*(?![\w*])"
)

_UNICODE_TEX = {
    "\u2019": "'", "\u2018": "'", "\u201c": "``", "\u201d": "''",
    "\u2013": "--", "\u2014": "---", "\u2010": "-", "\u2011": "-",
    "\u00a0": "~", "\u2026": r"\ldots{}", "\u00d7": r"$\times$",
}

_TEX_ESC = {
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
    "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
    "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
}


def tex_escape(text: str) -> str:
    out = []
    for ch in str(text):
        ch = _UNICODE_TEX.get(ch, ch)
        out.append(_TEX_ESC.get(ch, ch))
    return "".join(out)


def tex_url(url: str) -> str:
    return (
        str(url)
        .replace("\\", "/")
        .replace("%", r"\%")
        .replace("#", r"\#")
        .replace("{", "%7B")
        .replace("}", "%7D")
    )


def _plain(text: str, target: str) -> str:
    if target == "tex":
        return tex_escape(text)
    if target == "html":
        return html.escape(text)
    return text


def render_inline(text, target: str) -> str:
    """Render inline Markdown to 'tex', 'html', 'md' or 'text'."""
    text = "" if text is None else str(text)
    out = []
    pos = 0
    for m in INLINE_RE.finditer(text):
        out.append(_plain(text[pos:m.start()], target))
        if m.group("lurl"):
            url, label = m.group("lurl"), m.group("ltext")
            inner = render_inline(label, target)
            if target == "tex":
                out.append(r"\href{" + tex_url(url) + "}{" + inner + "}")
            elif target == "html":
                u = html.escape(url, quote=True)
                ext = ' target="_blank" rel="noopener"' if url.startswith("http") else ""
                out.append(f'<a href="{u}"{ext}>{inner}</a>')
            elif target == "md":
                out.append(f"[{label}]({url})")
            else:
                out.append(inner if inner == url else f"{inner} ({url})")
        elif m.group("bold") is not None:
            raw = m.group("bold")
            inner = render_inline(raw, target)
            if target == "tex":
                out.append(r"\textbf{" + inner + "}")
            elif target == "html":
                out.append(f"<strong>{inner}</strong>")
            else:
                out.append(f"**{raw}**")
        else:
            raw = m.group("ital")
            inner = render_inline(raw, target)
            if target == "tex":
                out.append(r"\emph{" + inner + "}")
            elif target == "html":
                out.append(f"<em>{inner}</em>")
            else:
                out.append(f"*{raw}*")
        pos = m.end()
    out.append(_plain(text[pos:], target))
    return "".join(out)


# ---------------------------------------------------------------------------
# Derived helpers
# ---------------------------------------------------------------------------

def org_parts(entry: dict) -> list[tuple[str, str | None]]:
    """Split 'G0ai / Dexabot / TIIR AI' into [(name, url), ...] when URLs line up."""
    name = str(entry.get("organization", ""))
    names = [n.strip() for n in name.split(" / ")]
    urls = []
    if entry.get("url"):
        urls.append(entry["url"])
    urls.extend(entry.get("related_urls") or [])
    if len(names) == len(urls):
        return list(zip(names, urls))
    return [(name, entry.get("url"))]


def pub_citation_md(p: dict) -> str:
    """Build a citation string in inline Markdown from structured fields."""
    authors, year, title = p.get("authors", ""), p.get("year", ""), p.get("title", "")
    url = p.get("url")
    title_md = f"[**{title}**]({url})" if url else f"**{title}**"
    authors = str(authors).strip()
    sep = " " if authors.endswith(".") else ". "
    s = f"{authors}{sep}({year}). {title_md}. "
    ptype = p.get("type", "")

    if ptype == "thesis":
        s += f"{p['venue']}."
    elif ptype == "conference":
        s += f"In *{p['venue']}*"
        if p.get("pages"):
            s += f", pp. {p['pages']}"
        s += "."
        if p.get("publisher"):
            s += f" {p['publisher']}."
        tail = [p[k] for k in ("date", "location") if p.get(k)]
        if tail:
            s += " " + ", ".join(tail) + "."
        if p.get("doi"):
            s += f" DOI: [{p['doi']}](https://doi.org/{p['doi']})."
    elif ptype == "journal":
        s += f"*{p['venue']}*"
        if p.get("volume"):
            s += f", Vol. {p['volume']}"
        if p.get("issue"):
            s += f", Issue {p['issue']}"
        if p.get("pages"):
            s += f", pp. {p['pages']}"
        s += "."
        if p.get("doi"):
            s += f" DOI: [{p['doi']}](https://doi.org/{p['doi']})."
    elif ptype == "submitted":
        status = p.get("status", "Manuscript submitted for publication")
        s += f"{status} in *{p['venue']}*."
    elif ptype == "patent":
        s += f"{p['venue']}."
        if p.get("doi"):
            s += f" DOI: [{p['doi']}](https://doi.org/{p['doi']})."
    else:
        s += f"{p.get('venue', '')}."
    return s.strip()


# ---------------------------------------------------------------------------
# Markdown
# ---------------------------------------------------------------------------

def build_markdown(cv: dict) -> str:
    p = cv["person"]
    L: list[str] = []

    L += [f"# {p['name']}", ""]
    contact = [f"[{p['email']}](mailto:{p['email']})"]
    contact += [f"[{lk['label']}]({lk['url']})" for lk in p.get("links", [])]
    L += [" · ".join(contact), ""]

    if cv.get("summary"):
        L += ["## Objective", "", " ".join(str(cv["summary"]).split()), ""]

    if cv.get("education"):
        L += ["## Education", ""]
        for e in cv["education"]:
            period = fmt_period(e.get("start"), e.get("end"))
            L += [f"### {e['institution']}", ""]
            L += [f"*{e['degree']}* — {e['location']} · {period}", ""]
            for b in e.get("highlights") or []:
                L.append(f"- {b}")
            L.append("")

    if cv.get("experience"):
        L += ["## Experience", ""]
        for e in cv["experience"]:
            org = " / ".join(
                f"[{name}]({url})" if url else name for name, url in org_parts(e)
            )
            period = fmt_period(e.get("start"), e.get("end"))
            L += [f"### {e['title']} — {org}", ""]
            L += [f"{e['location']} · {period}", ""]
            for b in e.get("highlights") or []:
                L.append(f"- {b}")
            L.append("")

    if cv.get("projects"):
        L += ["## Projects", ""]
        for e in cv["projects"]:
            period = fmt_period(e.get("start"), e.get("end"))
            L += [f"### {e['name']}", ""]
            if e.get("tools"):
                L += [f"*Tools: {', '.join(str(t) for t in e['tools'])}* — {period}", ""]
            else:
                L += [f"*{e.get('note', '')}* — {period}", ""]
            for b in e.get("highlights") or []:
                L.append(f"- {b}")
            L.append("")

    if cv.get("publications"):
        pubs = cv["publications"]
        L += ["## Patents and Publications", ""]
        if pubs.get("legend"):
            L += [f"*Legend: {pubs['legend']}*", ""]
        for pub in pubs.get("items", []):
            L.append(f"- **[{pub['id']}]** {pub_citation_md(pub)}")
        L.append("")

    if cv.get("skills"):
        L += ["## Skills", ""]
        for s in cv["skills"]:
            L.append(f"- **{s['category']}:** {', '.join(str(i) for i in s['items'])}")
        L.append("")

    if cv.get("awards"):
        L += ["## Honors and Awards", ""]
        for a in cv["awards"]:
            L += [f"### {a['title']} — {a['issuer']}", ""]
            meta = fmt_date(a.get("date"))
            if a.get("url"):
                meta += f" · [Link]({a['url']})"
            L += [meta, ""]
            for b in a.get("highlights") or []:
                L.append(f"- {b}")
            if a.get("highlights"):
                L.append("")

    if cv.get("additional_information"):
        L += ["## Additional Information", ""]
        for row in cv["additional_information"]:
            L.append(f"- **{row['label']}:** {row['value']}")
        L.append("")

    if cv.get("references"):
        L += ["## References", ""]
        for r in cv["references"]:
            L += [f"### {r['name']}", ""]
            L.append(
                f"{r['title']}, {r['organization']} · "
                f"[{r['email']}](mailto:{r['email']}) · *{r['relationship']}*"
            )
            L.append("")

    return "\n".join(L).rstrip() + "\n"


# ---------------------------------------------------------------------------
# Plain text
# ---------------------------------------------------------------------------

def _rule(title: str) -> list[str]:
    return [title.upper(), "-" * len(title)]


def build_text(cv: dict) -> str:
    p = cv["person"]
    L: list[str] = [p["name"].upper(), ""]
    L.append(f"Email:    {p['email']}")
    for lk in p.get("links", []):
        L.append(f"{lk['label'] + ':':9} {lk['url']}")
    L.append("")

    if cv.get("summary"):
        L += _rule("Objective") + ["", " ".join(str(cv["summary"]).split()), ""]

    if cv.get("education"):
        L += _rule("Education") + [""]
        for e in cv["education"]:
            period = fmt_period(e.get("start"), e.get("end"), dash="-")
            L.append(f"{e['institution']} — {e['location']}")
            L.append(f"{e['degree']} ({period})")
            for b in e.get("highlights") or []:
                L.append(f"  - {render_inline(b, 'text')}")
            L.append("")

    if cv.get("experience"):
        L += _rule("Experience") + [""]
        for e in cv["experience"]:
            period = fmt_period(e.get("start"), e.get("end"), dash="-")
            org = " / ".join(
                f"{name} ({url})" if url else name for name, url in org_parts(e)
            )
            L.append(f"{e['title']} — {org}")
            L.append(f"{e['location']} · {period}")
            for b in e.get("highlights") or []:
                L.append(f"  - {render_inline(b, 'text')}")
            L.append("")

    if cv.get("projects"):
        L += _rule("Projects") + [""]
        for e in cv["projects"]:
            period = fmt_period(e.get("start"), e.get("end"), dash="-")
            L.append(f"{e['name']}")
            if e.get("tools"):
                sub = "Tools: " + ", ".join(str(t) for t in e["tools"])
            else:
                sub = e.get("note", "")
            L.append(f"{sub} ({period})")
            for lk in e.get("links") or []:
                L.append(f"  Link: {lk['url']}")
            for b in e.get("highlights") or []:
                L.append(f"  - {render_inline(b, 'text')}")
            L.append("")

    if cv.get("publications"):
        pubs = cv["publications"]
        L += _rule("Patents and Publications") + [""]
        if pubs.get("legend"):
            L.append(f"Legend: {pubs['legend']}")
            L.append("")
        for pub in pubs.get("items", []):
            L.append(f"[{pub['id']}] {render_inline(pub_citation_md(pub), 'text')}")
            L.append("")

    if cv.get("skills"):
        L += _rule("Skills") + [""]
        for s in cv["skills"]:
            L.append(f"- {s['category']}: {', '.join(str(i) for i in s['items'])}")
        L.append("")

    if cv.get("awards"):
        L += _rule("Honors and Awards") + [""]
        for a in cv["awards"]:
            L.append(f"{a['title']} — {a['issuer']} ({fmt_date(a.get('date'))})")
            if a.get("url"):
                L.append(f"  Link: {a['url']}")
            for b in a.get("highlights") or []:
                L.append(f"  - {render_inline(b, 'text')}")
            L.append("")

    if cv.get("additional_information"):
        L += _rule("Additional Information") + [""]
        for row in cv["additional_information"]:
            L.append(f"{row['label']}: {row['value']}")
        L.append("")

    if cv.get("references"):
        L += _rule("References") + [""]
        for i, r in enumerate(cv["references"], 1):
            L.append(f"{i}. {r['name']}")
            L.append(f"   {r['title']}, {r['organization']}")
            L.append(f"   Email: {r['email']}")
            L.append(f"   Relationship: {r['relationship']}")
            L.append("")

    return "\n".join(L).rstrip() + "\n"


# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------

ICONS = {
    "globe": (
        '<svg class="stroke" viewBox="0 0 24 24" aria-hidden="true">'
        '<circle cx="12" cy="12" r="9" stroke-width="1.8"/>'
        '<path d="M3 12h18M12 3c2.6 2.5 4 5.6 4 9s-1.4 6.5-4 9c-2.6-2.5-4-5.6-4-9s1.4-6.5 4-9z" '
        'stroke-width="1.6"/></svg>'
    ),
    "github": (
        '<svg viewBox="0 0 496 512" aria-hidden="true"><path d="M165.9 397.4c0 2-2.3 3.6-5.2 '
        "3.6-3.3.3-5.6-1.3-5.6-3.6 0-2 2.3-3.6 5.2-3.6 3-.3 5.6 1.3 5.6 3.6zm-31.1-4.5c-.7 2 "
        "1.3 4.3 4.3 4.9 2.6 1 5.6 0 6.2-2s-1.3-4.3-4.3-5.2c-2.6-.7-5.5.3-6.2 2.3zm44.2-1.7c-2.9.7-4.9 "
        "2.6-4.6 4.9.3 2 2.9 3.3 5.9 2.6 2.9-.7 4.9-2.6 4.6-4.6-.3-1.9-3-3.2-5.9-2.9zM244.8 8C106.1 "
        "8 0 113.3 0 252c0 110.9 69.8 205.8 169.5 239.2 12.8 2.3 17.3-5.6 17.3-12.1 0-6.2-.3-40.4-.3-61.4 "
        "0 0-70 15-84.7-29.8 0 0-11.4-29.1-27.8-36.6 0 0-22.9-15.7 1.6-15.4 0 0 24.9 2 38.6 25.8 21.9 38.6 "
        "58.6 27.5 72.9 20.9 2.3-16 8.8-27.1 16-33.7-55.9-6.2-112.3-14.3-112.3-110.5 0-27.5 7.6-41.3 "
        "23.6-58.9-2.6-6.5-11.1-33.3 2.6-67.9 20.9-6.5 69 27 69 27 20-5.6 41.5-8.5 62.8-8.5s42.8 2.9 "
        "62.8 8.5c0 0 48.1-33.6 69-27 13.7 34.7 5.2 61.4 2.6 67.9 16 17.7 25.8 31.5 25.8 58.9 0 96.5-58.9 "
        "104.2-114.8 110.5 9.2 7.9 17 22.9 17 46.4 0 33.7-.3 75.4-.3 83.6 0 6.5 4.6 14.4 17.3 12.1C428.2 "
        '457.8 496 362.9 496 252 496 113.3 383.5 8 244.8 8z"/></svg>'
    ),
    "linkedin": (
        '<svg viewBox="0 0 448 512" aria-hidden="true"><path d="M100.28 448H7.4V148.9h92.88zM53.79 '
        "108.1C24.09 108.1 0 83.5 0 53.8a53.79 53.79 0 0 1 107.58 0c0 29.7-24.1 54.3-53.79 54.3zM447.9 "
        "448h-92.68V302.4c0-34.7-.7-79.2-48.29-79.2-48.29 0-55.69 37.7-55.69 76.7V448h-92.78V148.9h89.08v40.8h1.3c12.4-23.5 "
        "42.69-48.3 87.88-48.3 94 0 111.28 61.9 111.28 142.3V448z\"/></svg>"
    ),
    "youtube": (
        '<svg viewBox="0 0 576 512" aria-hidden="true"><path d="M549.655 124.083c-6.281-23.65-24.787-42.276-48.284-48.597C458.781 '
        "64 288 64 288 64S117.22 64 74.629 75.486c-23.497 6.322-42.003 24.947-48.284 48.597-11.412 42.867-11.412 "
        "132.305-11.412 132.305s0 89.438 11.412 132.305c6.281 23.65 24.787 41.5 48.284 47.821C117.22 448 288 "
        "448 288 448s170.78 0 213.371-11.486c23.497-6.321 42.003-24.171 48.284-47.821 11.412-42.867 11.412-132.305 "
        "11.412-132.305s0-89.438-11.412-132.305zm-317.51 213.508V175.185l142.739 81.205-142.739 81.201z\"/></svg>"
    ),
}


def hlink(url: str, inner: str, cls: str = "") -> str:
    attrs = f' class="{cls}"' if cls else ""
    u = html.escape(url, quote=True)
    if url.startswith("mailto:"):
        return f'<a href="{u}"{attrs}>{inner}</a>'
    return f'<a href="{u}"{attrs} target="_blank" rel="noopener">{inner}</a>'


def icon_link(url: str, icon: str, label: str = "") -> str:
    aria = html.escape(label or icon, quote=True)
    return (
        f'<a class="ext-icon" href="{html.escape(url, quote=True)}" target="_blank" '
        f'rel="noopener" aria-label="{aria}" title="{aria}">{ICONS.get(icon, ICONS["globe"])}</a>'
    )


def html_entry(
    title_html: str,
    meta_text: str,
    role_html: str,
    loc_text: str,
    bullets: list[str] | None = None,
    links_html: str = "",
) -> str:
    parts = ['<article class="entry">']
    parts.append(
        f'<div class="entry-head"><span class="entry-title">{title_html}</span>'
        f'<span class="entry-meta">{html.escape(meta_text)}</span></div>'
    )
    right = links_html if links_html else html.escape(loc_text)
    parts.append(
        f'<div class="entry-sub"><span class="entry-role">{role_html}</span>'
        f'<span class="entry-loc">{right}</span></div>'
    )
    if bullets:
        parts.append('<ul class="bullets">')
        for b in bullets:
            parts.append(f"<li>{render_inline(b, 'html')}</li>")
        parts.append("</ul>")
    parts.append("</article>")
    return "\n".join(parts)


def build_html(cv: dict, css: str) -> str:
    p = cv["person"]
    meta = cv.get("meta", {})
    canonical = meta.get("canonical_url", "").rstrip("/") + "/"
    desc = " ".join(str(cv.get("summary", "")).split())
    body: list[str] = []

    # ---- header
    contact_links = []
    for lk in p.get("links", []):
        svg = ICONS.get(lk.get("icon", "globe"), "")
        svg_cls = ' class="stroke"' if lk.get("icon") == "globe" else ""
        contact_links.append(
            f'<span class="contact-item">{svg.replace("<svg ", f"<svg{svg_cls} ", 1)}'
            f'{hlink(lk["url"], html.escape(lk.get("handle", lk["label"])))}</span>'
        )
    header = [
        '<header class="cv-head">',
        f'  <h1 class="name">{html.escape(p["name"])}</h1>',
        f'  <p class="contact contact-email">{hlink("mailto:" + p["email"], html.escape(p["email"]))}</p>',
        f'  <p class="contact contact-links">{" <span class=\'sep\'>|</span> ".join(contact_links)}</p>',
        "</header>",
    ]
    body.append("\n".join(header))

    # ---- objective
    if cv.get("summary"):
        body.append(
            '<section class="section" id="objective">\n'
            "  <h2>Objective</h2>\n"
            f'  <p class="objective">{render_inline(" ".join(str(cv["summary"]).split()), "html")}</p>\n'
            "</section>"
        )

    # ---- education
    if cv.get("education"):
        entries = []
        for e in cv["education"]:
            entries.append(
                html_entry(
                    title_html=html.escape(e["institution"]),
                    meta_text=fmt_period(e.get("start"), e.get("end")),
                    role_html=f"<em>{html.escape(e['degree'])}</em>",
                    loc_text=e["location"],
                    bullets=e.get("highlights"),
                )
            )
        body.append('<section class="section" id="education">\n  <h2>Education</h2>\n' + "\n".join(entries) + "\n</section>")

    # ---- experience
    if cv.get("experience"):
        entries = []
        for e in cv["experience"]:
            org_html = " / ".join(
                f'{html.escape(name)} {icon_link(url, "globe", "Website")}' if url else html.escape(name)
                for name, url in org_parts(e)
            )
            entries.append(
                html_entry(
                    title_html=org_html,
                    meta_text=fmt_period(e.get("start"), e.get("end")),
                    role_html=f"<em>{html.escape(e['title'])}</em>",
                    loc_text=e["location"],
                    bullets=e.get("highlights"),
                )
            )
        body.append('<section class="section" id="experience">\n  <h2>Experience</h2>\n' + "\n".join(entries) + "\n</section>")

    # ---- projects
    if cv.get("projects"):
        entries = []
        for e in cv["projects"]:
            if e.get("tools"):
                sub = "Tools: " + ", ".join(str(t) for t in e["tools"])
            else:
                sub = e.get("note", "")
            links = " ".join(
                icon_link(lk["url"], lk.get("icon", "globe"), lk.get("label", "Link"))
                for lk in (e.get("links") or [])
            )
            entries.append(
                html_entry(
                    title_html=html.escape(e["name"]),
                    meta_text=fmt_period(e.get("start"), e.get("end")),
                    role_html=f"<em>{html.escape(sub)}</em>",
                    loc_text="",
                    bullets=e.get("highlights"),
                    links_html=f'<span class="entry-links">{links}</span>' if links else "",
                )
            )
        body.append('<section class="section" id="projects">\n  <h2>Projects</h2>\n' + "\n".join(entries) + "\n</section>")

    # ---- publications
    if cv.get("publications"):
        pubs = cv["publications"]
        items = []
        for pub in pubs.get("items", []):
            items.append(
                f'<li class="pub"><span class="pub-id">[{html.escape(pub["id"])}]</span>'
                f'<span class="pub-text">{render_inline(pub_citation_md(pub), "html")}</span></li>'
            )
        legend = f' <span class="legend">{html.escape(pubs["legend"])}</span>' if pubs.get("legend") else ""
        body.append(
            '<section class="section" id="publications">\n'
            f"  <h2>Patents and Publications{legend}</h2>\n"
            '  <ol class="pubs">\n' + "\n".join(items) + "\n  </ol>\n</section>"
        )

    # ---- skills
    if cv.get("skills"):
        items = [
            f'<li><strong>{html.escape(s["category"])}:</strong> {html.escape(", ".join(str(i) for i in s["items"]))}</li>'
            for s in cv["skills"]
        ]
        body.append(
            '<section class="section" id="skills">\n  <h2>Skills</h2>\n'
            '  <ul class="skills">\n' + "\n".join(items) + "\n  </ul>\n</section>"
        )

    # ---- awards
    if cv.get("awards"):
        entries = []
        for a in cv["awards"]:
            links = icon_link(a["url"], "globe", "Link") if a.get("url") else ""
            entries.append(
                html_entry(
                    title_html=html.escape(a["title"]),
                    meta_text=fmt_date(a.get("date")),
                    role_html=f"<em>{html.escape(a['issuer'])}</em>",
                    loc_text="",
                    bullets=a.get("highlights"),
                    links_html=f'<span class="entry-links">{links}</span>' if links else "",
                )
            )
        body.append('<section class="section" id="awards">\n  <h2>Honors and Awards</h2>\n' + "\n".join(entries) + "\n</section>")

    # ---- additional information
    if cv.get("additional_information"):
        rows = [
            f'<p class="info-row"><strong>{html.escape(r["label"])}:</strong> {html.escape(r["value"])}</p>'
            for r in cv["additional_information"]
        ]
        body.append(
            '<section class="section" id="additional-information">\n  <h2>Additional Information</h2>\n'
            + "\n".join(rows) + "\n</section>"
        )

    # ---- references
    if cv.get("references"):
        refs = []
        for r in cv["references"]:
            refs.append(
                "<li>"
                f'<span class="ref-name">{html.escape(r["name"])}</span><br>'
                f'{html.escape(r["title"])}, {html.escape(r["organization"])}<br>'
                f'Email: {hlink("mailto:" + r["email"], html.escape(r["email"]))}<br>'
                f'<span class="ref-relationship">Relationship: {html.escape(r["relationship"])}</span>'
                "</li>"
            )
        body.append(
            '<section class="section" id="references">\n  <h2>References</h2>\n'
            '  <ol class="refs">\n' + "\n".join(refs) + "\n  </ol>\n</section>"
        )

    # ---- structured data (schema.org Person) for search engines and agents
    same_as = [lk["url"] for lk in p.get("links", []) if lk.get("url")]
    ld = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": p["name"],
        "email": f"mailto:{p['email']}",
        "url": canonical,
        "sameAs": same_as,
        "description": desc,
        "alumniOf": [
            {"@type": "CollegeOrUniversity", "name": e["institution"]} for e in cv.get("education", [])
        ],
        "worksFor": [
            {"@type": "Organization", "name": name}
            for name, _ in (org_parts(cv["experience"][0]) if cv.get("experience") else [])
        ],
        "knowsAbout": [s["category"] for s in cv.get("skills", [])],
    }
    ld_json = json.dumps(ld, ensure_ascii=False, indent=2).replace("</", "<\\/")

    favicon = (
        "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
        "%3Crect width='64' height='64' rx='10' fill='%2300008b'/%3E"
        "%3Ctext x='32' y='43' font-family='Georgia,serif' font-size='30' font-weight='700' "
        "fill='white' text-anchor='middle'%3EIA%3C/text%3E%3C/svg%3E"
    )

    toolbar = (
        '<nav class="toolbar" aria-label="CV files">\n'
        f'  <span class="toolbar-title">{html.escape(p["name"])} · CV</span>\n'
        '  <span class="toolbar-links">\n'
        f'    <a href="{PDF_NAME}">PDF</a>\n'
        '    <a href="cv.md">Markdown</a>\n'
        '    <a href="cv.json">JSON</a>\n'
        '    <a href="cv.txt">Text</a>\n'
        '    <a href="llms.txt">llms.txt</a>\n'
        f'    <a href="{html.escape(meta.get("repo_url", ""))}/blob/main/cv.yaml">YAML source</a>\n'
        "  </span>\n"
        "</nav>"
    )

    return f"""<!doctype html>
<html lang="{html.escape(meta.get('language', 'en'))}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(p['name'])} — CV</title>
<meta name="description" content="{html.escape(desc, quote=True)}">
<meta name="author" content="{html.escape(p['name'], quote=True)}">
<link rel="canonical" href="{html.escape(canonical, quote=True)}">
<meta property="og:type" content="profile">
<meta property="og:title" content="{html.escape(p['name'])} — CV">
<meta property="og:description" content="{html.escape(desc, quote=True)}">
<meta property="og:url" content="{html.escape(canonical, quote=True)}">
<meta property="og:image" content="{html.escape(canonical + 'preview.png', quote=True)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{favicon}">
<script type="application/ld+json">
{ld_json}
</script>
<style>
{css}
</style>
</head>
<body>
{toolbar}
<main class="page">
{chr(10).join(body)}
</main>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# LaTeX -> PDF
# ---------------------------------------------------------------------------

LATEX_PREAMBLE = r"""%
% Academic CV LaTeX Template
% Author: Dubasi Pavan Kumar
% LinkedIn: https://www.linkedin.com/in/im-pavankumar/
% License: MIT
%
% Adapted for Ibrahim Abdulhafiz.
% GENERATED FILE - produced from cv.yaml by scripts/build.py.
% Edit cv.yaml and run `make render` instead of editing this file directly.
%

\documentclass[a4paper,11pt]{article}

% Package imports
\usepackage{latexsym}
\usepackage{xcolor}
\usepackage{float}
\usepackage{ragged2e}
\usepackage[empty]{fullpage}
\usepackage{wrapfig}
\usepackage{lipsum}
\usepackage{tabularx}
\usepackage{titlesec}
\usepackage{geometry}
\usepackage{marvosym}
\usepackage{verbatim}
\usepackage{enumitem}
\usepackage{fancyhdr}
\usepackage{multicol}
\usepackage{graphicx}
\usepackage{cfr-lm}
\usepackage[T1]{fontenc}
\usepackage{fontawesome5}

% Color definitions
\definecolor{darkblue}{RGB}{0,0,139}

% Page layout
\setlength{\multicolsep}{0pt}
\pagestyle{fancy}
\fancyhf{} % clear all header and footer fields
\fancyfoot{}
\renewcommand{\headrulewidth}{0pt}
\renewcommand{\footrulewidth}{0pt}
\geometry{left=1.4cm, top=0.8cm, right=1.2cm, bottom=1cm}
\setlength{\footskip}{5pt} % Addressing fancyhdr warning

% Hyperlink setup (moved after fancyhdr to address warning)
\usepackage[hidelinks]{hyperref}
\hypersetup{
    colorlinks=true,
    linkcolor=darkblue,
    filecolor=darkblue,
    urlcolor=darkblue,
}

% Custom box settings
\usepackage[most]{tcolorbox}
\tcbset{
    frame code={},
    center title,
    left=0pt,
    right=0pt,
    top=0pt,
    bottom=0pt,
    colback=gray!20,
    colframe=white,
    width=\dimexpr\textwidth\relax,
    enlarge left by=-2mm,
    boxsep=4pt,
    arc=0pt,outer arc=0pt,
}

% URL style
\urlstyle{same}

% Text alignment
\raggedright
\setlength{\tabcolsep}{0in}

% Section formatting
\titleformat{\section}{
  \vspace{-4pt}\scshape\raggedright\large
}{}{0em}{}[\color{black}\titlerule \vspace{-7pt}]

% Custom commands
\newcommand{\resumeItem}[2]{
  \item{
    \textbf{#1}{\hspace{0.5mm}#2 \vspace{-0.5mm}}
  }
}

\newcommand{\resumePOR}[3]{
\vspace{0.5mm}\item
    \begin{tabular*}{0.97\textwidth}[t]{l@{\extracolsep{\fill}}r}
        \textbf{#1}\hspace{0.3mm}#2 & \textit{\small{#3}}
    \end{tabular*}
    \vspace{-2mm}
}

\newcommand{\resumeSubheading}[4]{
\vspace{0.5mm}\item
    \begin{tabular*}{0.98\textwidth}[t]{l@{\extracolsep{\fill}}r}
        \textbf{#1} & \textit{\footnotesize{#4}} \\
        \textit{\footnotesize{#3}} &  \footnotesize{#2}\\
    \end{tabular*}
    \vspace{-2.4mm}
}

\newcommand{\resumeProject}[4]{
\vspace{0.5mm}\item
    \begin{tabular*}{0.98\textwidth}[t]{l@{\extracolsep{\fill}}r}
        \textbf{#1} & \textit{\footnotesize{#3}} \\
        \footnotesize{\textit{#2}} & \footnotesize{#4}
    \end{tabular*}
    \vspace{-2.4mm}
}

\newcommand{\resumeSubItem}[2]{\resumeItem{#1}{#2}\vspace{-4pt}}

\renewcommand{\labelitemi}{$\vcenter{\hbox{\tiny$\bullet$}}$}
\renewcommand{\labelitemii}{$\vcenter{\hbox{\tiny$\circ$}}$}

\newcommand{\resumeSubHeadingListStart}{\begin{itemize}[leftmargin=*,labelsep=1mm]}
\newcommand{\resumeHeadingSkillStart}{\begin{itemize}[leftmargin=*,itemsep=1.7mm, rightmargin=2ex]}
\newcommand{\resumeItemListStart}{\begin{itemize}[leftmargin=*,labelsep=1mm,itemsep=0.5mm]}

\newcommand{\resumeSubHeadingListEnd}{\end{itemize}\vspace{2mm}}
\newcommand{\resumeHeadingSkillEnd}{\end{itemize}\vspace{-2mm}}
\newcommand{\resumeItemListEnd}{\end{itemize}\vspace{-2mm}}
\newcommand{\cvsection}[1]{%
\vspace{2mm}
\begin{tcolorbox}
    \textbf{\large #1}
\end{tcolorbox}
    \vspace{-4mm}
}

\newcolumntype{L}{>{\raggedright\arraybackslash}X}%
\newcolumntype{R}{>{\raggedleft\arraybackslash}X}%
\newcolumntype{C}{>{\centering\arraybackslash}X}%

% Commands for icon sizing and positioning
\newcommand{\socialicon}[1]{\raisebox{-0.05em}{\resizebox{!}{1em}{#1}}}
\newcommand{\ieeeicon}[1]{\raisebox{-0.3em}{\resizebox{!}{1.3em}{#1}}}

% Font options
\newcommand{\headerfonti}{\fontfamily{phv}\selectfont} % Helvetica-like (similar to Arial/Calibri)
\newcommand{\headerfontii}{\fontfamily{ptm}\selectfont} % Times-like (similar to Times New Roman)
\newcommand{\headerfontiii}{\fontfamily{ppl}\selectfont} % Palatino (elegant serif)
\newcommand{\headerfontiv}{\fontfamily{pbk}\selectfont} % Bookman (readable serif)
\newcommand{\headerfontv}{\fontfamily{pag}\selectfont} % Avant Garde-like (similar to Trebuchet MS)
\newcommand{\headerfontvi}{\fontfamily{cmss}\selectfont} % Computer Modern Sans Serif
\newcommand{\headerfontvii}{\fontfamily{qhv}\selectfont} % Quasi-Helvetica (another Arial/Calibri alternative)
\newcommand{\headerfontviii}{\fontfamily{qpl}\selectfont} % Quasi-Palatino (another elegant serif option)
\newcommand{\headerfontix}{\fontfamily{qtm}\selectfont} % Quasi-Times (another Times New Roman alternative)
\newcommand{\headerfontx}{\fontfamily{bch}\selectfont} % Charter (clean serif font)

\begin{document}
\headerfontiii
"""

LATEX_SOCIAL_ICONS = {
    "linkedin": r"\faLinkedin",
    "github": r"\faGithub",
    "twitter": r"\faTwitter",
}

LATEX_ICONS = {
    "globe": r"\faIcon{globe}",
    "github": r"\faGithub",
    "youtube": r"\faIcon{youtube}",
    "linkedin": r"\faLinkedin",
}


def tex_icon(url: str, icon: str = "globe") -> str:
    glyph = LATEX_ICONS.get(icon, LATEX_ICONS["globe"])
    return r"{}[\href{" + tex_url(url) + r"}{\textcolor{darkblue}{" + glyph + r"}}]"


def tex_org(entry: dict) -> str:
    parts = []
    for name, url in org_parts(entry):
        if url:
            parts.append(tex_escape(name) + r" [\href{" + tex_url(url) + r"}{\faIcon{globe}}]")
        else:
            parts.append(tex_escape(name))
    return " / ".join(parts)


def build_tex(cv: dict) -> str:
    p = cv["person"]
    L: list[str] = [LATEX_PREAMBLE]

    # ---- header
    L += [
        "% Header",
        r"\begin{center}",
        r"    {\Huge\textbf{" + tex_escape(p["name"].upper()) + "}}",
        r"\end{center}",
        r"\vspace{-6mm}",
        "",
        r"\begin{center}",
        r"    \small{",
        r"    \href{mailto:" + p["email"] + "}{" + tex_escape(p["email"]) + "}",
        r"    }",
        r"\end{center}",
        r"\vspace{-6mm}",
        "",
        r"\begin{center}",
        r"    \small{",
    ]
    social = []
    for lk in p.get("links", []):
        glyph = LATEX_SOCIAL_ICONS.get(lk.get("icon", ""), r"\faIcon{globe}")
        social.append(
            r"\socialicon{" + glyph + "} " + r"\href{" + tex_url(lk["url"]) + "}{"
            + tex_escape(lk.get("handle", lk["label"])) + "}"
        )
    L += ["    " + " | ".join(social), r"    }", r"\end{center}", r"\vspace{-6mm}", r"\vspace{-4mm}", ""]

    # ---- objective
    if cv.get("summary"):
        L += [
            r"\section{\textbf{Objective}}",
            r"\vspace{1mm}",
            r"\small{",
            render_inline(" ".join(str(cv["summary"]).split()), "tex"),
            r"}",
            "",
        ]

    # ---- education
    if cv.get("education"):
        L += [r"\section{\textbf{Education}}", r"\vspace{-0.4mm}", r"\resumeSubHeadingListStart", ""]
        for e in cv["education"]:
            L += [
                r"\resumeSubheading",
                "{" + tex_escape(e["institution"]) + "}{" + tex_escape(e["location"]) + "}",
                "{" + tex_escape(e["degree"]) + "}{"
                + tex_escape(fmt_period(e.get("start"), e.get("end"), dash="-")) + "}",
            ]
            if e.get("highlights"):
                L.append(r"\resumeItemListStart")
                for b in e["highlights"]:
                    L.append(r"\item " + render_inline(b, "tex"))
                L.append(r"\resumeItemListEnd")
            L.append("")
        L += [r"\resumeSubHeadingListEnd", ""]

    # ---- experience
    if cv.get("experience"):
        L += [
            r"\section{\textbf{Experience}}",
            r"\vspace{-0.4mm}",
            r"  \resumeSubHeadingListStart",
        ]
        for e in cv["experience"]:
            L += [
                r"  \resumeSubheading",
                "    {" + tex_org(e) + "}{" + tex_escape(e["location"]) + "}",
                "    {" + tex_escape(e["title"]) + "}{"
                + tex_escape(fmt_period(e.get("start"), e.get("end"), dash="-")) + "}",
            ]
            if e.get("highlights"):
                L.append(r"    \resumeItemListStart")
                for b in e["highlights"]:
                    L.append(r"      \item " + render_inline(b, "tex"))
                L.append(r"    \resumeItemListEnd")
        L += [r"  \resumeSubHeadingListEnd", r"\vspace{-6mm}", ""]

    # ---- projects
    if cv.get("projects"):
        L += [r"\section{\textbf{Projects}}", r"\vspace{-0.4mm}", r"\resumeSubHeadingListStart", ""]
        for e in cv["projects"]:
            if e.get("tools"):
                sub = "Tools: " + ", ".join(str(t) for t in e["tools"])
            else:
                sub = e.get("note", "")
            links = " ".join(tex_icon(lk["url"], lk.get("icon", "globe")) for lk in (e.get("links") or []))
            L += [
                r"\resumeProject",
                "  {" + tex_escape(e["name"]) + "}",
                "  {" + tex_escape(sub) + "}",
                "  {" + tex_escape(fmt_period(e.get("start"), e.get("end"), dash="-")) + "}",
                "  {" + links + "}",
            ]
            if e.get("highlights"):
                L.append(r"\resumeItemListStart")
                for b in e["highlights"]:
                    L.append(r"  \item " + render_inline(b, "tex"))
                L.append(r"\resumeItemListEnd")
            L.append("")
        L += [r"\resumeSubHeadingListEnd", ""]

    # ---- publications
    if cv.get("publications"):
        pubs = cv["publications"]
        legend = tex_escape(pubs.get("legend", ""))
        L += [
            r"\section{\textbf{Patents and Publications} \hfill \textcolor{darkblue}",
            r"{\scriptsize " + legend + "}}",
            r"\vspace{0.2mm}",
            r"\small{",
            "",
            r"\begin{enumerate}[leftmargin=*, labelsep=0.5em, align=left, widest={[\textbf{S.1}]}, itemindent=0em, label={\textbf{[\arabic*]}]}]",
            "",
        ]
        for pub in pubs.get("items", []):
            L.append(
                r"\item[\textbf{[" + tex_escape(pub["id"]) + r"]}] "
                + render_inline(pub_citation_md(pub), "tex")
            )
            L.append("")
        L += [r"\end{enumerate}", "", r"}", ""]

    # ---- skills
    if cv.get("skills"):
        L += [r"\section{\textbf{Skills}}", r"\vspace{-0.4mm}", r" \resumeHeadingSkillStart"]
        for s in cv["skills"]:
            L += [
                r"  \resumeSubItem{" + tex_escape(s["category"]) + ": }",
                r"    {" + tex_escape(", ".join(str(i) for i in s["items"])) + "}",
            ]
        L += [r" \resumeHeadingSkillEnd", ""]

    # ---- awards
    if cv.get("awards"):
        L += [
            r"\section{\textbf{Honors and Awards}}",
            r"\vspace{-0.4mm}",
            r"\resumeSubHeadingListStart",
            "",
        ]
        for a in cv["awards"]:
            links = tex_icon(a["url"], "globe") if a.get("url") else "{}"
            L += [
                r"\resumeProject",
                "  {" + tex_escape(a["title"]) + "}",
                "  {" + tex_escape(a["issuer"]) + "}",
                "  {" + tex_escape(fmt_date(a.get("date"))) + "}",
                "  {" + links + "}",
            ]
            if a.get("highlights"):
                L.append(r"\resumeItemListStart")
                for b in a["highlights"]:
                    L.append(r"  \item " + render_inline(b, "tex"))
                L.append(r"\resumeItemListEnd")
            L.append("")
        L += [r"\resumeSubHeadingListEnd", ""]

    # ---- additional information
    if cv.get("additional_information"):
        rows = [
            r"\textbf{" + tex_escape(r["label"]) + ":} " + tex_escape(r["value"])
            for r in cv["additional_information"]
        ]
        L += [
            r"\section{\textbf{Additional Information}}",
            r"\vspace{-0.4mm}",
            r"\small{",
            "",
            "\n\n".join(rows),
            r"}",
            "",
        ]

    # ---- references
    if cv.get("references"):
        L += [
            r"\section{\textbf{References}}",
            r"\vspace{-0.2mm}",
            r"\small{",
            r"\begin{enumerate}[leftmargin=*,labelsep=2mm]",
            "",
        ]
        for i, r in enumerate(cv["references"]):
            L += [
                r"\item \textbf{" + tex_escape(r["name"]) + r"}\\",
                r"   " + tex_escape(r["title"]) + r", " + tex_escape(r["organization"]) + r"\\",
                r"   Email: " + tex_escape(r["email"]) + r"\\",
                r"   \textit{Relationship: " + tex_escape(r["relationship"]) + "}",
                "",
            ]
        L += [r"\end{enumerate}", r"}", ""]

    L.append(r"\end{document}")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------------------
# Build steps
# ---------------------------------------------------------------------------

def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def compile_pdf(tex_path: Path, out_pdf: Path) -> bool:
    engine = shutil.which("latexmk") or shutil.which("pdflatex")
    if not engine:
        print("! LaTeX not found (pdflatex/latexmk) - skipping PDF + preview.")
        print("  HTML, Markdown, JSON and plain-text outputs were still written.")
        return False
    log_path = tex_path.parent / "compile.log"
    for _ in range(2):
        proc = subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", tex_path.name],
            cwd=tex_path.parent,
            capture_output=True,
            text=True,
            errors="replace",
        )
        log_path.write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
        if proc.returncode != 0:
            tail = "\n".join(proc.stdout.splitlines()[-30:])
            raise SystemExit(f"pdflatex failed (see {log_path}):\n{tail}")
    produced = tex_path.with_suffix(".pdf")
    shutil.copyfile(produced, out_pdf)
    return True


def make_preview(pdf_path: Path, png_path: Path) -> bool:
    if shutil.which("gs"):
        cmd = [
            "gs", "-dNOPAUSE", "-dBATCH", "-dSAFER", "-sDEVICE=png16m",
            "-r120", "-dFirstPage=1", "-dLastPage=1",
            f"-sOutputFile={png_path}", str(pdf_path),
        ]
    elif shutil.which("pdftoppm"):
        cmd = [
            "pdftoppm", "-png", "-r", "120", "-f", "1", "-l", "1",
            "-singlefile", str(pdf_path), str(png_path.with_suffix("")),
        ]
    else:
        print("! Neither gs nor pdftoppm found - skipping preview.png.")
        return False
    proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    if proc.returncode != 0 or not png_path.exists():
        print("! Preview generation failed:", proc.stderr.strip()[:300])
        return False
    return True


def to_json_obj(cv: dict) -> dict:
    """Attach derived, display-ready fields without touching the source facts."""
    out = json.loads(json.dumps(cv))  # deep copy, normalise to JSON types

    for e in out.get("education", []):
        e["period"] = fmt_period(e.get("start"), e.get("end"))
    for e in out.get("experience", []):
        e["period"] = fmt_period(e.get("start"), e.get("end"))
    for e in out.get("projects", []):
        e["period"] = fmt_period(e.get("start"), e.get("end"))
    for a in out.get("awards", []):
        a["date_display"] = fmt_date(a.get("date"))
    pubs = out.get("publications")
    if isinstance(pubs, dict):
        for pub in pubs.get("items", []):
            pub["citation"] = render_inline(pub_citation_md(pub), "text")
            pub["citation_markdown"] = pub_citation_md(pub)

    out["generated_from"] = "cv.yaml"
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Render cv.yaml into dist/.")
    parser.add_argument("--skip-pdf", action="store_true", help="skip LaTeX/PDF and preview rendering")
    parser.add_argument("--require-pdf", action="store_true", help="fail if LaTeX is unavailable (used in CI)")
    parser.add_argument("--out", default=str(ROOT / "dist"), help="output directory (default: dist/)")
    args = parser.parse_args()

    dist = Path(args.out).resolve()
    dist.mkdir(parents=True, exist_ok=True)
    BUILD.mkdir(parents=True, exist_ok=True)

    cv = yaml.safe_load(SRC.read_text(encoding="utf-8"))
    css = CSS.read_text(encoding="utf-8")

    # --- text-friendly outputs
    write_text(dist / "cv.md", build_markdown(cv))
    write_text(dist / "cv.txt", build_text(cv))
    write_text(dist / "cv.json", json.dumps(to_json_obj(cv), ensure_ascii=False, indent=2) + "\n")
    write_text(dist / "index.html", build_html(cv, css))
    if LLMS.exists():
        shutil.copyfile(LLMS, dist / "llms.txt")

    # --- LaTeX + PDF
    tex = build_tex(cv)
    write_text(BUILD / "cv.tex", tex)
    write_text(dist / "cv.tex", tex)

    pdf_ok = False
    if args.skip_pdf:
        print("· --skip-pdf set: PDF and preview skipped")
    else:
        if args.require_pdf and not (shutil.which("pdflatex") or shutil.which("latexmk")):
            raise SystemExit("LaTeX is required (--require-pdf) but pdflatex/latexmk was not found.")
        pdf_ok = compile_pdf(BUILD / "cv.tex", dist / PDF_NAME)
        if pdf_ok:
            make_preview(dist / PDF_NAME, dist / "preview.png")

    # --- summary
    print(f"Rendered from {SRC.relative_to(ROOT)} -> {dist}")
    for f in sorted(dist.iterdir()):
        if f.is_file():
            print(f"  {f.name:<32} {f.stat().st_size / 1024:7.1f} KB")
    if not pdf_ok and not args.skip_pdf:
        print("  (PDF missing: install a TeX distribution with pdflatex to enable it)")


if __name__ == "__main__":
    main()
