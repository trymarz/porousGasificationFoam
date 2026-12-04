# Solid step

This page follows what `volPyrolysis::evolveRegion()` does in one time step, stage by stage, in the order the code runs them. It is step 4 of the [per-time-step flow](code-map.md#per-time-step-flow).

The source is `porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/volPyrolysis.C`; each module lives in a subdirectory next to it.

## Overview

The solid step runs in five groups of stages:

1. **Rates and exchange** (stages 1–4): from the state at the start of the step, the solid chemistry computes its reaction rates, and the solid and gas exchange heat.
2. **Solid flux** (stage 5): the solid flux is limited so that no cell gives more solid than it holds or takes more than it has room for.
3. **Species, then energy** (stages 6–8): the solid masses are solved, then the solid temperature; the cells are sorted into solid regimes, and the DEM coupling gets its temperature term.
4. **Porosity and bed** (stages 9–12): the porosity follows from the new solid mass, the bed may collapse or empty cells, and the result is checked.
5. **Reports** (stage 13): the mass budget of the step.

Each stage reads what the stages above it left, so the order sets the results.

For each stage the list below gives what it reads, what it writes and what it checks, as each module's header lists them. The word after the stage's name (model, equation, …) is its kind; [kinds and ownership](#kinds-and-ownership) explains them. Every check that aborts the run can be turned off with `failOnInvalidSolidState` (on by default).

## The stages

### Rates and exchange, from the step-start state

#### 1. `markReactingCells()`

Kind: volPyrolysis, setting up the chemistry model.

- Reads: the gate `connectedAtStepStart`.
- Writes: the chemistry's per-cell reacting flag. Only cells that are active and connected at step start react, so the solid energy equation books every reaction heat.
- Checks: none.

#### 2. `updateTransferCoefficients()`

Kind: model (`GasSolidHeatExchange`, specie transfer).

- Reads: for `GasSolidHeatExchange`, `Ts`, `rho`, `porosity`, `porosityF0` and the gas thermo; the specie transfer model (`ST()`) does not list what it reads.
- Writes: the heat transfer coefficient (owned by `GasSolidHeatExchange`, skipped under `frozenTemperature`) and volPyrolysis's `specieTransferCoeff`.
- Checks: none.

#### 3. `solveChemistry()`

Kind: model (solid chemistry).

- Reads: the chemistry model's own inputs; its header does not list them.
- Writes: the chemistry's sources `RRs` and `RRg`, and volPyrolysis's `chemistrySh` and chemistry time step. `RRpor` is not stored: the chemistry computes it from `RRs` whenever a stage asks for it.
- Checks: none.

#### 4. `exchangeHeatWithGas()`

Kind: model (`GasSolidHeatExchange`).

- Reads: `Ts`, `rho`, `porosity`, `porosityF0`, the gas `T` and `hs_i`, the gate, and this step's `Srho_i`, the same per-species sources that `rhoEqn.H` and `YEqn.H` read.
- Writes: only what it owns: `gasProductEnthalpyAtTs`, `gasReactantEnthalpyAtTg`, `heatUpGasReactantsToTs`, and the gas-solid heat transfer (unless in `frozenTemperature` or inactive).
- Checks: none.

### Solid flux

#### 5. `limitSolidFlux()`

Kind: model (`SolidFluxLimiter`).

- Reads: `Us`, `Ym`, `rho`, `Ts`, the chemistry's `RRs` and `RRpor`, the SolidState thresholds.
- Writes: nothing itself; `limit()` returns the flux, which volPyrolysis stores in `phiSolid`. Before that, when limiting is on, volPyrolysis refreshes the `Ym` patches, since the bed motion and `updateSolidState()` of the last step changed what they depend on.
- Checks, right after: **`SolidDiagnostics::checkSolidCrossing()`** (diagnostics) on the limited flux, before any solid field moves. It applies `solidBoundaryPolicy` (by default `error`: the run stops) to solid entering an inheriting patch, solid entering declaring faces whose `Yi` sum to zero, and solid crossing a wall-type patch ([case fields → solid boundary conditions](case-fields.md#solid-boundary-conditions)).

### Species, then energy

#### 6. `SolidSpeciesTransport::solve()`

Kind: equation.

- Reads: `phiSolid`, the chemistry's `RRs`; `Us` and `porosity` only for the abort report.
- Writes: `Ym` (solved, clipped, then its patches corrected), `Ys` from `Ym`, and the per-specie mass fluxes `phiYm` for the energy step. Through `DemCoupling` it resets `lambdaDot` and adds the chemistry term, with `Ym_i` taken before it is solved.
- Checks, per specie after its solve: **`checkSpecieMass()`** aborts on an impossible `Ym_i`; then negative mass is clipped to 0 and booked in `clippedMass`.

#### 7. `SolidEnergy::solve(phiYm)`

Kind: equation.

- Reads: `Ym`, `rho`, `K`, the `phiYm` from stage 6, the radiation, reaction and exchange sources, the gas `T`, the SolidState masks and gate; `Us` and `porosity` only for the abort report.
- Writes: `Ts` (the unknown), the solid thermo through `solidThermo.correct()` (which sets the `rho` read by stages 7a and 9), and its own `radiationSh`. Under `frozenTemperature` it sets only `radiationSh`, and stage 7b does nothing.
- Checks: **`abortOnInvalidTs`** after the enthalpy balance, on cells holding more than trace mass.

<details>
<summary>How stage 7 discretises storage, advection and conduction</summary>

Discretisation ([theory](theory.md#solid-energy)):

- Storage: with Euler the two storage terms are `(ρc_p* T_s − H⁰)/Δt`, i.e. `∂H/∂t − Σₖ R_k c_p,k T_s`. The first follows the case's `ddtSchemes`; the second is zero unless transport changed the mass.
- Advection: explicit, upwind on each specie's own mass flux `phiYm` (`advectiveEnthalpyFlux`).
- Conduction: implicit, cut at the bed border (`conductionWithinSolid`): coefficients are zeroed on every internal, processor and cyclic face where the interpolated `solidPresent` lies strictly between 0 and 1. No non-orthogonal correction.

</details>

#### 7a. `classifyPostStep()`

Kind: state update (`SolidState::classify()`).

- Reads: `Ym`, `rho` from stage 7, the porosity they give (the expression stage 9 writes), and `solidPresent` as the step started.
- Writes: `solidRegime` and the gate `connectedAtStepStart` for the next step, together. This is the step's one classification; both regime rules read it.
- Checks: none.

#### 7b. `SolidEnergy::finishStep()`

Kind: equation.

- Reads: the classification from stage 7a, the gas `T`.
- Writes: `Ts`: the gas `T` where the cell holds trace solid or became empty during this step, and, with `dispersedSolidTemperature gas`, where it holds no connected solid; then `solidH` from `Ts` on the mass that remains.
- Checks: **`abortOnInvalidTs`** after the regime rules, on all cells.

#### 8. `DemCoupling::addTemperatureTerm()`, `finishStep()`

Kind: model (DEM `λ̇`). No-ops unless built with Yade and DEM is active.

- Reads: this step's `Ts`.
- Writes: only `lambdaDot`, which it owns through the registry: the temperature term, then its boundary values once every term is in.
- Checks: none.

### Porosity and bed

#### 9. `PorosityRecovery::updatePorosity()`

Kind: state update.

- Reads: `Ym`, `rho` (from stage 7), and the chemistry's `RRpor` at this step's `Ts`.
- Writes: `porosity` on the internal field, from `1 − porosity = Σᵢ Ymᵢ/ρᵢ` (a fixedValue patch keeps its value); and its own porosity source from `RRpor`, which is reported and never applied.
- Checks: **`guardPorosity()`** aborts if any cell's solid fraction leaves `[0, maxSolidFraction]`.

#### 10. `moveBed()`

Kind: constraint.

- Reads: `Ym`, `porosity`, `Us`, `phiSolid`, and the gradient of last step's `solidPresent`, to find the flip cells (`PorosityRecovery::findFlipCells()`).
- Writes: then `SolidState::refreshSolidPresent()`, and one of:
  - with `bedCollapse` active, `BedCollapse::collapseOnto()` writes `porosity`, `porosityF0`, `rho`, `Ts` and `Ym`, and `solidH` only under `collapseMovesSolidMass`; it refreshes the patch values of `solidPresent`, `Ym` and `Ys`; `Ys` is rederived from `Ym` if anything collapsed;
  - otherwise, with `emptyFlippedCells`, `PorosityRecovery::emptyCells()` writes `Ym`, `Ys`, `solidH`, `Ts` and `porosity` of the flipped cells; the mass is destroyed and booked in `flippedMass`;
  - otherwise, nothing.

  Last, `solidPresent` is refreshed again for the checks.
- Checks: the "solid flip guard" line in the log; the checks follow as stage 11.

<details>
<summary>Which cells flip, and what emptying and collapse do with them</summary>

This is the behaviour the code has today; whether each piece behaves well is still open in [#342](https://github.com/trymarz/porousGasificationFoam/issues/342). Both switches are off by default.

**Which cells flip.** A cell is a candidate when it holds only dispersed or trace solid and either sits inside a region with no edge (the gradient of last step's `solidPresent` is zero) or on an edge the solid moves away from (`Us` points along that gradient). The search runs, and logs its line, even with both switches off. A candidate is kept, not flipped, while solid still flows into it: the net inflow of solid mass through its faces is above `poroProtectSolidInflowFluxTolerance`. The source is `PorosityRecovery::findFlipCells()`.

**Emptying** (`emptyFlippedCells`). Each flipped cell loses all its solid: mass, enthalpy and temperature go to zero and porosity to 1. The mass leaves the model and is counted in `flippedMass`. The source is `PorosityRecovery::emptyCells()`.

**Collapse** (`bedCollapse`, which wins over emptying). From each flipped cell, a column climbs cell by cell in +z (not along `g`) while the cell above holds solid. Each cell takes the solid of the cell above it, and the column's top is emptied, or kept full under `replenish` (fresh fuel from above). With `collapseMovesSolidMass`, the mass and enthalpy move with the porosity, scaled by the cell volumes, and the flipped cell's own mass leaves the model as `collapsedMass`. Without it, the mass is copied down unscaled, the flipped cell's own mass is overwritten without being booked, `solidH` stays put and the top keeps its mass, so porosity and mass disagree until the next step's porosity recovery; the stage 11 consistency check warns about this. Where two columns share cells across a processor boundary, the second reads a stale copy of the neighbour, which can also create mass. The source is `BedCollapse` (`bedCollapse/bedCollapse.H` describes it). No tutorial turns it on; `tetrisCompactionEmptying` tests emptying.

</details>

#### 11. `checkPorosity()`

Kind: diagnostics.

- Reads: `porosity`, `Ym`, `rho`, `solidPresent`.
- Writes: nothing.
- Checks: **`guardPorosity()`** again, after the bed motion; **`SolidDiagnostics::checkConsistency()`** prints the worst cell violating `1 − porosity = Σᵢ Ymᵢ/ρᵢ` and warns past tolerance.

#### 12. `updateSolidState()`

Kind: state update.

- Reads: `porosity`, `Ym`, `rho`, `solidPresent`.
- Writes: the `porosity` patches; if stage 10 rewrote any cell, `solidRegime` and the gate again, from what the motion left (the `Ts` rules are not re-applied); the `solidPresent` and gate patches; `cellOnBedBorder` (`PorosityRecovery::markBedBorderCells()`).
- Checks: none.

### Reports

#### 13. `reportStep()`

Kind: diagnostics.

- Reads: `clippedMass`, `flippedMass`, `collapsedMass`, `chemistrySh`, `Ys`.
- Writes: only the run totals.
- Checks: none; it prints the mass budget (transported solid mass against the booked losses), the range of each derived mass fraction, and `volPyrolysis::info()`.

## Kinds and ownership

volPyrolysis owns the solid fields: `Ym` (solid mass per cell volume, one per specie), `Ys` (mass fractions), `solidH`, `Ts` and `porosity`. "SolidState masks" are `solidPresent`, `solidRegime` and the gate `connectedAtStepStart`, all owned by `SolidState`.

The reads and writes come from the "Field access" list in each module's header; the kinds come from the table in [#239](https://github.com/trymarz/porousGasificationFoam/issues/239):

| Kind | Access |
|---|---|
| Model | reads fields; returns a result or writes only what it owns |
| Equation | writes the field it solves and what derives from it |
| Constraint | a declared writer of solid fields, called explicitly by volPyrolysis |
| State update | recomputes the derived solid state |
| Diagnostics | reads only; reports, warns or aborts |

Four exceptions to these rules are recorded in [#249](https://github.com/trymarz/porousGasificationFoam/pull/249).

<details>
<summary>The four exceptions</summary>

- volPyrolysis refreshes the `Ym` patches before the limiter (stage 5), because the bed motion writes `Ym` after the species stage.
- `BedCollapse` also writes `porosityF0`, `rho` and the `solidPresent` patches.
- `PorosityRecovery` is both a state update (stages 9 and 12) and a constraint (stage 10).
- `SolidEnergy` keeps a writable solid thermo for `correct()`.

</details>

[← Back to the table of contents](README.md)
