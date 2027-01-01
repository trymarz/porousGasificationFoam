# Solid step

In each time step the solver updates the solid once: its reactions, its motion, its temperature and the porosity it leaves. This page follows that update stage by stage, in the order the code runs it. Read it to find which stage changes a field, or which one stopped your run.

The physics behind the stages is in [The solid](theory-solid.md). The whole update is step 4 of the [per-time-step flow](code-map.md#per-time-step-flow). In the code it is `volPyrolysis::evolveRegion()`, in `porousGasificationMedia/pyrolysisModels/pyrolysisModel/volPyrolysis/volPyrolysis.C`; each module lives in a subdirectory next to that file.

## Overview

```mermaid
flowchart LR
  A["1–4 Rates and exchange<br>chemistry, heat with gas"] --> B["5 Solid flux<br>limiter"] --> C["6–8 Species, then energy<br>Ym, T_s, regimes"] --> D["9–12 Porosity and bed<br>ε, bed motion, feed"] --> E["13 Report<br>mass budget"]
```

1. **Rates and exchange** (stages 1–4). From the state at the start of the step, the chemistry computes its reaction rates, and the solid and gas exchange heat.
2. **Solid flux** (stages 4a–5). The flux is limited so that no cell gives more solid than it holds or takes more than it has room for.
3. **Species, then energy** (stages 6–8). The solid masses are solved first, then the solid temperature. The cells are sorted into solid regimes, and the DEM coupling gets its temperature term.
4. **Porosity and bed** (stages 9–12). The porosity follows from the new solid mass. Flipped cells may be emptied (`emptyFlippedCells`), a feed layer may be topped up (`solidFeed`), and the result is checked.
5. **Report** (stage 13). The log gets the mass budget of the step.

Each stage reads what the stages above it left, so the order sets the results.

## How to read a stage

Each stage below says what it is for, then lists:

- **Reads** and **Writes**: the fields it uses and changes, from the "Field access" list in each module's header.
- **Checks**: what can stop the run or warn. No such line means the stage checks nothing. `failOnInvalidSolidState off` turns off the aborts on an impossible mass, temperature or porosity (it is on by default; `volPyrolysis/solidDiagnostics/solidDiagnostics.C`). The boundary check of stage 5 (set by `solidBoundaryPolicy`), the packing check `guardPacking()` and the `Ts` convergence check of stage 10a do not follow this switch.

The fields that appear most often:

| Field | Meaning |
|---|---|
| `Ym` | solid mass per cell volume, one field per specie |
| `Ys` | solid mass fractions |
| `Ts`, `solidH` | solid temperature and enthalpy |
| `porosity` | gas volume fraction |
| `Us`, `phiSolid` | solid velocity, and the limited solid flux through the faces |
| `RRs`, `RRg`, `RRpor` | the chemistry's sources of solid mass, gas mass and porosity |
| `solidPresent`, `solidRegime` | masks: where there is solid, and which regime it is in |
| `connectedAtStepStart` | the *gate*: where solid was connected when the step started |

volPyrolysis owns `Ym`, `Ys`, `solidH`, `Ts` and `porosity`. `SolidState` owns the two masks and the gate, together called the *SolidState masks*. A stage's *kind* says what it may write; [kinds of stages](#kinds-of-stages) lists them.

## The stages

### Rates and exchange, from the step-start state

#### 1. Mark the cells that react

*Code:* `markReactingCells()`. *Kind:* volPyrolysis, setting up the chemistry model.

Only cells that are active and were connected at the start of the step may react. This way the solid energy equation books every reaction heat.

- **Reads:** the gate `connectedAtStepStart`.
- **Writes:** the chemistry's per-cell reacting flag.

#### 2. Update the transfer coefficients

*Code:* `updateTransferCoefficients()`. *Kind:* model (`GasSolidHeatExchange`, specie transfer).

This stage computes how fast heat and reacting gas pass between gas and solid.

- **Reads:** `Ts`, `rho`, `porosity`, `porosityF0` and the gas thermo, for the heat transfer. The specie transfer model (`ST()`) does not list what it reads.
- **Writes:** the heat transfer coefficient (owned by `GasSolidHeatExchange`, skipped under `frozenTemperature`) and volPyrolysis's `specieTransferCoeff`.

#### 3. Solve the solid chemistry

*Code:* `solveChemistry()`. *Kind:* model (solid chemistry).

The chemistry computes how much of each solid and gas specie the reactions make or use in this step, and their heat.

- **Reads:** the chemistry model's own inputs; its header does not list them.
- **Writes:** the chemistry's sources `RRs` and `RRg`, and volPyrolysis's `chemistrySh` (reaction heat) and chemistry time step. `RRpor` is not stored: the chemistry computes it from `RRs` whenever a stage asks for it.

#### 4. Exchange heat with the gas

*Code:* `exchangeHeatWithGas()`. *Kind:* model (`GasSolidHeatExchange`).

This stage computes the heat that passes between solid and gas: by convection, and with the gas that the reactions make or use. It reads the same per-species sources `Srho_i` as `rhoEqn.H` and `YEqn.H`, so the energy crosses with exactly the mass that crosses.

- **Reads:** `Ts`, `rho`, `porosity`, `porosityF0`, the gas `T` and `hs_i`, the gate, and this step's `Srho_i`.
- **Writes:** only what it owns: `gasProductEnthalpyAtTs`, `gasReactantEnthalpyAtTg`, `heatUpGasReactantsToTs`, and the gas–solid heat transfer (unless in `frozenTemperature` or inactive).

### Solid flux

Before these two stages, `SolidSpeciesTransport::massAfterChemistry()` builds `Ym*_i = Ym_i + Δt·RRs_i`, the mass the faces carry in stages 5 and 6. Chemistry acts first, so a specie it uses up has no outflow and cannot hold the rest of its cell ([#505](https://github.com/trymarz/porousGasificationFoam/issues/505)). The run aborts where chemistry alone takes more of a specie than the cell holds.

#### 4a. Set the velocity of a sinking bed

*Code:* `ColumnSolidVelocity::update()`. *Kind:* model.

The bed sinks as its solid is used up, so `Us` follows from what this step's chemistry removes. The stage does nothing unless `pyrolysisCoeffs` has a [`columnSolidVelocity`](case-pyrolysis.md#columnsolidvelocity-a-bed-that-follows-the-solid-left) subdictionary.

- **Reads:** `Ym`, and the `solidRegimes` cap, of which it packs cells to the fraction `packingTargetFractionOfCap`. With `limitApparentVolume on`, that means `maxApparentVolumeFraction`, this step's `RRs` and each specie's `1/rhoApparent`; with `off`, `maxSkeletalVolumeFraction`, `rho`, `Ts` and the chemistry's `RRpor`.
- **Writes:** `Us`, and the face flux stage 5 starts from instead of the one from `Us`.
- **Checks:** none per step; the column layout is checked at start-up.

#### 5. Limit the solid flux

*Code:* `limitSolidFlux()`. *Kind:* model (`SolidFluxLimiter`).

The limiter settles how much solid each face may carry, before any solid moves. It judges each cell on its net budget, where solid crossing back counts in the cell's favour:

- out − in ≤ what the cell holds, per specie;
- in − out ≤ the room the cell has.

Each sweep shrinks only the faces of cells that fail. Cells that still fail after the sweeps take a stricter bound once, without that credit: out ≤ held, in ≤ room. The log reports them as `cells on the uncredited fallback = N` ([#509](https://github.com/trymarz/porousGasificationFoam/issues/509)). Source: `SolidFluxLimiter::uncreditedFallback`, `volPyrolysis/solidFluxLimiter/solidFluxLimiter.C`.

- **Reads:** `Us`, `Ym` (cell values, for the room), `Ym*`, `rho`, `Ts`, the chemistry's `RRpor`, the SolidState thresholds.
- **Writes:** `phiSolid`, which volPyrolysis stores from the flux `limit()` returns. Before that, when limiting is on, volPyrolysis refreshes the `Ym` patches, since the bed motion and `updateSolidState()` of the last step changed what they depend on.
- **Checks:** `SolidDiagnostics::checkSolidCrossing()` on the limited flux, right after; see below.

**Solid crossing a boundary.** The check applies `solidBoundaryPolicy` (by default `error`: the run stops) in three cases ([case fields → solid boundary conditions](case-fields.md#solid-boundary-conditions)):

- solid enters an inheriting patch;
- solid enters declaring faces whose `Yi` sum to zero;
- solid crosses a wall-type patch.

Solid crossing a `mapped` patch stops the run whatever the policy: the limiter sees no cell behind it.

### Species, then energy

#### 6. Solve the solid species

*Code:* `SolidSpeciesTransport::solve()`. *Kind:* equation.

This stage moves each solid specie with the limited flux and adds what the chemistry made or used.

- **Reads:** `phiSolid`, the chemistry's `RRs`, and `Ym*` on the faces; `Us` and `porosity` only for the abort report.
- **Writes:** `Ym` (solved, clipped, then its patches corrected), `Ys` from `Ym`, and the per-specie mass fluxes `phiYm` of `Ym*` for the energy step. Through `DemCoupling` it resets `lambdaDot` and adds the chemistry term, with `Ym_i` taken before it is solved.
- **Checks**, per specie after its solve: `checkSpecieMass()` aborts on an impossible `Ym_i`. Any negative mass left is then clipped to 0 and booked in `clippedMass`.

#### 7. Solve the solid energy

*Code:* `SolidEnergy::solve(phiYm)`. *Kind:* equation.

This stage solves the enthalpy balance for the solid temperature, on the mass stage 6 left and with the fluxes that moved it.

- **Reads:** `Ym`, `rho`, `K`, the `phiYm` from stage 6, the radiation, reaction and exchange sources, the gas `T`, the SolidState masks and gate; `Us` and `porosity` only for the abort report.
- **Writes:** `Ts` (the unknown), the solid thermo through `solidThermo.correct()` (which sets the `rho` read by stages 7a and 9), and its own `radiationSh`. Under `frozenTemperature` it sets only `radiationSh`, and stage 7b does nothing.
- **Checks:** `abortOnInvalidTs` after the enthalpy balance, on cells holding more than trace mass.

<details>
<summary>How stage 7 discretises storage, advection and conduction</summary>

Discretisation ([theory](theory-solid.md#solid-energy)):

- Storage: with Euler the two storage terms are `(ρc_p* T_s − H⁰)/Δt`, i.e. `∂H/∂t − Σₖ R_k c_p,k T_s`. The first follows the case's `ddtSchemes`; the second is zero unless transport changed the mass.
- Advection: explicit, upwind on each specie's own mass flux `phiYm` (`advectiveEnthalpyFlux`).
- Conduction: implicit, cut at the bed border (`conductionWithinSolid`): coefficients are zeroed on every internal, processor and cyclic face where the interpolated `solidPresent` lies strictly between 0 and 1. No non-orthogonal correction.

</details>

#### 7a. Sort the cells into regimes

*Code:* `classifyPostStep()`. *Kind:* state update (`SolidState::classify()`).

This is the step's one classification of the cells by how much solid they hold. Both temperature rules of stage 7b read it.

- **Reads:** `Ym`, `rho` from stage 7, the porosity they give (the expression stage 9 writes), and `solidPresent` as the step started.
- **Writes:** `solidRegime`, and the gate `connectedAtStepStart` for the next step, together.

#### 7b. Set the temperature where little solid is left

*Code:* `SolidEnergy::finishStep()`. *Kind:* equation.

A cell with almost no solid takes the gas temperature instead of the solved one. That holds where the cell has only trace solid or became empty during this step, and, with `dispersedSolidTemperature gas`, where it holds no connected solid.

- **Reads:** the classification from stage 7a, the gas `T`.
- **Writes:** `Ts` in those cells, then `solidH` from `Ts` on the mass that remains.
- **Checks:** `abortOnInvalidTs` after the regime rules, on all cells.

#### 8. Add the DEM temperature term

*Code:* `DemCoupling::addTemperatureTerm()`, `finishStep()`. *Kind:* model (DEM `λ̇`).

The size change sent to the DEM bodies gets its part from this step's change of `Ts`. Both functions do nothing unless PGF is built with YADE and DEM is active.

- **Reads:** this step's `Ts`.
- **Writes:** only `lambdaDot`, which it owns through the registry: the temperature term, then its boundary values once every term is in.

### Porosity and bed

#### 9. Get the porosity from the solid mass

*Code:* `PorosityRecovery::updatePorosity()`. *Kind:* state update.

The porosity is not solved for: it is what the solid leaves free, `1 − porosity = Σᵢ Ymᵢ/ρᵢ`.

- **Reads:** `Ym`, `rho` (from stage 7), and the chemistry's `RRpor` at this step's `Ts`.
- **Writes:** `porosity` on the internal field (a fixedValue patch keeps its value), and its own porosity source from `RRpor`, which is reported and never applied.
- **Checks:** `guardPorosity()` aborts if any cell's solid fraction leaves `[0, maxSkeletalVolumeFraction]`. With `limitApparentVolume` on, `SolidPacking::guardPacking()` aborts if `alphaApparent = Σᵢ Ymᵢ/rhoApparentᵢ` is above `maxApparentVolumeFraction`; it runs again in stage 11.

#### 10. Empty the flipped cells

*Code:* `moveBed()`. *Kind:* constraint.

The stage looks for *flip cells*: cells left with only dispersed or trace solid, as the box below defines them. With `emptyFlippedCells` on, it takes that solid out of the model; otherwise the cells are only counted in the log.

- **Reads:** `Ym`, `porosity`, `Us`, `phiSolid`, and the gradient of last step's `solidPresent`.
- **Writes:** `solidPresent`, refreshed after the search and again at the end, for the checks. With `emptyFlippedCells` also `Ym`, `Ys`, `solidH`, `Ts` and `porosity` of the flipped cells; the destroyed mass is booked in `flippedMass`.
- **Checks:** the "solid flip guard" line in the log; the others follow in stage 11.

<details>
<summary>Which cells flip, and what emptying does with them</summary>

This is the behaviour the code has today; whether each piece behaves well is still open in [#342](https://github.com/trymarz/porousGasificationFoam/issues/342). `emptyFlippedCells` is off by default.

**Which cells flip.** A cell is a candidate when it holds only dispersed or trace solid and either sits inside a region with no edge (the gradient of last step's `solidPresent` is zero) or on an edge the solid moves away from (`Us` points along that gradient). The search runs, and logs its line, even with `emptyFlippedCells` off. A candidate is kept, not flipped, while solid still flows into it: the net inflow of solid mass through its faces is above `poroProtectSolidInflowFluxTolerance`. The source is `PorosityRecovery::findFlipCells()`.

**Emptying** (`emptyFlippedCells`). Each flipped cell loses all its solid: mass, enthalpy and temperature go to zero and porosity to 1. The mass leaves the model and is counted in `flippedMass`. The source is `PorosityRecovery::emptyCells()`.

**Bed collapse** is gone: `BedCollapse`, which moved the solid above a flipped cell down into it, was removed in [#407](https://github.com/trymarz/porousGasificationFoam/issues/407), which lists why. Its code is at the git tag [`archive/bed-collapse`](https://github.com/trymarz/porousGasificationFoam/tree/archive/bed-collapse).

</details>

#### 10a. Top up the feed layer

*Code:* `SolidFeed::feed()`. *Kind:* constraint.

Fresh solid is added to each cell of the feed layer whose solid fraction is below the feed's, up to the feed's solid fraction or the apparent cap, whichever comes first. The stage does nothing unless `pyrolysisCoeffs` has a [`solidFeed`](case-pyrolysis.md#solidfeed-hold-the-bed-at-a-level) subdictionary.

- **Reads:** `porosity` from stage 9 or 10, `Ym`, `maxApparentVolumeFraction` (when `limitApparentVolume` is on), the solid thermo.
- **Writes**, in the cells it feeds: `Ym`, `solidH` (plus the fed enthalpy) and `Ts` (from the new enthalpy); then `Ys`, the solid thermo (`correct()`) and `porosity`. It books the fed mass and enthalpy.
- **Checks:** `firstInvalidPorosity()` on the porosity it wrote; a `Ts` that does not converge stops the run.

#### 11. Check the porosity again

*Code:* `checkPorosity()`. *Kind:* diagnostics.

Stages 10 and 10a may have changed cells, so the result is checked once more.

- **Reads:** `porosity`, `Ym`, `rho`, `solidPresent`.
- **Checks:** `guardPorosity()` and `guardPacking()` again, as in stage 9. `SolidDiagnostics::checkConsistency()` prints the worst cell violating `1 − porosity = Σᵢ Ymᵢ/ρᵢ` and warns past tolerance.

#### 12. Update the masks for the next step

*Code:* `updateSolidState()`. *Kind:* state update.

The last update brings the patches, the masks and the bed border in line with the final solid.

- **Reads:** `porosity`, `Ym`, `rho`, `solidPresent`.
- **Writes:** the `porosity` patches, the `solidPresent` and gate patches, and `cellOnBedBorder` (`PorosityRecovery::markBedBorderCells()`). If stage 10 or 10a rewrote any cell, also `solidRegime` and the gate, from what the motion left; the `Ts` rules are not applied again.

### Report

#### 13. Report the mass budget

*Code:* `reportStep()`. *Kind:* diagnostics.

The log gets the transported solid mass against the booked losses, the range of each derived mass fraction, and `volPyrolysis::info()`.

- **Reads:** `clippedMass`, `flippedMass`, the fed mass, `chemistrySh`, `Ys`.
- **Writes:** only the run totals.

## Kinds of stages

The kind of a stage says which fields it may write. The kinds come from the table in [#239](https://github.com/trymarz/porousGasificationFoam/issues/239):

| Kind | Access |
|---|---|
| Model | reads fields; returns a result or writes only what it owns |
| Equation | writes the field it solves and what derives from it |
| Constraint | a declared writer of solid fields, called explicitly by volPyrolysis |
| State update | recomputes the derived solid state |
| Diagnostics | reads only; reports, warns or aborts |

Three exceptions to these rules remain of the four recorded in [#249](https://github.com/trymarz/porousGasificationFoam/pull/249); the fourth, `BedCollapse`, was removed in [#407](https://github.com/trymarz/porousGasificationFoam/issues/407).

<details>
<summary>The three exceptions</summary>

- volPyrolysis refreshes the `Ym` patches before the limiter (stage 5), because the bed motion writes `Ym` after the species stage.
- `PorosityRecovery` is both a state update (stages 9 and 12) and a constraint (stage 10).
- `SolidEnergy` keeps a writable solid thermo for `correct()`.

</details>

[← Back to the table of contents](README.md)
