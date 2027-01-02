# Table of contents

New to PGF? Start with the [quick start](../README.md#quick-start) in the README. The pages fall into four kinds, plus one part for developers and a changelog:

| Kind | Read it when you want to |
|---|---|
| [Getting started](#getting-started) | learn PGF step by step |
| [Explanation](#explanation) | understand the model |
| [How-to guides](#how-to-guides) | do one task |
| [Reference](#reference) | look up a key, field or command |
| [Developing PGF](#developing-pgf) | change the code |
| [Changelog](#changelog) | see what changed, month by month |

Where a doc page and the source code file disagree, the source code wins.

## Getting started

Learning PGF step by step, from an empty machine to your own case.

- [Installing](install.md): OpenFOAM and PGF on a clean machine
- [Install the DEM coupling](install-dem.md): YADE and the `--yade` solver
- [Tutorials](tutorials.md): the example cases and what each one models
- [Your own case](case-guide.md): set up and run a case of your own
- [Tips for new cases](case-tips.md): what most often goes wrong, and how to fix it

## Explanation

The physics, and how the code carries it out.

### The model

- [Theory](theory.md): the model, its notation and the gas equations
- [Gas–solid mass exchange](theory-exchange.md): solid reaction rates and the mass that crosses between the phases
- [Gas–solid energy exchange](theory-exchange-energy.md): convection, reaction heat and radiation between the phases
- [The solid](theory-solid.md): solid motion, species, porosity, energy and regimes
- [DEM coupling](theory-DEM.md): how PGF and YADE share the solid

### Reaction energy and chemistry

- [Reaction energy](theory-reaction-energy.md): where a reaction's chemical energy goes, in absolute and in sensible books, with a worked reaction
- [Reaction energy: second example and the rule](theory-reaction-energy-rule.md): a gasification reaction, the rule that each chemical energy is booked once, and the code
- [Heat of reaction](heat-of-reaction.md): what a constant `heatOfReaction` means physically, and its limits
- [Gas reactions against detailed chemistry](gas-reaction-check.md): how close the tutorials' fitted gas set comes to real gas

### Inside the code

- [Code map](code-map.md): where each model lives, one time step in order
- [Solid step](solid-step.md): the solid update, stage by stage
- [DEM exchange](dem-exchange.md): what PGF and YADE swap, and how often

## How-to guides

Short recipes for one task each.

### Install and maintain

- [ParaView and YADE's VTK](paraview-vtk.md): have both on Debian 13
- [Rebuild or uninstall](uninstall.md): start a build over, or remove what was installed

### Set up the chemistry

- [Choose a `heatOfReaction`](choose-heat-of-reaction.md): sign, basis and value for each solid reaction, with literature values
- [Write reversible gas reactions](reversible-gas-reactions.md): let equilibrium cap the flame temperature with pure O₂
- [Add tar that cracks from heat](tar-cracking.md): fresh wood tar as a gas that breaks down in hot zones

### Run and look at results

- [Run on a server](containers.md): one Apptainer image file
- [View results in ParaView](paraview.md): look at a case and compare two

## Reference

Every input file, key and command, to look things up.

### Case files

- [Case reference](case-reference.md): a map of every field and input file
- [Case fields and boundaries](case-fields.md): the fields in `0/`
- [Solid and chemistry files](case-solid.md): solid components and reactions
- [The solid model file](case-pyrolysis.md): `pyrolysisProperties`: heat, movement, regimes and checks
- [Heat, flow and radiation files](case-transport.md): transfer, resistance, radiation, `system/`
- [DEM case files](case-dem.md): `yadeProperties` and `lambdaDict`

### The pgf tool

- [The pgf tool](pgf.md): the settings, builds and runs pgf manages
- [pgf reference](pgf-reference.md): every page of `pgf help`

## Developing PGF

Changing PGF safely.

- [Contributing](../CONTRIBUTING.md): branches, PRs and the documentation rules
- [The build system](build.md): variants, targets and where things land
- [Regression testing](regression-testing.md): run the tests, add a case
- [Regression testing in CI](regression-ci.md): GitHub Actions and other toolchains
- [Regression testing reference](regression-reference.md): run records, drivers by hand, the DEM suite, scripts
- [Testing a fresh install](fresh-install-testing.md): the install page in a clean container
- [Development workflow](dev-workflow.md): one worktree per task, from branch to server run to merge
- [Developer tools](dev-tools.md): clangd, Serena, git hooks, Doxygen

## Changelog

What changed, in plain words, one page per month.

- [January 2027](changelog-2027-01.md): less heat goes missing, and the gas can feel the bed it flows through
- [December 2026](changelog-2026-12.md): a more realistic fire, a bed of wood that stays full, and what comes next
- [November 2026](changelog-2026-11.md): reactions put right, one command for everything, a newer OpenFOAM
- [October 2026](changelog-2026-10.md): no gas or heat gets lost, and the solid model is split into parts
- [February to September 2026](changelog-2026-02-to-09.md): the solid learns to move, pieces of wood join, first tests
- [2021 to 2025](changelog-2021-to-2025.md): the first version, the paper, and the move to OpenFOAM v2406
