# DEM coupling

PGF can run coupled to YADE, a discrete-element (DEM) code that moves individual bodies. The DEM bodies tell PGF how the solid moves; PGF tells the bodies how their solid changes. The two sides take turns, exchanging data once per PGF time step.

## The idea

Mass, porosity and chemistry stay on the mesh; the DEM bodies only move the solid. This is not the usual CFD–DEM picture, where particles set the porosity and the gas drags them.

![FVM–DEM coupling scheme](img/FVM-DEM-coupling.svg)

### What the DEM bodies are

The DEM bodies (YADE `Body` objects) are an *analog*, chosen by the user to move the solid in a physically plausible way. They are not the solid that PGF models: that solid lives on the mesh as the mass per cell `Ym`, and porosity follows from it (`1 − ε = Σ Ym/ρ`). None of their mass, shape or size reaches PGF.

The closer the bodies mimic the real material, the more physical the solid velocity is likely to be, but nothing enforces this. Examples:

- a single pellet spanning several cells: bead-spring chains;
- a gasifier bed: loosely packed spheres, because spheres flow smoothly under compaction, not because the real bed is made of spheres;
- bridging in a bed: rougher grains that clog more easily.

### DEM → PGF: the solid velocity

The body velocities, averaged per cell and smoothed over solid cells without bodies, give `U_s`, which moves the solid mass `Ym` and through it the porosity the gas sees.

Body positions only decide which cell each body belongs to: the body anchors `U_s` there and gets that cell's λ̇ or `r`. Positions enter no PGF equation.

### PGF → DEM: the body length scale λ

The solid changes as it reacts: it shrinks as it burns out, or swells as it heats. That chemistry lives on the mesh, so only PGF knows it. The bodies learn it through one number each, a *length scale* λ (`State::lambda_` in YADE, starting at 1).

PGF tells each body how its λ changes, in one of two ways:

- In the rate modes (`constant`, `exactDifferential`) it sends a rate λ̇, which YADE integrates every DEM step.
- Under `apparentVolume` it sends a factor `r`, which YADE applies to λ once per exchange.

