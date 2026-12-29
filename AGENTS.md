# AGENTS.md — instructions for AI coding agents

This repository holds Ibrahim Abdulhafiz's CV. It is designed so an LLM can update the CV safely.

## Golden rules

1. **`cv.yaml` is the only source of truth.** Never hand-edit anything in `dist/`. `dist/` is generated.
2. After changing `cv.yaml`, run `make render` (or `./scripts/render.sh`; use `--skip-pdf` if TeX is not installed) and commit `cv.yaml` together with the refreshed `dist/` files.
3. **Do not invent facts.** Never add metrics, dates, links, publications, or roles that the owner did not provide. Keep existing wording unless asked to rewrite it.
4. Ask before deleting an entry, changing employment dates, or altering contact details.
5. Do not commit the original zip archive or `.venv/` or `build/`.

## Editing conventions (`cv.yaml`)

- Dates are strings: `"2026"`, `"2021-05"`, or `present`. Display formats (`2024 – Present`, `May 2021`) are derived automatically.
- Descriptions (`summary`, `highlights`) accept light inline Markdown only: `[text](url)`, `*italic*`, `**bold**`. No other Markdown/HTML.
- Keep list order — it is the order shown in the CV.
- `publications.items[].id` values (`T.1`, `C.1`, `S.1`, `J.1`, `J.2`) are stable citation keys; keep them stable.
- `person.links[].icon` and `links[].icon` accept: `globe`, `github`, `linkedin`, `youtube`.

## File map

| Path | Role |
| --- | --- |
| `cv.yaml` | Canonical structured CV data (edit this) |
| `assets/cv.css` | Stylesheet inlined into `dist/index.html` |
| `scripts/build.py` | Single renderer: YAML → MD, TXT, JSON, HTML, LaTeX, PDF, PNG |
| `scripts/render.sh`, `Makefile` | Convenience wrappers that set up `.venv` |
| `dist/` | Published outputs (also deployed to GitHub Pages) |
| `llms.txt` | LLM entry point (copied into `dist/llms.txt`) |
| `archive/original/` | Original LaTeX CV (reference only) |
| `.github/workflows/render.yml` | CI: render, refresh `dist/`, deploy Pages, upload artifact |

## Rendering

```bash
make render                      # everything (needs pdflatex + gs/pdftoppm for PDF/PNG)
./scripts/render.sh --skip-pdf   # HTML/MD/JSON/TXT/TeX only
.venv/bin/python scripts/build.py --require-pdf   # CI mode
```

## Verification checklist after an edit

- `make render` exits 0 and lists the refreshed files in `dist/`.
- `dist/cv.md` and `dist/Ibrahim_Abdulhafiz_CV.pdf` contain the new/changed text.
- `dist/cv.json` parses as valid JSON.
