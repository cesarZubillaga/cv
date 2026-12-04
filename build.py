#!/usr/bin/env python3
"""Genera las páginas del CV desde content/cv.json. Sin dependencias.

Cada idioma de `languages` produce un fichero (`out`). Los textos del JSON se
insertan como HTML tal cual: son de la misma fuente que esta plantilla, así que
pueden llevar <code>, <strong> o &nbsp;. Las rutas internas (href, src) se
escriben relativas a la raíz del repo y aquí se les añade el prefijo que
corresponda a la profundidad de la página, para que el resultado funcione
igual servido por HTTP que abierto con file:// —de lo que depende el PDF—.
"""

import json
import pathlib
import posixpath
import sys

ROOT = pathlib.Path(__file__).parent
CONTENT = ROOT / "content" / "cv.json"

FAVICON = (
    "data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27"
    " viewBox=%270 0 32 32%27%3E%3Crect width=%2732%27 height=%2732%27"
    " rx=%276%27 fill=%27%230f6b63%27/%3E%3Ctext x=%2716%27 y=%2722%27"
    " font-family=%27sans-serif%27 font-size=%2716%27 font-weight=%27700%27"
    " fill=%27white%27 text-anchor=%27middle%27%3ECZ%3C/text%3E%3C/svg%3E"
)


def link(base, href):
    """Reescribe una ruta del repo relativa a la carpeta de la página.

    Las absolutas y los anclajes se dejan intactos. `base` es la carpeta del
    fichero generado ("." para la raíz, "es" para la página en español).
    """
    if href.startswith(("http://", "https://", "mailto:", "#", "/")):
        return href
    return posixpath.relpath(href, start=base)


def job_head(title, when):
    head = [f"      <h3>{title}</h3>"]
    if when:
        head.append(f'      <span class="when">{when}</span>')
    return '    <div class="job-head">\n' + "\n".join(head) + "\n    </div>"


def title_with_at(entry):
    title = entry["role"]
    if entry.get("at"):
        title += f' <span class="at">· {entry["at"]}</span>'
    return title


def bullets(items, cls=""):
    attr = f' class="{cls}"' if cls else ""
    lis = "\n".join(f"      <li>{i}</li>" for i in items)
    return f"    <ul{attr}>\n{lis}\n    </ul>"


def render_job(entry):
    out = ['  <article class="job">']
    if entry.get("earlier"):
        out.append(job_head(entry["role"], entry.get("when")))
        out.append(bullets(entry["earlier"], "earlier"))
        out.append("  </article>")
        return "\n".join(out)

    out.append(job_head(title_with_at(entry), entry.get("when")))
    if entry.get("place"):
        out.append(f'    <p class="place">{entry["place"]}</p>')
    if entry.get("bullets"):
        out.append(bullets(entry["bullets"]))
    for stint in entry.get("stints", []):
        out.append('    <div class="stint">')
        out.append(job_head(title_with_at(stint), stint.get("when")))
        if stint.get("place"):
            out.append(f'      <p class="place">{stint["place"]}</p>')
        if stint.get("bullets"):
            out.append(bullets(stint["bullets"]))
        out.append("    </div>")
    out.append("  </article>")
    return "\n".join(out)