What a body does with λ is up to the DEM script; YADE only stores and updates it. In the regression fixtures the spring model stretches its rest length by it ([DEM exchange](dem-exchange.md#the-fixtures-spring-model)), and in `shrinkingBedDEM` it scales each sphere's radius. The resulting shape change drives the bodies' motion, which comes back to PGF as `UsDEM` for the advection step of the solid transport equation.

### Consistency

**One-way, in cycles.** Each side takes the other's latest data as it is, updates its own state and sends its new fields back. PGF does not correct the body velocities, and YADE does not correct λ̇ or `r`.

The two descriptions are not tied together beyond this exchange, so their coherence is hoped for, not enforced.

**Left out on purpose.** The gas puts no drag or torque on the bodies, and λ changes nothing else in YADE ([Limitations](#limitations)).

<details>
<summary>Why the gas puts no drag on the bodies</summary>

The first coupler, Foam-Yade's `FoamYade`, is a general CFD–DEM coupling. On every exchange it sent each body a Stokes drag and torque, and PGF built about a dozen fields only to feed it. PGF needs only the body positions and velocities from YADE and sends back only λ̇ or `r`, so the minimal coupler dropped the drag ([#271](https://github.com/trymarz/porousGasificationFoam/issues/271), [#273](https://github.com/trymarz/porousGasificationFoam/pull/273)), and coupling v2 kept it out ([#335](https://github.com/trymarz/porousGasificationFoam/pull/335)).

Dropping it changed the physics: the drag had moved the spheres, and so `U_s`. On `MicroTGA-DEM_lambdaDotTemperature`, `U_s` moved by up to 11.5 % of its maximum, while λ − 1 moved by at most 3·10⁻⁴ and `T`, `T_s` and `p` by 10⁻⁷, relative.

</details>

## Body size models

`lambdaMode` in `constant/lambdaDict` chooses what a body's λ follows:

| `lambdaMode` | λ follows | Use |
|---|---|---|
| `constant` (default) | a fixed rate `λ̇ = lambdaValue` | testing, or a prescribed swelling or shrinking |
| `exactDifferential` | `T_s` and the solid composition, through `λ̇ = (∂λ/∂Tₛ) dTₛ/dt + Σᵢ (∂λ/∂Ymᵢ) Rᵢ` | a closed-form law for how size depends on thermal expansion and mass change |
| `apparentVolume` | the apparent volume of the solid in the body's cell | bodies that shrink or swell with what the chemistry leaves |

Each model states its formula in its own source, below `porousGasificationMedia/DEM/lambdaDotModels/`: `constantLambdaDot/constantLambdaDot.C:55`, `exactDifferentialLambdaDot/exactDifferentialLambdaDot.H:35` and `apparentVolumeLambdaDot/apparentVolumeLambdaDot.H:35`. In the rate modes λ̇ is 0 where the solid is not connected; under `apparentVolume`, `r` is 1 there ([DEM exchange](dem-exchange.md#one-exchange-step-by-step), step 3).

<details>
<summary>Why λ and porosity both take the full chemistry rate</summary>

Porosity is fixed by the solid mass: `1 − ε = Σ Ym/ρ`, so a burnt kilogram moves it by exactly that kilogram. How much the same kilogram changes a body's size is a separate property of the material, and it may differ in size and even in sign. So neither takes a share of the rate; under `exactDifferential`, λ gets its own coefficient, `dlambdaOverDYmi` ([#43](https://github.com/trymarz/porousGasificationFoam/pull/43)).

One picture: split a cell into a 10 × 10 grid of solid or gas squares. Porosity counts the gas squares, and λ measures the box around the solid ones, which depends on where they sit, not on how many there are.

</details>

### `apparentVolume`

A body is meant to grow or shrink with the solid it stands for. As the chemistry converts one solid specie into another, or into gas, the envelope volume of the solid in a cell changes, and so does each body in it.

One kilogram of solid specie `k` fills `1/ρ_app,k` of envelope volume, pores included (`rhoApparent` in `solidThermophysicalProperties`). Before this step's reactions the solid in a cell takes up `V_old`; the reactions change it by `ΔV_chem`:

$$
V_{\mathrm{old}} = \sum_k \frac{\mathrm{Ym}_k}{\rho_{\mathrm{app},k}}, \qquad \Delta V_{\mathrm{chem}} = \Delta t \sum_k \frac{R_k}{\rho_{\mathrm{app},k}}
$$

A body's volume scales with `λ³`, so λ scales with the cube root of the volume ratio:

$$
r = \sqrt[3]{1 + \Delta V_{\mathrm{chem}}/V_{\mathrm{old}}}, \qquad \lambda \leftarrow r\,\lambda
$$

Only chemistry changes the size: solid transport moves bodies without resizing them. Every body in a cell gets the same `r`. Two guards keep `r` finite: it is 1 in a cell with almost no solid, and the volume ratio is floored at full burnout (`minSolidVolume`, `minVolumeRatio` in [`constant/lambdaDict`](case-dem.md#constantlambdadict)).

## Limitations

- **The YADE radius, mass and inertia do not follow λ** ([#206](https://github.com/trymarz/porousGasificationFoam/issues/206)), and λ enters no PGF equation. PGF reads it back only as the output field `lambda`.
- **One value per cell.** Every body in a cell gets the cell's `λ̇` or `r`, whatever its own composition. Where reacting and inert solid share a cell, all its bodies shrink together and stop when the reacting solid is gone, so none vanishes. In `shrinkingBedDEM` the spheres level off at about half their radius for this reason.
- **Units of λ.** `lambda` and `lambdaDEM` are declared in m, and `lambdaDot` in m/s. Under `apparentVolume`, `lambdaDot` holds `r` and has no unit. In the fixtures' spring model λ starts at 1 and multiplies a rest length, so it acts as a stretch ratio.

How the data passes between the two codes in each time step: [DEM exchange](dem-exchange.md). The `lambdaDict` keys: [DEM case files → `constant/lambdaDict`](case-dem.md#constantlambdadict).

[← Back to the table of contents](README.md)
