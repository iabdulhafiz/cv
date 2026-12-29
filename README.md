# Ibrahim Abdulhafiz — CV

[![Render CV](https://github.com/iabdulhafiz/cv/actions/workflows/render.yml/badge.svg)](https://github.com/iabdulhafiz/cv/actions/workflows/render.yml)
[![GitHub Pages](https://img.shields.io/badge/pages-live-00008b)](https://iabdulhafiz.github.io/cv/)
[![Single source](https://img.shields.io/badge/source-cv.yaml-informational)](cv.yaml)

An **LLM-friendly CV**: one structured YAML file is the single source of truth, and a small Python renderer turns it into a PDF, an HTML page, Markdown, JSON and plain text — all deterministic, all committed under [`dist/`](dist/).

### 📄 Share the PDF

| What | Link |
| --- | --- |
| **PDF (always latest, one click to download)** | **https://github.com/iabdulhafiz/cv/releases/latest/download/Ibrahim_Abdulhafiz_CV.pdf** |
| PDF (hosted on GitHub Pages) | https://iabdulhafiz.github.io/cv/Ibrahim_Abdulhafiz_CV.pdf |
| Web version (HTML, same content) | https://iabdulhafiz.github.io/cv/ |
| For LLMs | [`llms.txt`](llms.txt) |

The PDF in [`dist/Ibrahim_Abdulhafiz_CV.pdf`](dist/Ibrahim_Abdulhafiz_CV.pdf) is regenerated on every push and published both to GitHub Pages and as an asset on the [`cv-latest` release](https://github.com/iabdulhafiz/cv/releases/latest), so the links above never go stale.

### 📄 PDFs for different audiences

The workflow produces one PDF per render; to make a tailored version (e.g. a shorter résumé for a specific role), ask an LLM to edit a copy of `cv.yaml` per [`AGENTS.md`](AGENTS.md) and run `./scripts/render.sh --out out/<name>` — the PDF lands at `out/<name>/Ibrahim_Abdulhafiz_CV.pdf`.

[![CV page 1 preview](dist/preview.png)](dist/Ibrahim_Abdulhafiz_CV.pdf)

---

## Summary of Experience

Ibrahim Abdulhafiz is a robotics and embodied-AI system engineer working across humanoid locomotion, reinforcement learning, robot learning, computer vision and full-stack autonomy. He is currently a **Senior System Integration Engineer at the Technology Innovation Institute** in Abu Dhabi, where he works on humanoid system design and trains/validates custom RL and vision-language-action (VLA) loco-manipulation architectures. In parallel he is the **founder of G0ai / Dexabot / TIIR AI** in Toronto, building teleoperation-plus-autonomy stacks for embodied AI, and a **PhD researcher in the Active and Interactive Robotics Lab at the University of Waterloo**, studying bipedal and humanoid locomotion in human-centric environments with RL simulation.

Before the PhD he shipped autonomous systems end-to-end: as a founding computer-vision engineer at **Pilotier** he built the autonomy pipeline for a modified 2024 Hyundai Kona (depth, 3D detection, BEV, path planning, TensorRT on Jetson Orin, Unreal simulation), and as a researcher and project lead at **RMAL (Toronto Metropolitan University)** he developed deep-learning visual servoing for tendon-driven continuum robots (CASE 2022). He holds an MS in Computer Science from **Georgia Tech** (Computational Perception & Robotics), an MASc in Biomedical Engineering from **TMU** (ultrasound-based 3D catheter shape estimation, RA-L 2023) and a BEng in Biomedical Engineering from **TMU** (EMG-actuated prosthetic hand startup *Intelligent Prosthetics*).

### Roles at a glance

| Period | Role | Organization | Location |
| --- | --- | --- | --- |
| 2026 – Present | Senior System Integration Engineer | Technology Innovation Institute | Abu Dhabi, UAE |
| 2024 – Present | Founder and Consultant | G0ai / Dexabot / TIIR AI | Toronto, Canada |
| 2021 – 2024 | Computer Vision / Autonomy Engineer | Pilotier | Canada |
| 2018 – 2021 | Researcher, Project Lead | RMAL Robotics and Manufacturing Automation Lab | Toronto, Canada |
| 2018 – 2021 | Founder | Myotics | Toronto, Canada |

### Selected highlights

- **Humanoid robotics (TII):** system design of humanoids; training and validating custom RL and VLA loco-manipulation architectures; underlying stack for humanoid operations in uncontrolled environments.
- **Entrepreneurship (G0ai / Dexabot / TIIR AI):** founded and led a startup to accelerate embodied AI development; achieved a first-of-a-kind teleoperation drive on a car via mobile data over 3,000 km away; drone consulting for security and autonomous delivery; novel patentable autonomous payload deployment system; 100% autonomous flight on a PX4 / Ardupilot / ROS / Arduino stack.
- **Autonomy (Pilotier):** founding computer-vision engineer; SOTA depth estimation, 3D detection and BEV generation; A\*, Hybrid A\* and RL/DL path planning; TensorRT optimization on Jetson Orin; Unreal Engine simulation integration; CAN capture/spoofing on a 2024 Hyundai Kona with a fully autonomous closed-track drive.
- **Research (RMAL):** vision-based control of tendon-driven continuum manipulators; CNN pose regression from camera; hybrid Siamese/UNet/LSTM architecture; sim2real datasets with OpenCV and Blender; SLAM for ground truth; paper presented at CASE 2022.
- **Myotics:** robotics kit for STEM education and *Myo Code*, an AI/NLP programming paradigm on Azure; **World Finalist, Microsoft Imagine Cup 2021**.

### Education

| Period | Degree | Institution | Location |
| --- | --- | --- | --- |
| 2024 – Present | PhD, Mechanical and Mechatronics Engineering | University of Waterloo | Waterloo, Canada |
| 2023 – 2024 | MS, Computer Science (GPA 3.75/4.00) | Georgia Institute of Technology | Atlanta, USA |
| 2020 – 2023 | MASc, Biomedical Engineering (GPA 3.83/4.33) | Toronto Metropolitan University | Toronto, Canada |
| 2016 – 2020 | BEng, Biomedical Engineering (GPA 3.98/4.33) | Toronto Metropolitan University | Toronto, Canada |

### Patents and Publications

- **[J.2]** I. Abdulhafiz & F. Janabi-Sharifi, *A Hybrid approach to 3D shape estimation of catheters using ultrasound images*, IEEE Robotics and Automation Letters, 8(4), 1912–1919, 2023. DOI: 10.1109/LRA.2023.3244415
- **[J.1]** S. Norouzi-Ghazbi, A. Mehrkish, I. Abdulhafiz, et al., *Design and experimental evaluation of an automated catheter operating system*, Artificial Organs, 45(6), E171–E186, 2021. DOI: 10.1111/aor.13870
- **[C.1]** I. Abdulhafiz, et al., *Deep Direct Visual Servoing of Tendon-Driven Continuum Robots*, IEEE CASE 2022, pp. 1977–1984. DOI: 10.1109/CASE49997.2022.9926723
- **[T.1]** I. Abdulhafiz, *Deep-learning Approach For 3D Shape Estimation Of Catheter Using Ultrasound*, MASc thesis, Toronto Metropolitan University, 2023.
- **[S.1]** J. Tokarsky, I. Abdulhafiz, et al., *PLT-D3: A High-fidelity Dynamic Driving Simulation Dataset for Stereo Depth and Scene Flow*, manuscript submitted for publication in NeurIPS, 2024. arXiv:2406.07667

**Skills:** C, C++, C#, Python, MATLAB, Java, JavaScript, Elixir, Rust · Computer Vision, Deep Learning, Data Science, Big Data, AI, DevOps · GCP, AWS, Azure · Fusion 360, Solidworks, EasyEDA, KiCad.

---

## Outputs

Everything in [`dist/`](dist/) is generated from [`cv.yaml`](cv.yaml):

| File | Format | Best for |
| --- | --- | --- |
| [`dist/Ibrahim_Abdulhafiz_CV.pdf`](dist/Ibrahim_Abdulhafiz_CV.pdf) | PDF (3 pages, LaTeX) | Sending to people, printing; same look as the original CV |
| [`dist/index.html`](dist/index.html) | HTML (self-contained) | GitHub Pages, browsing, printing from a browser |
| [`dist/preview.png`](dist/preview.png) | PNG | README preview and link previews |
| [`dist/cv.md`](dist/cv.md) | Markdown | LLM context, RAG, code review of content changes |
| [`dist/cv.json`](dist/cv.json) | JSON | Programmatic use; includes derived `period`, `date_display`, `citation` fields |
| [`dist/cv.txt`](dist/cv.txt) | Plain text | Grep, pasting into prompts |
| [`dist/cv.tex`](dist/cv.tex) | LaTeX | Overleaf / custom LaTeX builds (generated) |
| [`dist/llms.txt`](dist/llms.txt) | llms.txt | Standard LLM entry point listing the files above |

## Repository layout

```text
.
├── cv.yaml                    # ← the only file you edit (canonical, LLM-friendly data)
├── assets/cv.css              # stylesheet inlined into the HTML render
├── scripts/build.py           # YAML → MD · TXT · JSON · HTML · TeX → PDF · PNG
├── scripts/render.sh          # creates .venv if needed, then runs build.py
├── Makefile                   # make render / make render-nopdf
├── requirements.txt           # PyYAML (only Python dependency)
├── llms.txt                   # LLM entry point (copied to dist/llms.txt)
├── AGENTS.md                  # rules for AI coding agents editing this repo
├── dist/                      # generated + committed outputs, deployed to Pages
├── archive/original/          # original LaTeX zip contents, untouched
└── .github/workflows/render.yml  # CI: render → commit dist/ → deploy Pages → artifact
```

## How to render

### Automatically (GitHub Actions)

Every push to `main` (or a manual **Render CV → Run workflow**) triggers [`render.yml`](.github/workflows/render.yml), which:

1. installs TeX Live, Ghostscript, Poppler and PyYAML,
2. runs `python scripts/build.py --require-pdf`, which produces the **PDF** plus HTML/Markdown/JSON/TXT/TeX and `preview.png`,
3. if `dist/` changed, commits the refreshed outputs back to `main` (`[skip ci]`),
4. refreshes the [`cv-latest` release](https://github.com/iabdulhafiz/cv/releases/latest) with the new PDF (stable share link),
5. deploys `dist/` to GitHub Pages and uploads it as the `cv-render` workflow artifact.

So the usual edit loop is: change `cv.yaml` on GitHub → wait for the Action → the PDF is live and `dist/` is updated. To share the CV, send people **https://github.com/iabdulhafiz/cv/releases/latest/download/Ibrahim_Abdulhafiz_CV.pdf**.

### Locally

Requirements:

- Python 3.9+ (only third-party package: **PyYAML**; `make render` installs it in `.venv/` automatically)
- Optional, for the PDF and preview: a TeX distribution with `pdflatex` and the packages `fontawesome5`, `tcolorbox`, `cfr-lm`, `titlesec`, `enumitem`, `fancyhdr`, `geometry`, `hyperref` (TeX Live Full/MacTeX covers all), plus `gs` or `pdftoppm` for `preview.png`

```bash
git clone https://github.com/iabdulhafiz/cv.git
cd cv

make render             # everything: PDF + PNG + HTML + MD + JSON + TXT + TeX
make render-nopdf       # same, without LaTeX (works with just Python)
./scripts/render.sh --out /tmp/cv-out   # custom output directory

# or directly, with your own Python environment:
pip install -r requirements.txt
python scripts/build.py
python scripts/build.py --skip-pdf        # no TeX needed
python scripts/build.py --require-pdf     # fail instead of skipping if TeX is missing (CI mode)
```

If `pdflatex` is not installed, the build still writes the HTML, Markdown, JSON, plain-text and `.tex` outputs and prints a notice; it does not fail.

### Editing the CV

Edit `cv.yaml`, then run `make render` and commit `cv.yaml` together with `dist/`. Rules (also in [`AGENTS.md`](AGENTS.md)):

- **Dates** are strings: `"2026"`, `"2021-05"`, or `present`. Display strings (`2026 – Present`, `May 2021`) are derived by the renderer — never store them.
- **Descriptions** (`summary`, `highlights`) accept light inline Markdown only: `[text](url)`, `*italic*`, `**bold**`.
- **Order** of items in each list is the order shown in the CV.
- **Publication IDs** (`T.1`, `C.1`, `S.1`, `J.1`, `J.2`) are stable citation keys in the `id` field; citations are assembled from structured fields (`authors`, `year`, `title`, `venue`, `volume`, `issue`, `pages`, `doi`, `url`, …).
- Link `icon` values: `globe`, `github`, `linkedin`, `youtube`.
- Never edit `dist/` by hand — it is overwritten on every render.

The build is deterministic (no timestamps in outputs), so a no-op re-render produces no diff.

## Using this repo with LLMs

| Use case | Point the model at |
| --- | --- |
| Read the whole CV | [`https://iabdulhafiz.github.io/cv/cv.md`](https://iabdulhafiz.github.io/cv/cv.md) |
| Discover all files | [`https://iabdulhafiz.github.io/cv/llms.txt`](https://iabdulhafiz.github.io/cv/llms.txt) |
| Extract exact fields | [`https://iabdulhafiz.github.io/cv/cv.json`](https://iabdulhafiz.github.io/cv/cv.json) or [`cv.yaml`](cv.yaml) |
| Tailor a resume to a job description | give the model `cv.yaml` (or `cv.md`) and ask for a re-ordered, re-worded subset — facts and IDs stay stable |
| Update the CV by agent | follow [`AGENTS.md`](AGENTS.md): edit `cv.yaml`, run `make render`, commit `cv.yaml` + `dist/` |

Example prompt:

> Read `cv.yaml` from https://github.com/iabdulhafiz/cv and write a 150-word tailored summary for a humanoid-robotics role. Keep every claim grounded in the file; do not invent metrics.

## Provenance and license

- Original source: `CV_Ibrahim_Abdulhafiz_09_2026.zip` → LaTeX CV built on the **Academic CV LaTeX Template** by Dubasi Pavan Kumar ([LinkedIn](https://www.linkedin.com/in/im-pavankumar/)). The untouched originals live in [`archive/original/`](archive/original/). The generated `cv.tex` keeps the original preamble and macros so the PDF matches the original layout.
- CV content © Ibrahim Abdulhafiz; rendering code MIT. See [`LICENSE`](LICENSE) for details.