def render_section(section, base):
    kind = section["type"]
    out = ["<section>", f'  <h2>{section["heading"]}</h2>']

    if kind == "cards":
        out.append('  <div class="cards">')
        for card in section["items"]:
            out.append(
                f'    <div class="card"><b>{card["big"]}</b>'
                f'<span>{card["text"]}</span></div>'
            )
        out.append("  </div>")

    elif kind == "experience":
        out += [render_job(job) for job in section["jobs"]]

    elif kind == "project":
        out.append('  <div class="project">')
        out.append(f'    <h3>{section["name"]}</h3>')
        out.append(f'    <p>{section["lead"]}</p>')
        head = "".join(f"<th>{h}</th>" for h in section["table"]["head"])
        out.append("    <table>")
        out.append(f"      <thead><tr>{head}</tr></thead>")
        out.append("      <tbody>")
        for row in section["table"]["rows"]:
            cells = "".join(f"<td>{c}</td>" for c in row)
            out.append(f"        <tr>{cells}</tr>")
        out.append("      </tbody>")
        out.append("    </table>")
        out.append("  </div>")

    elif kind == "writeups":
        out.append(f'  <p class="summary intro">{section["intro"]}</p>')
        out.append('  <ul class="writeups">')
        for item in section["items"]:
            href = link(base, item["href"])
            out.append("    <li>")
            out.append(f'      <a href="{href}"><b>{item["title"]}</b></a>')
            out.append(f'      <p>{item["text"]}</p>')
            out.append("    </li>")
        out.append("  </ul>")

    elif kind == "now":
        out.append('  <ul class="now">')
        for item in section["items"]:
            out.append(
                f'    <li><b>{item["label"]}</b> — {item["text"]}</li>'
            )
        out.append("  </ul>")

    elif kind == "deflist":
        out.append('  <dl class="skills">')
        for item in section["items"]:
            out.append(
                f'    <div><dt>{item["dt"]}</dt><dd>{item["dd"]}</dd></div>'
            )
        out.append("  </dl>")

    elif kind == "education":
        for item in section["items"]:
            out.append('  <article class="job">')
            out.append(job_head(title_with_at(item), item.get("when")))
            if item.get("place"):
                out.append(f'    <p class="place">{item["place"]}</p>')
            out.append("  </article>")

    else:
        raise SystemExit(f"build.py: tipo de sección desconocido: {kind}")

    out.append("</section>")
    return "\n".join(out)


def render_switcher(data, current, base, label):
    links = []
    for lang in data["languages"]:
        if lang["code"] == current["code"]:
            links.append(
                f'    <span aria-current="page">{lang["short"]}</span>'
            )
        else:
            href = link(base, lang["out"])
            links.append(
                f'    <a href="{href}" hreflang="{lang["html_lang"]}" '
                f'lang="{lang["html_lang"]}">{lang["short"]}</a>'
            )
    return (
        f'<nav class="langs no-print" aria-label="{label}">\n'
        + "\n".join(links)
        + "\n</nav>"
    )


def render_alternates(data, current):
    base = data["site"]["base_url"].rstrip("/")
    rows = []
    for lang in data["languages"]:
        url = base + lang["url_path"]
        rows.append(
            f'<link rel="alternate" hreflang="{lang["html_lang"]}" href="{url}">'
        )
        if lang["code"] == data["site"]["default_lang"]:
            rows.append(f'<link rel="alternate" hreflang="x-default" href="{url}">')
    rows.append(
        f'<link rel="canonical" href="{base + current["url_path"]}">'
    )
    return "\n".join(rows)


def render_page(data, lang):
    page = data["pages"][lang["code"]]
    base = posixpath.dirname(lang["out"]) or "."

    contact = "\n".join(
        f'    <li><a href="{c["href"]}">{c["label"]}</a></li>'
        for c in data["identity"]["contact"]
    )
    sections = "\n\n".join(
        render_section(s, base) for s in page["sections"]
    )
    repo = data["site"]["repo"]

    return f"""<!doctype html>
<html lang="{lang['html_lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{page['title']}</title>
<meta name="description" content="{page['description']}">
{render_alternates(data, lang)}
<link rel="icon" href="{FAVICON}">
<link rel="stylesheet" href="{link(base, 'assets/style.css')}">
</head>
<body>
<main class="page">

{render_switcher(data, lang, base, page['switcher_label'])}

<header>
  <h1>{data['identity']['name']}</h1>
  <p class="role">{page['role']}</p>
  <p class="where">{page['where']}</p>
  <ul class="contact">
{contact}
  </ul>

  <p class="summary">
    {page['summary']}
  </p>

  <p class="objective">
    {page['objective']}
  </p>
</header>

{sections}

<footer>
  <span>{page['footer_source']}<a href="{repo}">{repo.removeprefix('https://')}</a></span>
  <span class="no-print">{page['footer_print']}<a href="{link(base, lang['pdf'])}">{lang['pdf'].rsplit('/', 1)[-1]}</a>.</span>
</footer>

</main>
</body>
</html>
"""


def main():
    data = json.loads(CONTENT.read_text(encoding="utf-8"))
    for lang in data["languages"]:
        out = ROOT / lang["out"]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_page(data, lang), encoding="utf-8")
        print(f"escrito {lang['out']} ({lang['code']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
