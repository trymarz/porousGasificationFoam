# The solid

This page is part of the [theory](theory.md): the [notation](theory.md#notation) and the colour of each kind of term are there.

## Solid motion

No equation solves for the solid velocity `U_s`. It is prescribed in `0/Us` (fixed in time) or, with DEM, interpolated from `UsDEM`, the raw cell mean of the DEM body velocities (`interpolationMode` in `constant/lambdaDict`; [DEM coupling](theory-DEM.md#the-idea)). The solid actually moves with the limited volume flux

$$
\varphi_s = L_f\,(\mathbf{U}_s\cdot\mathbf{S}_f), \qquad 0 \le L_f \le 1
$$

where `S_f` is the face area vector and `L_f` the factor from `solidFluxLimiter`, chosen so no cell gives more solid than it holds or takes more than it has room for, on its net budget of inflow and outflow ([solid step, stage 5](solid-step.md#5-limitsolidflux)). This keeps `Ym` non-negative. Source: `volPyrolysis/solidFluxLimiter/solidFluxLimiter.H:27`.

Room is counted in particle volume. A cell is full when its particles, pores included, fill the packing fraction `φ_p` (`maxApparentVolumeFraction`):

$$
\alpha_{app} = \sum_k \frac{\mathrm{Ym}_k}{\rho_{app,k}} \le \varphi_p
$$

This is the measure `lambdaMode apparentVolume` uses, so as wood turns to char and its particles shrink, the cell makes room and more solid flows in. It is a transport rule for the continuous solid fields and holds the same with DEM, whose spheres only reproduce `U_s`. Every case whose solid moves must set `limitApparentVolume`. With it `on`, the case needs `maxApparentVolumeFraction` and `rhoApparent` for every specie, and a case that starts above the cap stops at start-up; with it `off`, only the skeletal cap acts ([#520](https://github.com/trymarz/porousGasificationFoam/issues/520); source: `volPyrolysis/solidPacking/solidPacking.H`). The skeletal fraction is always capped by `maxSkeletalVolumeFraction`; with both caps on, the tighter one binds.

Char keeps much of its particle size as it loses mass, so with `limitApparentVolume off` its cell looks emptier than it is and takes in more solid than would fit: use `on` for wood and other porous fuels.

## Solid species

They are solved in `SolidSpeciesTransport::solve`, stated at `volPyrolysis/solidSpeciesTransport/solidSpeciesTransport.H:30` (paper Eq. 3a, plus solid advection, which the paper does not have). `Ym_k` is the mass of solid species `k` per m³ of cell. It changes through the solid reactions (`R_k`) and, when the solid moves, through the solid flux `φ_s`:

$$
{\color{blue}\frac{\partial\,\mathrm{Ym}_k}{\partial t}} + {\color{orange}\nabla\cdot(\varphi_s\,\mathrm{Ym}_k)} = {\color{red}R_k}
$$

Within a step the reactions act first: the faces carry `Ym_k + Δt R_k`, the mass the reactions leave, so a species they use up moves nothing and cannot hold the rest of its cell back in the limiter ([#505](https://github.com/trymarz/porousGasificationFoam/issues/505)).

## Porosity

Porosity is not transported: each step it is derived from the solid mass (`PorosityRecovery::updatePorosity`, `volPyrolysis/porosityRecovery/porosityRecovery.H:31`), so both chemistry and solid motion change it. How nearly empty cells are handled: [Solid step](solid-step.md), stages 9–10.

$$
1-\varepsilon = \sum_k \frac{\mathrm{Ym}_k}{\rho_{s,k}}
$$

<details>
<summary>Why porosity is derived and not transported</summary>

Porosity used to have its own transport equation beside the solid mass. A nonlinear limiter such as SuperBee moves a sharp front in one field differently from the same front in another, so at the edge of a moving bed the two drifted apart: a cell could report pure gas while still holding solid, and `T_s = H/(ρc_p)` then blew up. Every field-wide check stayed green, since neither field was out of range on its own. Deriving `ε` from the mass makes the contradiction impossible, and the two-sided flux limiter keeps the mass itself within bounds ([#53](https://github.com/trymarz/porousGasificationFoam/issues/53)).

</details>

## Solid energy

It is solved in `SolidEnergy::solve`, after the species step, and stated at `volPyrolysis/solidEnergy/solidEnergy.H:34` (paper Eq. 3c). The solid enthalpy `H = Σₖ Ym_k c_p,k T_s` (`solidH`) is stored, advected with the solid and conducted through it:

$$
{\color{blue}\frac{\partial H}{\partial t}} + {\color{orange}\nabla\cdot\Bigl(\sum_k \varphi_{\mathrm{Ym},k}\,c_{p,k}T_s\Bigr)} - {\color{green}\nabla\cdot\bigl((1-\varepsilon)K_s A\,\nabla T_s\bigr)} = {\color{purple}S_{\mathrm{chem}}} {\color{red}\;-\;Q_{\mathrm{conv}} - Q_{\mathrm{reac},s} + S_{\mathrm{rad},s}}
$$

`A` is the optional `anisotropyK` tensor; `S_chem` is the solid reaction heat (`chemistrySh`), with all participants at `T_s`. The equation is solved for `T_s`; how the storage term handles this step's composition change: [Solid step](solid-step.md), stage 7. Exchange terms and reference temperatures: [Gas–solid energy exchange](theory-exchange-energy.md).

## Solid regimes

Every cell is in one of four *solid regimes*, ordered by its solid volume fraction α = 1 − ε (`volPyrolysis/solidState/solidState.H:31`). The thresholds (`solidRegimes` in `pyrolysisProperties`, [keys](case-pyrolysis.md#constantpyrolysisproperties)) are solid fractions; each is the upper bound of the regime below it, included except for the trace bound:

![The four solid regimes along the solid fraction α: empty, trace, dispersed and connected; the limiter refuses solid past maxSkeletalVolumeFraction](img/solid-regimes.svg)

| Regime | Solid fraction | What the solver does |
|---|---|---|
| empty | α = 0 | gas only |
| trace | α < `dispersedAboveSolidFraction` | too little solid to trust its own temperature: `T_s` is the gas temperature |
| dispersed | α ≤ `connectedAboveSolidFraction` | the solid no longer forms a connected matrix: no solid source terms, and the cell may be emptied (`emptyFlippedCells`) |
| connected | α ≤ `maxSkeletalVolumeFraction` | the full model |

The regimes hold at any scale: a cell may be a piece of one pellet, where α counts the pores inside it, or hold many pellets, where α counts the gaps between them too. Only the values are case-specific.

<details>
<summary>What each threshold and option does beyond the table</summary>

- `dispersedAboveSolidFraction` changes results. Below it, `T_s = H/(ρ c_p)` is a ratio of two vanishing numbers whose errors do not shrink with them. `heterogeneousP1` uses the same threshold: only cells above it attenuate radiation as solid.
- `connectedAboveSolidFraction` is also the threshold of the DEM coupling: where the solid is not connected, `lambdaDot` is off and the interpolation models treat the cell as outside the solid.
- `exchangeBlendSolidFraction` (default 0) ramps the gas-solid heat exchange and the solid radiation linearly from 0 at `connectedAboveSolidFraction` to full one band above it, so a cell hovering at the threshold does not switch them on and off each step ([#503](https://github.com/trymarz/porousGasificationFoam/issues/503)). The solid reaction heat and the reacting flags keep the step. The band must be ≥ 0 and end below `maxSkeletalVolumeFraction`, or the run stops. Source: `SolidState::exchangeWeightOf`, `volPyrolysis/solidState/solidState.H`.
- `maxSkeletalVolumeFraction` caps the skeletal solid fraction: the solid flux limiter refuses any flux that would carry a cell past it. It must stay below 1, since the gas equations divide by the gas volume. The packing of particles is capped by `maxApparentVolumeFraction` ([Solid motion](#solid-motion)), which must lie below it.
- `dispersedSolidTemperature gas` takes the gas temperature in dispersed cells too.
- Setting `T_s` to the gas temperature, in trace cells and with this option in dispersed cells, changes the solid's energy by `ρc_p (T_g − T_s)`, which neither phase books. It is small where the solid has nearly gone, but it has not been measured ([#313](https://github.com/trymarz/porousGasificationFoam/issues/313), open).
- A cell that has just crossed into the connected regime can jump tens of kelvin towards `T_g` in one step. `constCONV` gives a speck of solid the full exchange area, while species transfer scales with the mass ([#305](https://github.com/trymarz/porousGasificationFoam/issues/305), open).

</details>

Where each piece lives in the source, and the order the solver runs them: [code map](code-map.md).

[← Back to the table of contents](README.md)
