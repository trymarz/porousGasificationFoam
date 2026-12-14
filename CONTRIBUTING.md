# Contributing

This page explains how to work on PGF: where things are in the repository, naming branches, tracking work in issues, writing PRs and keeping the documentation right. New contributors should start here.

## Repository layout

```
porousGasificationFoam/    main solver source (time loop, equations)
porousGasificationMedia/   libraries (pyrolysis, chemistry, radiation, DEM)
tutorials/cases/           tutorial cases
utilities/                 helper scripts (pgf internals, Python tools, compile_commands)
utilities/pgf/             pgf's parts: build driver, test tiers, settings, registry
applications/test/         regression framework, tooling tests, test tiers (tiers.conf)
applications/utilities/    pgfView, the ParaView viewer behind pgf view
thermoData/                solid thermophysical data for cases
submodules/                yade-pgf and PgfDemBridge, for DEM builds
container/                 toolchain container recipe
pgf                        the pgf command: settings, builds, runs, tests (pgf help)
Allwmake                   build everything except DEM, via pgf build
Allwclean                  clean the in-tree build cache of every target; builds stay (pgf gc removes them)
doc/                       documentation and Doxygen source
```

## Branch naming

A branch that resolves an issue keeps the name GitHub gives it when you create it from the issue ([issue tracking](#issue-tracking)): the issue number and title, e.g. `358-short-invariants`. Any other branch uses a short prefix that signals intent, followed by a kebab-case descriptive name. Six prefixes cover everything:

| Prefix | Used for |
|---|---|
| `feature/` | New user-facing capability — a new solver field, model, or tutorial exercising real functionality. |
| `fix/` | A bug a user can see is fixed. |
| `refactor/` | Code restructure intended not to change behaviour. Flag for careful review. |
| `docs/` | Documentation only (README, `doc/`, AGENTS.md, comments). |
| `test/` | Tests only: regression cases, baselines, tooling tests. |
| `chore/` | Everything else meta — formatter configs, build/Make tweaks, `.gitignore`, dependency bumps, tooling. |

Examples: `feature/UsInterp-laplace-smoothing`, `fix/regression-allrun-set-u`, `chore/format-and-docs`.

A single branch may bundle multiple low-risk meta concerns (e.g. formatter, docs, and dev-workflow changes can ride on one `chore/...` branch). Anything that can affect numerical results stays on its own branch.

## Issue tracking

Each piece of planned work has a public GitHub issue. Its labels and state show where the work stands. The maintainer also tracks the issues on a project board, "PGF development", which is private.

Two labels say whether an open issue is being worked on: `active` for current work, `parked` for work planned for later. To park an issue, swap `active` for `parked` and keep its title and other labels; older issues may still carry a `[=== PARKED ===]` title prefix from before.

Working detail (files to touch, approach, progress) goes in the PRs that resolve the issue and in its comments. Create the branch from the issue's **Development** panel ("Create a branch"), so GitHub links the two. Put `Closes #<issue>` in the PR body, so merging the PR closes the issue.

## Merge strategy

The repository uses **squash merge** — each PR becomes one commit on `main`, whose message is the PR title followed by the PR body; the maintainer merges, once every CI check on the PR has passed. This keeps `main` linear and easy to scan with `git log --oneline`, while preserving the *why* and verification context inside `git log` / `git show`.

Because the squash commit is permanent and per-branch commits are not, the convention below applies to **PR titles and bodies**, not to individual commits on your working branch. Commit however you like locally; the squash collapses it.

## PR titles

```
<type>[(<scope>)]: <imperative subject>
```

- `<type>` is one of `feat`, `fix`, `refactor`, `docs`, `test`, `chore` — the same words as the branch prefixes (`feat` is the short form of `feature`).
- `<scope>` is optional. Use it when it adds clarity (e.g. `fix(regression): ...` vs an unrelated bug fix). Scopes in use: `regression`, `DEM`, `pgf`, `install`, `build`, `tutorials`, `pyrolysis`, `AGENTS`.
- Subject is in imperative mood, lowercase first letter after the colon, ≤72 characters, no trailing period.

Examples:

```
feat(DEM): add UsInterp Laplace smoothing for solid velocity
fix(regression): keep Allrun/Allclean working under set -u
docs(README): clarify default chemistry
chore: apply clang-format across solver
```

## PR body

Opening a PR auto-populates the description from `.github/pull_request_template.md`. Three sections:

- **Summary.** One or two sentences on what the PR changes. Always fill this in.
- **Why.** The motivation: a symptom, a missing capability or a bug. Skip if the diff is obviously self-justifying (typo fix, formatter run).
- **Verification.** What you actually ran or checked: build target, tutorial cases, regression suite, residual sanity. Skip if the change cannot affect runtime (README only).

Aim for terse and specific. The body becomes part of `main`'s history once squash-merged, so future-you (and `git log`) benefit from precision now.

## Code changes

- **Crash explicitly.** When the solver reaches an invalid state, stop with a `FatalError` that says what went wrong. Do not add new numerical floors, clamps or silent fallbacks to keep a run going: they hide the bug. The guards that exist are documented with their model.

## Documentation

### The code wins

When a doc page and the code disagree, the code is right and the page gets fixed. This holds for every page, practical ones included. The code changes faster than the docs, and the docs must not mislead.

### Each fact has one home

Other pages link to that home instead of repeating the fact. Where the home is depends on the kind of fact:

- **What the code does exactly**: an equation term, a dictionary key and its default, a `pgf` flag, a build path, the order of stages. Its home is the code: source comments, `pgf help`, the dictionary readers. A doc page may restate such a fact only with a pointer to its source (a file, or `pgf help <topic>`), so a reader can check it. Restate less, point more.
- **What the code does not say**: why the model is built this way, its assumptions and what it leaves out on purpose, how to approach a task (set up a case, choose a model, debug a run), and how the pieces fit together. The docs own this.

### Page groups

The pages fall into four kinds, after [Diátaxis](https://diataxis.fr/), plus a group for developers. *Getting started* teaches step by step, from installing to your own case. *How-to guides* each solve one task. *Reference* pages list every input file, key and command, to look things up. *Explanation* pages give the physics and how the code carries it out. *Developing PGF* comes last. Inside a group, pages run from overview to detail. The table of contents, [doc/README.md](doc/README.md), lists every page by group, one line each; each page's sections are in the page itself.

Getting-started and how-to pages hold workflow and advice; exact flags and keys point to `pgf help` and the code. Reference pages say which source reads each key. Of the explanation pages, the model pages give the physics, its assumptions and what is left out, with short-form equations and physics before code names; the code pages are mostly maps with pointers into the source.

A new page joins one group: add its line to `doc/README.md`. A tooling test (`applications/test/tooling/test_docToc.sh`, which runs `utilities/check-doc-toc.py`) fails while a page is missing there. Add the page to the `nav` in `mkdocs.yml` too, in the same group; the site build fails on a page left out.

### Source comments

Comments follow OpenFOAM style: a `Description` block in the file banner, `//-` briefs above declarations, `// ...` narrative inside function bodies for non-obvious steps. A comment is at most 3 lines; a longer one signals code that wants a named function, not more prose. The banner `Description` is exempt, as the one-time design spec of the file, but it should not restate the briefs below it.

### Rendering

The docs are read mainly on the documentation site, <https://trymarz.github.io/porousGasificationFoam/>. It is built from the same Markdown files by Zensical (`mkdocs.yml`), and GitHub's own view of the files is the fallback. Use what both render well: colour-coded equations (`\color{...}` in `$$` math, one colour per kind of term), SVG figures in `doc/img/`, mermaid diagrams, and relative links between pages, written as they work on GitHub. The site build maps them: the README becomes the home page, `doc/README.md` the contents page, and links to files outside `doc/` (sources, tutorial cases) point to GitHub. `utilities/site/stage.py` does this on a copy of `doc/` in `.site-docs/`, which the site is built from; `utilities/site/pgf_markdown.py` adds wrap points to inline code and turns a lone picture into a captioned figure.

Site-only features, such as note boxes (`!!! note`) and content tabs, are allowed where they help a reader. GitHub shows them as plain text, so keep them few.

**Folded detail.** A `<details>` box, which both views fold, keeps the narrative short without dropping a fact. Use one to clarify a term, to show why a choice was made, naming the issue or PR that settled it and the source file, so the choice can be traced and checked later, or to hold issue and PR links that would clutter the text. A box is not a store for history, and a key fact stays in the main text even when it is complicated.

**Previewing the site.** Install Zensical in a Python virtual environment, stage the pages and serve the site from the checkout:

```bash
python3 -m venv ~/.venvs/zensical && ~/.venvs/zensical/bin/pip install zensical==0.1.5
```

```bash
python3 utilities/site/stage.py && PYTHONPATH=utilities/site ~/.venvs/zensical/bin/zensical serve
```

Then open <http://127.0.0.1:8000>. The site is built from the staged copy: after an edit, run `python3 utilities/site/stage.py` again in another terminal, and the open page reloads. The same two steps with `zensical build --strict` are the check the `docs` workflow runs on each PR: it fails on a broken link or anchor and on a page missing from the `nav`. A push to `main` deploys the site.

### Layout

Each heading level has one job. On a page, `##` sections are its parts; GitHub draws a line under each, so add no rule (`---`) of your own. `###` groups related topics; a rule before each `###` group helps on a long page whose groups the reader scans, such as the tutorial list. `####` is one topic, such as one equation or one stage. Inside a topic, a bold run-in label (`**Label.**`) opens a sub-topic paragraph, and a bullet with a bold label is for three or more parallel rules. Issue and PR numbers are links, since GitHub does not link a bare `#123` in a file.

### Voice

Write short, plain sentences in the simplest words that stay accurate, with one idea per paragraph and the physics before the code names. Start each page and each paragraph with a full sentence that says what the reader gets.

The docs should read like a book: a reader can follow a page from start to end, stop, and later find their place again. In practice:

- **Exact, never loose.** Friendlier wording must keep every fact. If a sentence can be read two ways, rewrite it.
- **The rule first, then the exception.** Say what holds in general, then name what differs ("PGF solves its transport equations with … The one field it does not solve for is …").
- **No restating.** Drop a clause that only repeats what the sentence before already implies.
- **Use the field's own terms** (homogeneous and heterogeneous reactions, skeletal and bulk density), each explained once where it first appears.
- **Mark the key term.** Put the one term a paragraph is about in italics where it is introduced, so a returning reader can spot it.
- **What the solver does, not every edge case.** A page for new users says what PGF does; caveats that only matter to developers or to unusual setups go on the detail pages, linked.
- **End with where to read more**, as a link to the page or section, not a vague pointer.

### When you submit a PR

- **Behaviour change** → update the code comment in the same commit, and any doc restatement that points to it.
- **Loop structure or step ordering change** → update the per-step flow in `doc/code-map.md`, and `doc/solid-step.md` for the solid step.
- **Equation change** → update the short-form equation in `doc/theory.md`.
- **New `pgf` flag or dictionary key** → document it in `pgf help` or the reader's code first; a doc page links to it or restates it with a pointer. After any change to `pgf help`, run `utilities/gen-pgf-reference.sh` to regenerate `doc/pgf-reference.md`; a tooling test fails until you do.
- **New insight** → if it is *what the code does*, write it in a code comment or `pgf help`. If it is *why*, *how to* or *how the pieces fit*, it belongs in `doc/` or the README.
- **Heading renamed or removed** → fix the links to it; `grep -rn '<page>.md#<old-anchor>'` finds them.
- **Duplicate found** → reduce it to one home plus links in the same PR. No need to wait for a cleanup branch.

## Private companion repository

The maintainer keeps work not meant for publication (e.g. third-party gasifier campaigns, server runs) in a private repo added as a second remote, `private`.

- Private branches and issues live on `private`. Its `main` is public `main` plus private-only commits, synced by merging `origin/main` into it.
- To publish, branch from `origin/main`, cherry-pick (or `git checkout <commit> -- <paths>`) only the wanted changes, push to `origin` and open a public PR.
- `utilities/githooks/pre-push` refuses a push to the public repo when an outgoing commit touches a path listed in `utilities/githooks/private-paths`; deleting such a path is allowed. It needs the hooks enabled: [developer tools → Git hooks](doc/dev-tools.md#git-hooks).

[← Back to the table of contents](doc/README.md)
