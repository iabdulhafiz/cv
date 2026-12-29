.PHONY: render render-nopdf clean

# Full render: HTML, Markdown, JSON, plain text, LaTeX, PDF and preview.png
render:
	./scripts/render.sh

# Same, but skip LaTeX/PDF (no TeX installation needed)
render-nopdf:
	./scripts/render.sh --skip-pdf

clean:
	rm -rf build .venv
