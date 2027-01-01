# DEM coupling

PGF can run coupled to YADE, a discrete-element (DEM) code that moves individual bodies. The DEM bodies tell PGF how the solid moves; PGF tells the bodies how their solid changes. The two sides take turns, exchanging data once per PGF time step, or every few steps if the case [asks for it](dem-exchange.md#exchanging-less-often).

## Why couple to a DEM

On the mesh alone, the solid reacts where it is. A gasifier bed burns away from below, and unless the case sets a solid velocity (`0/Us`, or [`columnSolidVelocity`](case-pyrolysis.md#columnsolidvelocity-a-bed-that-follows-the-solid-left)), nothing moves the solid above it down: the bed hangs in place and leaves a gap that does not exist in a real reactor:

![Without a solid velocity, the solid burns away in place and the bed above it hangs](img/fvm-bed-hangs.svg)

A DEM gives the solid a velocity $U_s$. The bed settles as it burns out, and fresh fuel fed at the top follows it down:

![With a solid velocity from the DEM, the bed moves down and the feed keeps it full](img/dem-bed-moves.svg)

## The idea

Mass, porosity and chemistry stay on the mesh; the DEM bodies only move the solid. This is not the usual CFD–DEM picture, where particles set the porosity and the gas drags them.

![The two sides of the coupling: the DEM sends the mesh the solid velocity U_s; the mesh sends each body its shape change λ̇ or ratio r](img/FVM-DEM-coupling.svg)

### What the DEM bodies are

The DEM bodies (YADE `Body` objects) are an *analog*, chosen by the user to move the solid in a physically plausible way. They are not the solid that PGF models: that solid lives on the mesh as the mass per cell `Ym`, and porosity follows from it ($1 - \varepsilon = \sum_k \mathrm{Ym}_k/\rho _{s,k}$). None of their mass, shape or size reaches PGF.

The closer the bodies mimic the real material, the more physical the solid velocity is likely to be, but nothing enforces this. Examples:

- a single pellet spanning several cells: bead-spring chains;
- a gasifier bed: loosely packed spheres, because spheres flow smoothly under compaction, not because the real bed is made of spheres;
- bridging in a bed: rougher grains that clog more easily.

### DEM → PGF: the solid velocity

The body velocities, averaged per cell and smoothed over solid cells without bodies, give $U_s$, which moves the solid mass `Ym` and through it the porosity the gas sees.

Body positions only decide which cell each body belongs to: the body anchors $U_s$ there and gets that cell's $\dot\lambda$ or $r$. Positions enter no PGF equation.

### PGF → DEM: the body length scale λ

The solid changes as it reacts: it shrinks as it burns out, or swells as it heats. That chemistry lives on the mesh, so only PGF knows it. The bodies learn it through one number each, a *length scale* $\lambda$ (`State::lambda_` in YADE, starting at 1).

PGF tells each body how its $\lambda$ changes, in one of two ways:

- In the rate modes (`constant`, `exactDifferential`) it sends a rate $\dot\lambda$, which YADE integrates every DEM step.
- Under `apparentVolume` it sends a factor $r$, which YADE applies to $\lambda$ once per exchange.

What a body does with $\lambda$ is up to the DEM script; YADE only stores and updates it. Two examples:

- in the regression fixtures it stretches the rest length of the [springs between bodies](dem-exchange.md#the-fixtures-spring-model);
- in `shrinkingBedDEM` it scales each sphere's radius.

The bodies move as their shape changes, and that motion comes back to PGF as the solid velocity. This closes the loop.

### Consistency

**One-way, in cycles.** Each side takes the other's latest data as it is, updates its own state and sends its new fields back. PGF does not correct the body velocities, and YADE does not correct $\dot\lambda$ or $r$.

The two descriptions are not tied together beyond this exchange. What each side must promise so that they stay coherent is the [contract](#the-mesh-and-its-scaffold) below; `pgf contract` reports how well a finished run keeps rules 3 and 4.

**Left out on purpose.** The gas puts no drag or torque on the bodies, and $\lambda$ changes nothing else in YADE ([Limitations](#limitations)).

<details>
<summary>Why the gas puts no drag on the bodies</summary>

The first coupler, Foam-Yade's `FoamYade`, is a general CFD–DEM coupling. On every exchange it sent each body a Stokes drag and torque, and PGF built about a dozen fields only to feed it. PGF needs only the body positions and velocities from YADE and sends back only $\dot\lambda$ or $r$, so the minimal coupler dropped the drag ([#271](https://github.com/trymarz/porousGasificationFoam/issues/271), [#273](https://github.com/trymarz/porousGasificationFoam/pull/273)), and coupling v2 kept it out ([#335](https://github.com/trymarz/porousGasificationFoam/pull/335)).

Dropping it changed the physics: the drag had moved the spheres, and so $U_s$. On `MicroTGA-DEM_lambdaDotTemperature`, $U_s$ moved by up to 11.5 % of its maximum, while $\lambda - 1$ moved by at most 3·10⁻⁴ and `T`, $T_s$ and $p$ by 10⁻⁷, relative.

</details>

## The mesh and its scaffold

A coupled case has two representations of one solid, and they are not equals:

- The *mesh* is the model. It holds the solid's mass, species and energy, does all the thermochemistry, and can run on its own.
- The DEM bodies are a *scaffold*. They exist only to give the mesh a solid velocity $U_s$, and they may be as artificial as helps.

What a scaffold adds over a prescribed $U_s$ is the motion that mechanics creates: friction, walls, jamming, bridging, clogging and unclogging, a pellet shrinking or cracking.

### The contract

Five rules hold for any coupled case, whatever the scaffold looks like ([#482](https://github.com/trymarz/porousGasificationFoam/issues/482)).

1. **Volume change and actions, mesh → DEM.** Each body learns how much the material in its cell changes in volume: $\dot\lambda$ in the rate modes, $r$ under `apparentVolume`. What a body does with $\lambda$ is the script's choice. With it comes an action code: *keep*, or *remove* once the cell has stopped being connected for a hold of a few exchanges ([Removing bodies whose solid has failed](#removing-bodies-whose-solid-has-failed)).
2. **Motion, DEM → mesh.** The mesh moves its solid with the bodies' velocity, averaged per cell and smoothed into solid cells with no body.
3. **Coverage.** The scaffold spans the whole mesh solid: no part of it lies beyond the reach of the bodies. A cell needs no body of its own, since the $U_s$ interpolation fills the solid cells between bodies, and one body may span several cells. The scaffold may reach beyond the mesh solid; bodies there are *scenery*: they get the neutral value and do not shrink.
4. **Kinematics.** Inside the mesh solid, the scaffold loses (or gains) volume where and as fast as the mesh does. This is the one physical promise the scaffold makes.
5. **Split of boundary conditions.** Thermochemical boundaries (mass, species and energy in and out) live on the mesh. Mechanical ones (gravity, walls, supports, a grate, a feeder that keeps the scaffold full) live in the DEM.

Rules 1 and 2 are the exchange itself ([DEM exchange](dem-exchange.md)). Rule 5 holds for patches ([Solid boundary conditions](case-fields.md#solid-boundary-conditions)), and [`solidFeed`](case-pyrolysis.md#solidfeed-hold-the-bed-at-a-level) feeds the mesh at a bed surface inside the domain. Rules 3 and 4 are checked after a run by [`pgf contract`](pgf-reference.md#pgf-help-contract).

<details>
<summary>Where rule 3 stands in the code</summary>

Many solid cells hold no body, by design: in `MicroTGA-DEM_lambdaDotApparentVolume` the beads are smaller than the cells, and the interpolation fills the cells between them. What breaks rule 3 is a solid region far from any body, where the smoothed $U_s$ is set only by the background value and no body stands for it.

Scenery half works: a cell above the connected-porosity threshold sends the neutral $\dot\lambda$ or $r$ (`porousGasificationMedia/DEM/lambdaDotModel.C:201-207`, `updateLambdaDot()`). Under `laplaceAnchored`, though, a cell holding a body keeps that body's velocity even when it has no solid; only cells with no body get the background value (`porousGasificationMedia/DEM/interpolationModels/laplaceAnchored/laplaceAnchored.C:254-264`). That moves no mass by itself, but scenery bodies can set $U_s$ on the faces at the bed surface.

</details>

### Why rule 4 matters

Where the scaffold shrinks, its bodies draw together and the bodies above fall into the space. So $U_s$ converges on the burning zone and the bed above descends, and the mesh carries its solid with that $U_s$. Two things can go wrong:

- **The scaffold shrinks too slowly.** The bed above descends too slowly, the burning zone empties faster than it refills, and its porosity rises for no physical reason.
- **The scaffold shrinks too fast.** $U_s$ packs mesh solid into the burning zone faster than the chemistry removes it. Solid piles up until the run stops at the solid-fraction limit.

![Rule 4: a scaffold that shrinks too slowly thins the burning zone; one that shrinks too fast piles solid up in it](img/DEM-contract-kinematics.svg)

`apparentVolume` is built to keep rule 4; the rate modes do not promise it, and there the case author answers for it.

**How it is checked.** [`pgf contract`](pgf-reference.md#pgf-help-contract) compares how much volume each side loses over time, in total and by zone, not the volumes themselves. The mesh's volume is its apparent volume, $\sum_k \mathrm{Ym}_k/\rho _{\mathrm{app},k}$ per cell. The two sides count volume on different scales, so a ratio $\chi_0$ = (body volume) / (mesh apparent volume), measured once at the start over the covered region, converts one to the other:

$$
\Delta V_{\mathrm{bodies}} \approx \chi_0 \, \Delta V_{\mathrm{app,mesh}}
$$

How the bodies share the loss does not matter, only the total in each zone. A cheaper symptom is the mesh's solid fraction in the burning zone: if it climbs, the scaffold is too fast.

<details>
<summary>When <code>pgf contract</code> gives a ratio, and what to expect of it</summary>

[`pgf contract`](pgf-reference.md#pgf-help-contract) divides the two losses, each with its feed added back: bodies refilled into the bed on one side, solid added by [`solidFeed`](case-pyrolysis.md#solidfeed-hold-the-bed-at-a-level) on the other.

The target is 1 only if $\lambda$ follows the apparent volume (`lambdaMode apparentVolume`) and the script sets each radius to $r_0\lambda$. Otherwise the report prints the two losses without a ratio: wood that loses mass at constant size, or $\lambda$ that sets a spring length, would miss 1 without any fault.

For a scaffold one body thick, compared by area, partly burnt bodies give less than 1 (about 0.67 at first), because area goes with the volume to the power 2/3.

Only the ratios of the $\rho_{\mathrm{app}}$ matter to the size model (`apparentVolumeLambdaDot.H:46`), which is why $\chi_0$ is needed at all.

</details>

### Two examples

**A moving-bed gasifier.** The scaffold is loose spheres, kept full at least up to the mesh bed top; spheres above it are scenery. On the mesh, a [`solidFeed`](case-pyrolysis.md#solidfeed-hold-the-bed-at-a-level) layer adds solid of a declared composition and temperature to hold the bed at a level. At the bottom, a grate in the DEM holds the spheres.

A sphere whose material is gone may stay as scenery, as long as rule 4 holds in its zone. The full example is [`rectangleGasifierDEM`](../tutorials/cases/rectangleGasifierDEM/README.md), whose README goes through the five rules. `shrinkingBedDEM` is simpler: no feed, and spheres erased below 0.1 mm radius (`tutorials/cases/shrinkingBedDEM/MPI_lambda.py:94-97`).

**A single pellet.** The scaffold is beads joined by springs whose rest length follows $\lambda$ ([the fixtures' spring model](dem-exchange.md#the-fixtures-spring-model)). As the pellet pyrolyses, $\lambda$ falls, the springs shorten, $U_s$ points inward, and the mesh solid contracts with the pellet instead of only growing more porous. The `MicroTGA-DEM_lambdaDot*` fixtures do this for a block of wood.

### Where the contract stops

- **Solid carried by the gas** (fluidised beds, entrained flow) needs drag on the bodies, which this model leaves out by design.
- **Rules that depend on the material's state** rather than its volume change, such as sintering, are outside this contract. The action code of rule 1 is where such a rule would go; today it carries only *remove*.

### Removing bodies whose solid has failed

A body leaves when its cell drops from connected to dispersed ([Solid regimes](theory-solid.md#solid-regimes)), that is, when the matrix has turned to ash or cracked. The gap it leaves lets the bed above fall, while the dispersed solid stays on the mesh and moves with $U_s$ ([#493](https://github.com/trymarz/porousGasificationFoam/issues/493)).

Where the bottom quenches and char stays connected, the bodies stay put. So the DEM follows the chemistry without knowing it.

A cell that crosses the threshold back and forth would drop bodies at random, so a cell asks for removal only after it has been not connected for `removeAfterExchanges` exchanges in a row ([`constant/lambdaDict`](case-dem.md#constantlambdadict)). The mesh only asks; the script removes the body ([DEM exchange](dem-exchange.md#adding-and-removing-bodies-during-a-run)).

## Body size models

`lambdaMode` in `constant/lambdaDict` chooses what a body's $\lambda$ follows:

| `lambdaMode` | $\lambda$ follows | Use |
|---|---|---|
| `constant` (default) | a fixed rate $\dot\lambda$ = `lambdaValue` | testing, or a prescribed swelling or shrinking |
| `exactDifferential` | the solid's temperature and composition, through $\dot\lambda = \frac{\partial\lambda}{\partial T_s}\frac{dT_s}{dt} + \sum_k \frac{\partial\lambda}{\partial \mathrm{Ym}_k} R_k$ | a closed-form law for how size depends on thermal expansion and mass change |
| `apparentVolume` | the apparent volume of the solid in the body's cell | bodies that shrink or swell with what the chemistry leaves |

Where the solid is not connected, the bodies keep their size: $\dot\lambda$ is 0 in the rate modes, and $r$ is 1 under `apparentVolume` ([DEM exchange](dem-exchange.md#one-exchange-step-by-step), step 3).

Each model states its formula in its own source, below `porousGasificationMedia/DEM/lambdaDotModels/`:

- `constantLambdaDot/constantLambdaDot.C:55`
- `exactDifferentialLambdaDot/exactDifferentialLambdaDot.H:35`
- `apparentVolumeLambdaDot/apparentVolumeLambdaDot.H:35`

<details>
<summary>Why λ and porosity both take the full chemistry rate</summary>

Porosity is fixed by the solid mass: $1 - \varepsilon = \sum_k \mathrm{Ym}_k/\rho _{s,k}$, so a burnt kilogram moves it by exactly that kilogram. How much the same kilogram changes a body's size is a separate property of the material, and it may differ in size and even in sign. So neither takes a share of the rate; under `exactDifferential`, $\lambda$ gets its own coefficient, `dlambdaOverDYmi` ([#43](https://github.com/trymarz/porousGasificationFoam/pull/43)).

One picture: split a cell into a 10 × 10 grid of solid or gas squares. Porosity counts the gas squares, and $\lambda$ measures the box around the solid ones, which depends on where they sit, not on how many there are.

</details>

### `apparentVolume`

A body is meant to grow or shrink with the solid it stands for. As the chemistry converts one solid specie into another, or into gas, the envelope volume of the solid in a cell changes, and so does each body in it.

One kilogram of solid species $k$ fills $1/\rho_{\mathrm{app},k}$ of envelope volume, pores included (`rhoApparent` in `solidThermophysicalProperties`). Before this step's reactions the solid in a cell takes up $V_{\mathrm{old}}$; the reactions change it by $\Delta V_{\mathrm{chem}}$:

$$
V_{\mathrm{old}} = \sum_k \frac{\mathrm{Ym}_k}{\rho_{\mathrm{app},k}}, \qquad \Delta V_{\mathrm{chem}} = \Delta t \sum_k \frac{R_k}{\rho_{\mathrm{app},k}}
$$

A body's volume scales with $\lambda^3$, so $\lambda$ scales with the cube root of the volume ratio:

$$
r = \sqrt[3]{1 + \Delta V_{\mathrm{chem}}/V_{\mathrm{old}}}, \qquad \lambda \leftarrow r\,\lambda
$$

Only chemistry changes the size: solid transport moves bodies without resizing them. Every body in a cell gets the same $r$. Two guards keep $r$ finite: it is 1 in a cell with almost no solid, and the volume ratio is floored at full burnout (`minSolidVolume`, `minVolumeRatio` in [`constant/lambdaDict`](case-dem.md#constantlambdadict)).

## Limitations

- **The YADE radius, mass and inertia do not follow $\lambda$** ([#206](https://github.com/trymarz/porousGasificationFoam/issues/206)), and $\lambda$ enters no PGF equation. PGF reads it back only as the output field `lambda`.
- **One value per cell.** Every body in a cell gets the cell's $\dot\lambda$ or $r$, whatever its own composition. Where reacting and inert solid share a cell, all its bodies shrink together and stop when the reacting solid is gone, so none vanishes. In `shrinkingBedDEM` the spheres level off at about half their radius for this reason.
- **Units of $\lambda$.** `lambda` and `lambdaDEM` are declared in m, and `lambdaDot` in m/s. Under `apparentVolume`, `lambdaDot` holds $r$ and has no unit. In the fixtures' spring model $\lambda$ starts at 1 and multiplies a rest length, so it acts as a stretch ratio.

How the data passes between the two codes at each exchange: [DEM exchange](dem-exchange.md). The `lambdaDict` keys: [DEM case files → `constant/lambdaDict`](case-dem.md#constantlambdadict).

[← Back to the table of contents](README.md)
