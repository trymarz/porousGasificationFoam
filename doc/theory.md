# Theory

This page describes what the solver models: first the idea and its assumptions, then the equations of the gas. Read it to understand what a run computes. The pages after it cover the exchange between gas and solid, and the solid; the [code map](code-map.md) shows where each piece lives in the source.

The model was first described in [Żuk et al. 2022](https://doi.org/10.1016/j.cpc.2022.108407) (CPC 278, 108407). Its §2.2–2.4 also cover reaction kinetics, diffusive resistance, reaction enthalpies, heat-transfer correlations and the radiation models.

## Model overview

Each cell holds gas and solid in proportions set by the *porosity* $\varepsilon$ (`porosityF`), the share of the cell's volume that is gas: $\varepsilon = 1$ is pure gas, $\varepsilon = 0$ pure solid, and anything in between is a porous medium.

The gas flows through every cell with a *superficial* velocity $U_g$: the flow averaged over the whole cell, solid included. Between the solid the gas moves faster than that.

![Each cell holds gas and solid in shares set by its porosity ε; the gas crosses it with the superficial velocity U_g](img/porous-cells.svg)

Gas and solid exchange mass and energy. The solid reactions can consume and produce both solid and gas species, and release or absorb heat; the two phases also exchange heat by convection, and radiation reaches both.

The model rests on these assumptions:

- **Two temperatures.** Gas and solid each have their own temperature, $T_g$ and $T_s$, and exchange heat at a finite rate ([Energy](theory-exchange-energy.md)).
- **Momentum goes one way only.** The solid slows the gas through a flow resistance, but the gas does not push the solid, and gas released by the solid brings no momentum with it.
- **The solid velocity is given, not solved.** No momentum equation gives $U_s$: the case sets it, or DEM supplies it ([Solid motion](theory-solid.md#solid-motion)).
- **Porosity follows from the solid mass.** It is not transported, but recomputed each step from the mass of solid in the cell ([Porosity](theory-solid.md#porosity)).
- **Solid regimes.** Where a cell holds very little solid, parts of the solid model are switched off ([Solid regimes](theory-solid.md#solid-regimes)).

![As the solid reacts, each cell loses solid in place and its porosity rises; without a solid velocity nothing moves between cells](img/fvm-bed-in-place.svg)

**Where PGF differs from the paper.** In the paper the solid stays in place, and its porosity changes through a chemistry source term. Here the solid can move, and porosity follows from its mass, so the solid equations differ from the paper's (3a–3c).

**With DEM.** The coupling to YADE replaces the solid velocity $U_s$ and nothing else in the equations below. In return PGF tells each DEM body how its size changes. [DEM coupling](theory-DEM.md) explains the idea, [DEM exchange](dem-exchange.md) the exchange step, and [installing the DEM coupling](install-dem.md) what it needs.

## Notation

Subscript $g$ is the gas and $s$ the solid; $i$ counts gas species and $k$ solid species. *Field* is the name in the case and the output.

| Symbol | Field | Meaning | Unit |
|---|---|---|---|
| $\varepsilon$ | `porosityF` | porosity, the gas volume fraction | – |
| $\rho_g$ | `rho` | gas density | kg/m³ |
| $U_g$ | `U` | superficial gas velocity | m/s |
| $\varphi_g$ | `phi` | gas mass flux through a face | kg/s |
| $Y_{g,i}$ | `<gasName>` | gas species mass fractions | – |
| $T_g$, $T_s$ | `T`, `Ts` | gas and solid temperature | K |
| $\mathrm{Ym}_k$ | `Y<solidName>m` | mass of solid species $k$ per volume of cell | kg/m³ |
| $\mathrm{Ys}_k$ | `Y<solidName>` | solid mass fractions | – |
| $\rho_{s,k}$ | `rho` in `solidThermophysicalProperties` | skeletal density of solid species $k$ | kg/m³ |
| $\rho_s$ | `rhos` | skeletal density of the solid mixture | kg/m³ |
| $\rho_{\mathrm{app},k}$ | `rhoApparent` in `solidThermophysicalProperties` | apparent density of solid species $k$ | kg/m³ |
| $U_s$ | `Us` | solid velocity | m/s |
| $\varphi_s$ | `phiSolid` | limited solid volume flux through a face | m³/s |

Three densities describe a porous solid, and they are easy to mix up:

- The *skeletal density* counts the material without its pores. For the mixture, $1/\rho_s = \sum_k \mathrm{Ys}_k/\rho _{s,k}$.
- The *apparent density* is a particle's mass over its envelope volume, pores included. It is needed only where particle volume counts: with `limitApparentVolume on` ([solid motion](theory-solid.md#solid-motion)), under `lambdaMode apparentVolume` ([DEM coupling](theory-DEM.md#body-size-models)) and with `resistanceModel Ergun` or `gasInertiaModel interstitial` ([gas momentum](#gas-momentum)).
- The *bulk density* is the mass of solid per volume of cell, $\rho_s (1 - \varepsilon)$. It is a result, not an input.

## Equations

The equations come in three groups: the [gas](#gas), what the [gas and solid exchange](theory-exchange.md), and the [solid](theory-solid.md). In every equation, colours mark the kind of term: ${\color{blue}\text{storage}}$, ${\color{orange}\text{advection}}$, ${\color{green}\text{diffusion}}$, ${\color{red}\text{gas–solid exchange}}$, ${\color{purple}\text{other sources}}$.

Under each equation, *Source* names the place in the code that holds it, as `file:line`, and its number in the paper. Where a page and the source disagree, the source is right.

<details>
<summary>Where the source paths start</summary>

- The `*Eqn.H` files and `speciesTransport.H` are in `porousGasificationFoam/`. Every other path is below `porousGasificationMedia/`.
- `volPyrolysis/` stands for `pyrolysisModels/pyrolysisModel/volPyrolysis/`.
- `ODESolid…` stands for `thermophysicalModels/porousSolidChemistryModel/porousSolidChemistryModel/ODESolidHeterogeneousChemistryModel/`.
- `radiation/` stands for `radiationModels/heterogeneousRadiationModels/`.

</details>

---

### Gas

#### Gas continuity

The gas in a cell changes by what flows through its faces and by the net mass $S_\rho$ that the solid reactions release into it.

$$
{\color{blue}\frac{\partial(\varepsilon\rho_g)}{\partial t}} + {\color{orange}\nabla\cdot\varphi_g} = {\color{red}S_\rho}
$$

*Source:* `rhoEqn.H:35`; paper Eq. 2b.

#### Gas species

Each gas species is carried by the flow, diffuses, and is made or consumed twice over: by the gas reactions ($R_{\mathrm{hom},i}$) and by the solid reactions ($S_{\rho,i}$).

$$
{\color{blue}\frac{\partial(\varepsilon\rho_g Y_{g,i})}{\partial t}} + {\color{orange}\nabla\cdot(\varphi_g Y_{g,i})} - {\color{green}\nabla\cdot(\mu_{\mathrm{eff}}\nabla Y_{g,i})} = {\color{purple}\varepsilon R_{\mathrm{hom},i}} + {\color{red}S_{\rho,i}}
$$

- $\mu_{\mathrm{eff}}$ is the effective viscosity, laminar plus turbulent; it serves as the diffusion coefficient of every species.
- $R_{\mathrm{hom},i}$ is a rate per unit *gas* volume, hence the $\varepsilon$. The exchange rates $S_\rho$ and $S_{\rho,i}$ are per unit *total* volume and carry none.
- The inert species is solved too, with no sources.
- The run stops if a solve returns a mass fraction far outside 0 to 1, which means that the solve failed (`checkGasSpecieSolve.H`). All fractions are then clipped at 0 and renormalised to sum to 1.

*Source:* `speciesTransport.H:25`; paper Eq. 2a.

#### Gas momentum

The gas is driven by pressure and gravity and held back by its own stresses and by the solid.

$$
{\color{blue}\frac{\partial(\rho_g U_g)}{\partial t}} + {\color{orange}\nabla\cdot(\varphi_g U_g)} + {\color{green}\nabla\cdot R_{\mathrm{eff}}} = {\color{purple}\rho_g g - \nabla p} - {\color{red}C\cdot U_g}
$$

Here $\varphi_g$ is the face flux of $\rho_g U_g$, $R_{\mathrm{eff}}$ the viscous and turbulent stress, $p$ the pressure and $g$ gravity. The last term, $C\cdot U_g$, is the resistance of the solid. `resistanceModel` in `constant/porosityProperties` picks one of two models for $C$ ([which one to use](case-transport.md#constantporosityproperties-optional)).

**`DarcyForchheimer`** (default) takes a fixed resistance from the case:

$$
C = \left(\mu + \frac{f\rho_g|U_g|\sqrt{3}}{|D_f|}\right) D_f
$$

- $D_f$ is the Darcy resistance tensor (`0/Df`), the inverse of the permeability, and $\mu$ the gas dynamic viscosity. This part grows in proportion to the velocity.
- $f$ is the Forchheimer coefficient (`forchheimerCoeff`). It adds a part that grows with the square of the velocity; its default is 0, which leaves Darcy alone.
- The resistance acts in every cell with $\varepsilon < 1$, in full even where only a trace of solid is left. That can matter where DEM spreads specks of solid into the gas ([#330](https://github.com/trymarz/porousGasificationFoam/issues/330), open).

**`Ergun`** computes the resistance of a bed of pieces, which changes as the bed burns:

$$
C = A\,\mu\,\frac{(1-\varepsilon_b)^2}{\varepsilon_b^3\,d^2} + B\,\rho_g|U_g|\,\frac{1-\varepsilon_b}{\varepsilon_b^3\,d}
$$

- $\varepsilon_b$ is the share of the cell that is space *between* the pieces. Unlike $\varepsilon$ it leaves out the pores inside them.
- $d$ is the size of the pieces; a mixture gets the size with the same surface per volume.
- The first term is friction along the pieces, the second the losses in the swirls behind them. $A$ and $B$ are coefficients, by default 150 and 1.75.
- The resistance goes to zero with the solid, without a threshold.

The first two terms of the equation are the inertia of the gas. They treat it as moving at $U_g$, as if the solid took up no space; that is the default, `gasInertiaModel superficial`. Between the pieces the gas moves faster, at $U_g/\varepsilon_b$. **`interstitial`** puts that in and replaces the two terms by

$$
\frac{1}{\varepsilon_b}\left[{\color{blue}\frac{\partial(\rho_g U_g)}{\partial t}} + {\color{orange}\nabla\cdot\left(\frac{\varphi_g U_g}{\varepsilon_b}\right)}\right]
$$

It matters for fast gas in a loose bed, such as a jet ([how much](case-transport.md#constantporosityproperties-optional)). Where the bed gets tighter the gas speeds up and its pressure falls, and the reverse where it opens.

*Source:*

- the equation: `UEqn.H:8`; paper Eq. 2d
- `DarcyForchheimer`: `fieldPorosityModel/fieldPorosityModel.H:28`
- `Ergun`: `flowResistanceModels/ErgunResistance/ErgunResistance.H:28`
- `interstitial`: `flowResistanceModels/interstitialInertia/interstitialInertia.H:28`

#### Gas energy

The gas equation is solved for its sensible enthalpy $h_g$, or for its internal energy, depending on the thermo type. $K$ is the kinetic energy.

$$
\begin{aligned}
&{\color{blue}\frac{\partial(\varepsilon\rho_g h_g)}{\partial t} + \frac{\partial(\varepsilon\rho_g K)}{\partial t}} + {\color{orange}\nabla\cdot(\varphi_g h_g) + \nabla\cdot(\varphi_g K)} - {\color{purple}\varepsilon\frac{\partial p}{\partial t}} - {\color{green}\nabla\cdot(\alpha_{\mathrm{eff}}\nabla h_g)} \\
&\quad = {\color{purple}\varepsilon\dot Q_{\mathrm{chem}}} + {\color{red}Q_{\mathrm{conv}} + Q_{\mathrm{prod}} + Q_{\mathrm{reac}} + S_{\mathrm{rad}}}
\end{aligned}
$$

- $\alpha_{\mathrm{eff}}$ is the effective thermal diffusivity, laminar plus turbulent.
- $\dot Q_{\mathrm{chem}}$ is the heat of the gas reactions, per unit gas volume like $R_{\mathrm{hom},i}$, hence the $\varepsilon$.
- The red terms are what the gas exchanges with the solid: heat by convection, $Q_{\mathrm{conv}}$; the enthalpy of the gas products that enter, $Q_{\mathrm{prod}}$, and of the gas reactants that leave, $Q_{\mathrm{reac}}$. The radiation source $S_{\mathrm{rad}}$ is counted with them. [Gas–solid energy exchange](theory-exchange-energy.md) explains each.

*Source:* the `Description` at `EEqn.H:2`; paper Eq. 2c.

<details>
<summary>When the gas solves for internal energy</summary>

Solved for internal energy $e$, the pressure work $-\varepsilon\,\partial p/\partial t$ becomes

$$
\nabla\cdot\left(\frac{\varphi_g}{\rho_g}\,p\right) + p\,\frac{\partial\varepsilon}{\partial t}
$$

which follows from $h = e + p/\rho$ with the superficial flux $\varphi_g$ (`EEqn.H:10`).

The two forms agree within 3.3 K on `canonical/pyrolysis`, a gap that comes from the $h$ form's $\partial p/\partial t$ lagging one step. `canonical/pyrolysisE` and `canonical/darcyE` check the $e$ form against the $h$ form ([#165](https://github.com/trymarz/porousGasificationFoam/pull/165)).

</details>

<details>
<summary>Which terms carry <code>ε</code>, and why</summary>

A term carries $\varepsilon$ when it is defined per unit gas volume, and none when it is per unit total volume:

- **Per gas volume, so multiplied by $\varepsilon$:** the storage terms, the gas reaction rate $R_{\mathrm{hom},i}$ and its heat $\dot Q_{\mathrm{chem}}$, and the pressure work.
- **Per total volume, so no $\varepsilon$:** the fluxes $\varphi_g$ (built on the superficial $U_g$) and every exchange source $S_\rho$, $S_{\rho,i}$, $Q_{\mathrm{conv}}$, $Q_{\mathrm{prod}}$, $Q_{\mathrm{reac}}$, $S_{\mathrm{rad}}$. The solid chemistry already returns them per m³ of cell.

A wrong $\varepsilon$ in any of these shows up as a mass or energy budget that does not close; each rule was once broken and fixed that way ([#114](https://github.com/trymarz/porousGasificationFoam/issues/114), [#226](https://github.com/trymarz/porousGasificationFoam/issues/226), [#132](https://github.com/trymarz/porousGasificationFoam/issues/132)).

</details>

---

### Gas–solid exchange

The red terms above have two pages of their own. [Mass exchange](theory-exchange.md) covers the solid reactions and their rates; [energy exchange](theory-exchange-energy.md) covers convection, the energy that travels with the mass, reaction heat and radiation.

### Solid

How the solid moves, reacts and heats, and the regimes that switch parts of the model on and off by solid fraction: [the solid](theory-solid.md).

Where each piece lives in the source, and the order the solver runs them: [code map](code-map.md).

[← Back to the table of contents](README.md)
