# Theory

This page describes what the solver models: first the idea and its assumptions, then the equations, each with a pointer to the source that holds it. Read it to understand what a run computes; the [code map](code-map.md) shows where each piece lives in the source and the order the solver runs them.

The model was first described in [Żuk et al. 2022](https://doi.org/10.1016/j.cpc.2022.108407) (CPC 278, 108407). Its §2.2–2.4 also cover reaction kinetics, diffusive resistance, reaction enthalpies, heat-transfer correlations and the radiation models.

## Model overview

Each cell holds gas and solid in proportions set by the *porosity* `ε` (`porosityF`): `ε = 1` is pure gas, `ε = 0` pure solid, and anything in between is a porous medium. The gas flows through every cell with a cell-averaged, *superficial* velocity `U_g`.

![Each cell holds gas and solid in shares set by its porosity ε; the gas crosses it with the superficial velocity U_g](img/porous-cells.svg)

Gas and solid exchange mass and energy. The solid reactions can consume and produce both solid and gas species, and release or absorb heat; the two phases also exchange heat by convection, and radiation reaches both.

The model rests on these assumptions:

- **Two temperatures.** Gas and solid each have their own temperature, `T_g` and `T_s`, and exchange heat at a finite rate ([Energy](theory-exchange-energy.md)).
- **Momentum goes one way only.** The solid slows the gas through the Darcy–Forchheimer resistance, but the gas does not push the solid, and gas released by the solid brings no momentum with it.
- **The solid velocity is given, not solved.** `U_s` comes from `0/Us` or from DEM ([Solid motion](theory-solid.md#solid-motion)).
- **Porosity follows from the solid mass.** It is not transported, but recomputed each step from the mass of solid in the cell ([Porosity](theory-solid.md#porosity)).
- **Solid regimes.** Where a cell holds very little solid, parts of the solid model are switched off ([Solid regimes](theory-solid.md#solid-regimes)).

![As the solid reacts, each cell loses solid in place and its porosity rises; without a solid velocity nothing moves between cells](img/fvm-bed-in-place.svg)

*Where PGF differs from the paper.* In the paper the solid stays in place, and its porosity changes through a chemistry source term. Here the solid can move, and porosity follows from its mass, so the solid equations below differ from the paper's (3a–3c).

The idea of the DEM coupling and its body size models: [DEM coupling](theory-DEM.md); the exchange step: [DEM exchange](dem-exchange.md).

<details>
<summary>What DEM coupling needs, and what it changes here</summary>

DEM coupling needs a `WITH_YADE` build with `constant/yadeProperties` `active true`. It replaces the prescribed `U_s` and nothing else in the equations below. In return PGF sends each DEM body how its length scale λ changes, from the solid chemistry.

</details>

## Notation

| Symbol | Field | Meaning |
|---|---|---|
| `ε` | `porosityF` | gas volume fraction |
| `ρ_g` | `rho` | gas density |
| `φ_g` | `phi` | gas mass flux |
| `Y_g,i` | `<gasName>` | gas species mass fractions |
| `T_g`, `T_s` | `T`, `Ts` | gas, solid temperature |
| `Ymₖ` | `Ym` | solid mass per m³ of cell [kg/m³], one per solid specie |
| `Ysₖ` | `Y<solidName>` | solid mass fractions |
| `ρ_s,k` | `rho` | skeletal density of solid specie `k` |
| `ρ_s` | `rhos` | skeletal density of the solid mixture |
| `ρ_app,k` | `rhoApparent` | apparent density of solid specie `k` |
| `U_s` | `Us` | solid velocity |
| `φ_s` | `phiSolid` | limited solid volume flux |

The *skeletal density* counts the material without its pores; the *apparent density* is a particle's mass over its envelope volume, pores included. Both are per-specie entries in `solidThermophysicalProperties`; `rhoApparent` is optional and only `lambdaMode apparentVolume` reads it.

The mixture's skeletal density is `1/ρ_s = Σₖ Ysₖ/ρ_s,k`, and its bulk density `ρ_s (1 − ε)`.

## Equations

The equations come in three groups: the [gas](#gas), what the [gas and solid exchange](theory-exchange.md), and the [solid](theory-solid.md). In every equation, colours mark the kind of term: ${\color{blue}\text{storage}}$, ${\color{orange}\text{advection}}$, ${\color{green}\text{diffusion}}$, ${\color{red}\text{gas–solid exchange}}$, ${\color{purple}\text{other sources}}$.

Each equation names its *source* as `file:line`: mostly a comment that states the equation as implemented, else the code itself. Where this page and the source disagree, the source is right. The `*Eqn.H` files are in `porousGasificationFoam/`; every other path is below `porousGasificationMedia/`, where `volPyrolysis/` stands for `pyrolysisModels/pyrolysisModel/volPyrolysis/`, `ODESolid…` for the folder `thermophysicalModels/porousSolidChemistryModel/porousSolidChemistryModel/ODESolidHeterogeneousChemistryModel/`, and `radiation/` for `radiationModels/heterogeneousRadiationModels/`.

---

### Gas

#### Gas continuity

It is solved in `rhoEqn.H:35` (paper Eq. 2b).

$$
{\color{blue}\frac{\partial(\varepsilon\rho_g)}{\partial t}} + {\color{orange}\nabla\cdot\varphi_g} = {\color{red}S_\rho}
$$

#### Gas species

They are solved in `speciesTransport.H:25` (paper Eq. 2a). The inert species is solved too, with no sources. The run stops if a solve returns a mass fraction far outside 0 to 1, which means that the solve failed (`checkGasSpecieSolve.H`). All fractions are then clipped at 0 and renormalised to sum to 1.

$$
{\color{blue}\frac{\partial(\varepsilon\rho_g Y_{g,i})}{\partial t}} + {\color{orange}\nabla\cdot(\varphi_g Y_{g,i})} - {\color{green}\nabla\cdot(\mu_{\mathrm{eff}}\nabla Y_{g,i})} = {\color{purple}\varepsilon R_{\mathrm{hom},i}} + {\color{red}S_{\rho,i}}
$$

`R_hom,i` is the gas-phase reaction rate per unit gas volume, hence the `ε`. The interface sources `S_ρ` and `S_ρ,i` are per unit total volume and carry none.

#### Gas momentum

It is solved in `UEqn.H:8`, with the resistance from `fieldPorosityModel/fieldPorosityModel.H:27` (paper Eq. 2d).

$$
{\color{blue}\frac{\partial(\rho_g U_g)}{\partial t}} + {\color{orange}\nabla\cdot(\varphi_g U_g)} + {\color{green}\nabla\cdot R_{\mathrm{eff}}} = {\color{purple}\rho_g g - \nabla p} - {\color{red}C\cdot U_g}
$$

$$
C = \left(\mu + \frac{f\rho_g|U_g|\sqrt{3}}{|D_f|}\right) D_f
$$

- `U_g` is the superficial velocity: `φ_g` is the face flux of `ρ_g U_g` (`compressibleCreatePhi.H`), and `rhoEqn.H` pairs it with `∂(ερ_g)/∂t`.
- `R_eff` is the viscous and turbulent stress, `p` the pressure and `g` gravity.
- `C·U_g` is the resistance of the solid, in cells with `ε < 1`. It is on in full even where only a trace of solid is left, which can matter where DEM spreads specks of solid into the gas ([#330](https://github.com/trymarz/porousGasificationFoam/issues/330), open). `μ` is the gas dynamic viscosity, `D_f` the Darcy resistance tensor (`0/Df`), and `f` the Forchheimer coefficient (`forchheimerCoeff` in `constant/porosityProperties`; default 0, so Darcy only).
- That is the default model, `DarcyForchheimer`. With `resistanceModel Ergun` the resistance follows the space between the pieces and their size instead, and goes to zero with the solid: the equation is in `flowResistanceModels/ErgunResistance/ErgunResistance.H:28`, the choice in the [case reference](case-transport.md#constantporosityproperties-optional).
- The first two terms are the default, `gasInertiaModel superficial`. They leave out that the gas moves faster between the pieces than `U_g`. `gasInertiaModel interstitial` puts that in: the equation is in `flowResistanceModels/interstitialInertia/interstitialInertia.H:28`.

#### Gas energy

It is solved in `EEqn.H:2`, whose `Description` states it (paper Eq. 2c), for sensible enthalpy `h_g` or internal energy, depending on the thermo type. `K` is kinetic energy.

$$
\begin{aligned}
&{\color{blue}\frac{\partial(\varepsilon\rho_g h_g)}{\partial t} + \frac{\partial(\varepsilon\rho_g K)}{\partial t}} + {\color{orange}\nabla\cdot(\varphi_g h_g) + \nabla\cdot(\varphi_g K)} - {\color{purple}\varepsilon\frac{\partial p}{\partial t}} - {\color{green}\nabla\cdot(\alpha_{\mathrm{eff}}\nabla h_g)} \\
&\quad = {\color{purple}\varepsilon\dot Q_{\mathrm{chem}}} + {\color{red}Q_{\mathrm{conv}} + Q_{\mathrm{prod}} + Q_{\mathrm{reac}} + S_{\mathrm{rad}}}
\end{aligned}
$$

- `α_eff` is the effective thermal diffusivity, laminar plus turbulent.
- `Q̇_chem` is the heat of the gas reactions per unit gas volume, hence the `ε`, as for `R_hom,i`.
- The red terms are the heat the gas exchanges with the solid: convection `Q_conv`, the gas products `Q_prod` and reactants `Q_reac` that cross the interface, and radiation `S_rad`. [Gas–solid exchange → Energy](theory-exchange-energy.md) explains each.

<details>
<summary>When the gas solves for internal energy</summary>

Solved for internal energy `e`, the pressure work `− ε ∂p/∂t` becomes `∇·(φ_g/ρ_g p) + p ∂ε/∂t`, from `h = e + p/ρ` with the superficial flux `φ_g` (`EEqn.H:10`).

The two forms agree within 3.3 K on `canonical/pyrolysis`, a gap that comes from the `h` form's `∂p/∂t` lagging one step. `canonical/pyrolysisE` and `canonical/darcyE` check the `e` form against the `h` form ([#165](https://github.com/trymarz/porousGasificationFoam/pull/165)).

</details>

<details>
<summary>Which terms carry <code>ε</code>, and why</summary>

A term carries `ε` when it is defined per unit gas volume, and none when it is per unit total volume:

- **Per gas volume, so `× ε`:** the storage terms, the gas reaction rate `R_hom,i` and its heat `Q̇_chem`, and the pressure work.
- **Per total volume, so no `ε`:** the fluxes `φ_g` (built on the superficial `U_g`) and every exchange source `S_ρ`, `S_ρ,i`, `Q_conv`, `Q_prod`, `Q_reac`, `S_rad`. The solid chemistry already returns them per m³ of cell.

A wrong `ε` in any of these shows up as a mass or energy budget that does not close; each rule was once broken and fixed that way ([#114](https://github.com/trymarz/porousGasificationFoam/issues/114), [#226](https://github.com/trymarz/porousGasificationFoam/issues/226), [#132](https://github.com/trymarz/porousGasificationFoam/issues/132)).

</details>

---

### Gas–solid exchange

What the gas and the solid exchange: mass through the solid reactions, and energy through convection, the mass that crosses between them, reaction heat and radiation. Two pages cover it: [mass exchange](theory-exchange.md) and [energy exchange](theory-exchange-energy.md).

### Solid

How the solid moves, reacts and heats, and the regimes that switch parts of the model on and off by solid fraction: [the solid](theory-solid.md).

Where each piece lives in the source, and the order the solver runs them: [code map](code-map.md).

[← Back to the table of contents](README.md)
