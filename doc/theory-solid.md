# The solid

This page explains how the solid moves, reacts, heats and leaves, and what the solver does where little of it is left. It is part of the [theory](theory.md): the [notation](theory.md#notation) and the colour of each kind of term are there.

In each time step the solver sets the solid's motion, converts and moves its mass, solves its energy, and derives the porosity from the mass that remains. The [solid step](solid-step.md) gives the exact stages.

## Solid motion

No equation solves for the solid velocity $U_s$. It comes from one of three places:

- the field `0/Us`, fixed in time;
- [`columnSolidVelocity`](case-pyrolysis.md#columnsolidvelocity-a-bed-that-follows-the-solid-left), which lets a bed sink as the solid below it is used up;
- [DEM](theory-DEM.md#the-idea), whose body velocities are averaged per cell (`UsDEM`) and interpolated over the solid (`interpolationMode` in `constant/lambdaDict`).

The solid does not always move at the full $U_s$. It moves with the *limited* volume flux through each face,

$$
\varphi_s = L_f\,(U_s\cdot S_f), \qquad 0 \le L_f \le 1
$$

where $S_f$ is the face area vector. The solid flux limiter chooses $L_f$ so that no cell gives more solid than it holds or takes more than it has room for, on its net budget of inflow and outflow. This keeps the solid mass non-negative.

*Source:* `volPyrolysis/solidFluxLimiter/solidFluxLimiter.H:27`; [solid step, stage 5](solid-step.md#5-limit-the-solid-flux).

### When a cell is full

Two caps say how much solid a cell has room for. With both on, the tighter one binds.

| Cap | What it counts | When it acts |
|---|---|---|
| `maxSkeletalVolumeFraction` | the solid without its pores, $\alpha = 1 - \varepsilon$ | always |
| `maxApparentVolumeFraction` | the particles, pores included, $\alpha_{\mathrm{app}}$ | with `limitApparentVolume on` |

The *apparent volume fraction* measures how closely the particles are packed:

$$
\alpha_{\mathrm{app}} = \sum_k \frac{\mathrm{Ym}_k}{\rho_{\mathrm{app},k}}
$$

As wood turns to char its particles shrink, $\alpha_{\mathrm{app}}$ falls, the cell makes room, and more solid flows in.

**Use `on` for wood and other porous fuels.** Char keeps much of its particle size as it loses mass. With `off`, its cell looks emptier than it is and takes in more solid than would fit.

Every case whose solid moves must set `limitApparentVolume`. With it `on`, the case also needs `maxApparentVolumeFraction` and a `rhoApparent` for every solid species, and a case that starts above the cap stops at start-up.

The cap is a transport rule for the solid on the mesh. It holds the same with DEM, whose bodies only supply $U_s$; $\alpha_{\mathrm{app}}$ is also the measure by which `lambdaMode apparentVolume` [resizes those bodies](theory-DEM.md#apparentvolume).

*Source:* `volPyrolysis/solidPacking/solidPacking.H:28` ([#520](https://github.com/trymarz/porousGasificationFoam/issues/520)).

## Solid species

$\mathrm{Ym}_k$ is the mass of solid species $k$ per m³ of cell. It changes through the solid reactions ($R_k$) and, when the solid moves, through the solid flux $\varphi_s$:

$$
{\color{blue}\frac{\partial\,\mathrm{Ym}_k}{\partial t}} + {\color{orange}\nabla\cdot(\varphi_s\,\mathrm{Ym}_k)} = {\color{red}R_k}
$$

Within a step the reactions act first, and the solid flux carries the mass they leave, $\mathrm{Ym}_k + \Delta t\,R_k$. So a species that the reactions use up moves nothing, and cannot hold back the rest of its cell in the limiter ([#505](https://github.com/trymarz/porousGasificationFoam/issues/505)).

*Source:* `volPyrolysis/solidSpeciesTransport/solidSpeciesTransport.H:30`; paper Eq. 3a, which has no advection term.

## Porosity

Porosity is not transported. Each step it is derived from the solid mass in the cell, so both chemistry and solid motion change it:

$$
1-\varepsilon = \sum_k \frac{\mathrm{Ym}_k}{\rho_{s,k}}
$$

How nearly empty cells are handled: [solid step](solid-step.md), stages 9–10.

*Source:* `volPyrolysis/porosityRecovery/porosityRecovery.H:31`.

<details>
<summary>Why porosity is derived and not transported</summary>

Porosity used to have its own transport equation beside the solid mass. A nonlinear limiter such as SuperBee moves a sharp front in one field differently from the same front in another, so at the edge of a moving bed the two drifted apart. A cell could report pure gas while still holding solid, and $T_s = H/(\rho c_p)$ then blew up. No check of a single field caught it, since neither was out of range on its own.

Deriving $\varepsilon$ from the mass makes the contradiction impossible, and the two-sided flux limiter keeps the mass itself within bounds ([#53](https://github.com/trymarz/porousGasificationFoam/issues/53)).

</details>

## Solid energy

The solid's energy is its enthalpy $H$ per volume of cell, which counts all the solid species the cell holds:

$$
H = \sum_k \mathrm{Ym}_k\,c_{p,k}\,T_s
$$

It is stored, moves with the solid, is conducted through it, and gains or loses heat by the reactions, the gas and radiation:

$$
\begin{aligned}
&{\color{blue}\frac{\partial H}{\partial t}} + {\color{orange}\nabla\cdot\Bigl(\sum_k \varphi_{\mathrm{Ym},k}\,c_{p,k}T_s\Bigr)} - {\color{green}\nabla\cdot\bigl((1-\varepsilon)K_s A\,\nabla T_s\bigr)} \\
&\quad = {\color{purple}S_{\mathrm{chem}}} {\color{red}\;-\;Q_{\mathrm{conv}} - Q_{\mathrm{reac},s} + S_{\mathrm{rad},s}}
\end{aligned}
$$

- $\varphi_{\mathrm{Ym},k}$ is the mass flux of solid species $k$, the one its own equation above used, so enthalpy moves with exactly the mass that crossed.
- $K_s$ is the solid's conductivity, scaled by the solid fraction, and $A$ the optional `anisotropyK` tensor.
- $S_{\mathrm{chem}}$ is the heat of the solid reactions, with all participants at $T_s$.
- $Q_{\mathrm{conv}}$ is the heat given to the gas, $Q_{\mathrm{reac},s}$ the heat that warms gas reactants to $T_s$, and $S_{\mathrm{rad},s}$ the radiation the solid gains. [Gas–solid energy exchange](theory-exchange-energy.md) explains these and the reaction heat.

The equation is solved for $T_s$, after the species step. How its storage term handles the step's change of composition: [solid step](solid-step.md), stage 7.

*Source:* `volPyrolysis/solidEnergy/solidEnergy.H:34`; paper Eq. 3c.

## Solid regimes

The full solid model makes sense only where a cell holds a real piece of solid. So every cell is in one of four *solid regimes*, by its solid volume fraction $\alpha = 1 - \varepsilon$, and each regime switches parts of the model on or off:

![The four solid regimes along the solid fraction α: empty, trace, dispersed and connected; the limiter refuses solid past maxSkeletalVolumeFraction](img/solid-regimes.svg)

| Regime | Solid fraction | What the solver does |
|---|---|---|
| empty | $\alpha = 0$ | Gas only. |
| trace | $0 < \alpha < \alpha_1$ | Too little solid to trust its own temperature: $T_s$ is the gas temperature. |
| dispersed | $\alpha_1 \le \alpha \le \alpha_2$ | The solid no longer forms a connected matrix: no solid source terms, and the cell may be emptied (`emptyFlippedCells`). |
| connected | $\alpha_2 < \alpha \le \alpha_3$ | The full model. |

The three thresholds are case inputs, in `solidRegimes` of `pyrolysisProperties` ([keys and defaults](case-pyrolysis.md#constantpyrolysisproperties)):

- $\alpha_1$ is `dispersedAboveSolidFraction`;
- $\alpha_2$ is `connectedAboveSolidFraction`;
- $\alpha_3$ is `maxSkeletalVolumeFraction`.

The regimes hold at any scale. A cell may be a piece of one pellet, where $\alpha$ counts the pores inside it, or hold many pellets, where $\alpha$ counts the gaps between them too. Only the values are case-specific.

*Source:* `volPyrolysis/solidState/solidState.H:31`.

<details>
<summary>What each threshold and option does beyond the table</summary>

- `dispersedAboveSolidFraction` changes results. Below it, $T_s = H/(\rho c_p)$ is a ratio of two vanishing numbers whose errors do not shrink with them. `heterogeneousP1` uses the same threshold: only cells above it attenuate radiation as solid.
- `connectedAboveSolidFraction` is also the threshold of the DEM coupling: where the solid is not connected, `lambdaDot` is off and the interpolation models treat the cell as outside the solid.
- `exchangeBlendSolidFraction` (default 0) ramps the gas-solid heat exchange and the solid radiation linearly from 0 at `connectedAboveSolidFraction` to full one band above it, so a cell hovering at the threshold does not switch them on and off each step ([#503](https://github.com/trymarz/porousGasificationFoam/issues/503)). The solid reaction heat and the reacting flags keep the step. The band must be ≥ 0 and end below `maxSkeletalVolumeFraction`, or the run stops. Source: `SolidState::exchangeWeightOf`, `volPyrolysis/solidState/solidState.H`.
- `maxSkeletalVolumeFraction` caps the skeletal solid fraction: the solid flux limiter refuses any flux that would carry a cell past it. It must stay below 1, since the gas equations divide by the gas volume. The packing of particles is capped by `maxApparentVolumeFraction` ([When a cell is full](#when-a-cell-is-full)), which must lie below it.
- `dispersedSolidTemperature gas` takes the gas temperature in dispersed cells too.
- Setting $T_s$ to the gas temperature, in trace cells and with this option in dispersed cells, changes the solid's energy by $\rho c_p (T_g - T_s)$, which neither phase books. It is small where the solid has nearly gone, but it has not been measured ([#313](https://github.com/trymarz/porousGasificationFoam/issues/313), open).
- A cell that has just crossed into the connected regime can jump tens of kelvin towards $T_g$ in one step. `constCONV` gives a speck of solid the full exchange area, while species transfer scales with the mass ([#305](https://github.com/trymarz/porousGasificationFoam/issues/305), open).

</details>

Where each piece lives in the source, and the order the solver runs them: [code map](code-map.md).

[← Back to the table of contents](README.md)
