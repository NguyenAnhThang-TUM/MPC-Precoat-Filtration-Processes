# Digital Twin and Model Predictive Control for Precoat Filtration

A foundational research **monograph** (≈90 pages) developing a control-oriented digital-twin and
economic model-predictive-control framework for body-feed precoat filtration: mechanistic
modelling, a free-boundary PDE for the compressible cake, model-order reduction, moving-horizon
estimation, economic MPC, and a stability/performance theory for the cyclic process.

---

## ⚠️ Important: what this is (and is not)

> **This is an illustrative "mock" thesis — an educational scaffold, not peer-reviewed
> research.** Please read before reusing any part of it.

- **No experiments were performed.** Every numerical figure and KPI table is **synthetic and
  explicitly labelled *Illustrative***. They demonstrate the *intended behaviour* of the framework,
  not measured results. Closed-loop claims are *conditional* on calibrating the models to real data
  (see the validation pyramid in the results chapter).
- **The novel modelling and theory are hypotheses, not established results.** The body-feed
  "blinding law", the identifiability propositions, the cyclic-MPC theorems, and the PDE reduction
  bounds are *plausible constructions* written at the level of structure and proof-*idea*. They are
  **not formally proved** and must be checked before use.
- **The bibliography is only partially verified.** The canonical works (Ruth, Hermia, Mayne,
  Rawlings, Landman & White, CasADi, do-mpc, …) are real and a sample was checked against live
  sources, but **many entries' details (volume/issue/pages/year) and some keys were reconstructed
  from memory and may be wrong.** Verify every entry against a DOI before citing.
- **The text and equations** restate standard textbook material (Darcy, Ruth, compressible-cake
  consolidation, MHE, economic MPC, dissipativity/turnpike). These are sound but should be checked
  against the cited primary sources.

In short: use this as a **map, a structure, and a starting point** — not as findings, and not as a
submittable dissertation. See [`DISCLAIMER.md`](DISCLAIMER.md) for the full statement.

---

## Abstract (short)

Precoat filtration dosing is still governed largely by heuristics because no model is at once
*faithful*, *fast*, and *observable*. This monograph builds such a model hierarchy — a distributed
compressible-cake PDE (the "virtual plant") reduced to a lumped DAE (the controller model) — adds a
moving-horizon-estimation digital twin under realistic restricted sensing, and drives it with an
economic nonlinear MPC whose objective is the true operating cost (filter aid + energy + cleaning)
subject to quality and hydraulic constraints. A dedicated chapter develops the stability and
performance theory for the inherently *cyclic* operation (periodic dissipativity, turnpike,
output-feedback via i-IOSS).

## Repository structure

```
.
├── main.tex                 # master file (\input order lives here)
├── preamble.tex             # packages, macros, theorem environments, formatting
├── references.bib           # bibliography (VERIFY before reuse — see disclaimer)
├── chapters/
│   ├── 00_frontmatter.tex   # title, abstract, Kurzfassung, ToC, nomenclature
│   ├── 01_introduction.tex
│   ├── 02_state_of_the_art.tex
│   ├── 03_fundamentals.tex
│   ├── 04_model_development.tex
│   ├── 05_distributed_pde.tex      # free-boundary nonlinear diffusion model (M2)
│   ├── 06_numerics.tex             # FVM/method-of-lines, DAE, POD–DEIM
│   ├── 07_digital_twin.tex         # observability, MHE, sensor placement
│   ├── 08_economic_mpc.tex         # economic objective, OCP, robustness
│   ├── 09_cyclic_mpc_theory.tex    # periodic dissipativity, turnpike, i-IOSS
│   ├── 10_results.tex              # in-silico validation framework (ILLUSTRATIVE)
│   ├── 11_conclusions.tex          # research plan, timeline, dissemination
│   └── 12_appendices.tex           # derivations, parameter tables, worked example
├── Makefile                 # `make` builds the PDF; `make clean` / `make watch`
├── .latexmkrc               # latexmk configuration (pdf via pdflatex + bibtex)
├── .github/workflows/build.yml   # CI: compiles the PDF and uploads it as an artifact
├── CITATION.cff             # "Cite this repository" metadata
├── CONTRIBUTING.md
├── DISCLAIMER.md
└── LICENSE                  # MIT (see "License" below for content note)
```

## Building the PDF

**Requirements:** a TeX Live (or MiKTeX) installation with `latexmk` and the packages loaded in
`preamble.tex` (amsmath, amssymb, mathtools, siunitx, natbib, hyperref, tikz, pgfplots,
algorithm2e, booktabs, microtype, setspace, tcolorbox, …). On Debian/Ubuntu:

```bash
sudo apt-get install texlive-full latexmk      # simplest; or a smaller subset
```

**Build:**

```bash
make            # -> main.pdf   (runs latexmk: pdflatex → bibtex → pdflatex ×2)
# or directly:
latexmk -pdf main.tex
# or fully manual:
pdflatex main && bibtex main && pdflatex main && pdflatex main
```

```bash
make clean      # remove build artifacts (keeps main.pdf)
make distclean  # also remove main.pdf
make watch      # continuous rebuild on save (latexmk -pvc)
```

## Continuous integration

`.github/workflows/build.yml` compiles the thesis on every push/PR using a TeX Live container and
uploads `main.pdf` as a build artifact. Tagged releases (`v*`) additionally attach the PDF to the
GitHub Release. This means anyone can download the compiled PDF without a local LaTeX install.

## Publishing this to GitHub

```bash
# from the repository root:
git init
git add .
git commit -m "Initial commit: precoat-filtration digital-twin/MPC monograph (mock thesis)"

# create the remote and push (GitHub CLI):
gh repo create precoat-filtration-mpc --public --source=. --remote=origin --push
# …or manually, after creating an empty repo on github.com:
git branch -M main
git remote add origin https://github.com/<your-username>/<repo>.git
git push -u origin main
```

After the first push, GitHub will render this README, show a **Cite this repository** button (from
`CITATION.cff`), and run the build workflow. To publish a versioned PDF, push a tag:

```bash
git tag -a v1.0 -m "v1.0"
git push origin v1.0
```

## License

The repository is released under the **MIT License** (`LICENSE`). In addition, the **thesis text,
figures, and equations** (the prose content) may be reused under
[**CC BY 4.0**](https://creativecommons.org/licenses/by/4.0/) with attribution. If you reuse the
content, please also preserve the disclaimer that it is AI-assisted illustrative material.

## Citation

If you reference this scaffold, please cite it *as a mock/AI-assisted document* (see
`CITATION.cff`), and cite the underlying primary sources directly rather than via this repository.

## Acknowledgement

Substantial portions of this document were drafted with AI assistance (Anthropic's Claude). The
human author is responsible for verifying all technical content, references, and claims before any
scholarly use.
