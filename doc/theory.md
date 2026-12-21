# Theory

This page describes what the solver models: first the idea and its assumptions, then the equations, each with a pointer to the source that holds it. Read it to understand what a run computes; the [code map](code-map.md) shows where each piece lives in the source and the order the solver runs them.

The model was first described in [Żuk et al. 2022](https://doi.org/10.1016/j.cpc.2022.108407) (CPC 278, 108407). Its §2.2–2.4 also cover reaction kinetics, diffusive resistance, reaction enthalpies, heat-transfer correlations and the radiation models.

## Model overview

Each cell holds gas and solid in proportions set by the *porosity* `ε` (`porosityF`): `ε = 1` is pure gas, `ε = 0` pure solid, and anything in between is a porous medium.

Gas and solid exchange mass and energy. The solid reactions can consume and produce both solid and gas species, and release or absorb heat; the two phases also exchange heat by convection, and radiation reaches both.

The model rests on these assumptions:

- **Two temperatures.** Gas and solid each have their own temperature, `T_g` and `T_s`, and exchange heat at a finite rate ([Energy](#energy)).
- **Momentum goes one way only.** The solid slows the gas through the Darcy–Forchheimer resistance, but the gas does not push the solid, and gas released by the solid brings no momentum with it.
- **The solid velocity is given, not solved.** `U_s` comes from `0/Us` or from DEM ([Solid motion](#solid-motion)).
- **Porosity follows from the solid mass.** It is not transported, but recomputed each step from the mass of solid in the cell ([Porosity](#porosity)).
- **Solid regimes.** Where a cell holds very little solid, parts of the solid model are switched off ([Solid regimes](#solid-regimes)).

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

The equations come in three groups: the [gas](#gas), what the [gas and solid exchange](#gassolid-exchange), and the [solid](#solid). In every equation, colours mark the kind of term: ${\color{blue}\text{storage}}$, ${\color{orange}\text{advection}}$, ${\color{green}\text{diffusion}}$, ${\color{red}\text{gas–solid exchange}}$, ${\color{purple}\text{other sources}}$.

Each equation names its *source* as `file:line`: mostly a comment that states the equation as implemented, else the code itself. Where this page and the source disagree, the source is right. The `*Eqn.H` files are in `porousGasificationFoam/`; every other path is below `porousGasificationMedia/`, where `volPyrolysis/` stands for `pyrolysisModels/pyrolysisModel/volPyrolysis/`, `ODESolid…` for the folder `thermophysicalModels/porousSolidChemistryModel/porousSolidChemistryModel/ODESolidHeterogeneousChemistryModel/`, and `radiation/` for `radiationModels/heterogeneousRadiationModels/`.

---

### Gas

#### Gas continuity

It is solved in `rhoEqn.H:35` (paper Eq. 2b).

$$
{\color{blue}\frac{\partial(\varepsilon\rho_g)}{\partial t}} + {\color{orange}\nabla\cdot\varphi_g} = {\color{red}S_\rho}
$$

#### Gas species

They are solved in `YEqn.H:22` (paper Eq. 2a). The inert species is solved too, with no sources. All fractions are then clipped at 0 and renormalised to sum to 1.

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
- The red terms are the heat the gas exchanges with the solid: convection `Q_conv`, the gas products `Q_prod` and reactants `Q_reac` that cross the interface, and radiation `S_rad`. [Gas–solid exchange → Energy](#energy) explains each.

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

Gas and solid exchange mass through the solid reactions, and energy through convection, the mass that crosses between them, and radiation.

#### Mass

A solid reaction may have solid and gas species on both sides: solid and gas reactants turn into solid and gas products. In gasification, for example, char reacts with a gasifying agent such as O₂ or CO₂ to give gases; in pyrolysis, wood gives char and volatiles. Each reaction must conserve mass; this is checked when it is read. The inert gas species must not take part in a solid reaction. Nothing checks this, and its mass would enter gas continuity but not the species equations ([#225](https://github.com/trymarz/porousGasificationFoam/issues/225)).

The solid chemistry reports this per cell as three rates, each in kg per m³ of cell per second:

| Rate | Code | Meaning | Drives |
|---|---|---|---|
| `R_k` | `RRs(k)` | solid species `k` made (> 0) or consumed (< 0) | solid species |
| `S_ρ,i` | `RRg(i)` | gas species `i` entering the gas as a product (> 0) or leaving it as a reactant (< 0) | gas species |
| `S_ρ` | `Srho` | net gas mass gained, `Σᵢ S_ρ,i` | gas continuity |

`S_ρ,i` is 0 for gas species that take part in no solid reaction.

All three come from one chemistry ODE per cell, integrated over the time step at the start of the solid step; they are the mean rates over that step. The gas and solid equations use the same values, so both sides see one consistent exchange.

<details>
<summary>Where the rates are defined in detail</summary>

What each rate is normalised by, how it is split among species and which quantities stay fixed while the ODE is integrated: the `Description` at `ODESolid…/ODESolidHeterogeneousChemistryModel.H:27` (paper Eq. 4–6, 10, 12).

Inside the step the rates follow the ODE's own state, so a reactant that runs out stops reacting before the step ends ([#209](https://github.com/trymarz/porousGasificationFoam/issues/209)).

</details>

#### Solid reaction rates

Each solid reaction's rate is defined per kg of its solid substrate (Żuk et al. 2022, Eq. 4–5), or of its gas reactants if it has no solid one, and every coefficient is a mass per kg of that substrate (`ODESolidHeterogeneousChemistryModel.H:31`). In `hem = 0.6 CH4 + 0.4 char`, 1 kg of hem gives 0.4 kg of char. So:

- **A lone solid substrate's coefficient has no effect.** `2 wood = 2 tar` behaves like `wood = tar`. The solver warns about it at start-up when the reaction has no gas reactant (`ODESolid…/ODESolidHeterogeneousChemistryModel.C:315`). To split one solid among competing branches, give each branch its own reaction and put the branch fraction into its `A`.
- **Gas substrates count per kg of solid too** (Eq. 6). In `char + 1.33 O2 = 2.33 CO`, each kg of char consumed takes 1.33 kg of O₂ and gives 2.33 kg of CO, and `heatOfReaction` is per kg of char.

<details>
<summary>Inputs written before this convention, and the road not taken</summary>

- **Gas reactants in the divisor.** Until [#201](https://github.com/trymarz/porousGasificationFoam/issues/201) the code divided each rate by the sum of the solid *and* gas coefficients, so every reaction with a gas reactant ran that many times slower than Eq. 6. Inputs written for it need a rescale: [case guide → reaction inputs from before #201](case-guide.md#reaction-inputs-from-before-201).
- **A lone solid coefficient that scales the rate.** This would break the per-kg convention the inputs assume ([#92](https://github.com/trymarz/porousGasificationFoam/issues/92)). A mass-based extent of reaction, in which `2 wood = 2 tar` would run twice as fast, is parked as a possible opt-in ([#204](https://github.com/trymarz/porousGasificationFoam/issues/204), open).

</details>

<details>
<summary>The diffusion limit, and how it departs from the paper's Eq. 10</summary>

With `diffusionLimitedReactions`, each gas reactant's resistance in Eq. 10, 1/Ω_diff, is multiplied by its mass coefficient (ξ_a/Σ, e.g. 1.33 for O₂ above). At the diffusion limit the reactant consumed then equals what Eq. 9 delivers (`solidReactionRate/solidReactionRate.C:82`, in the folder above `ODESolid…`).

This departs from the literal Eq. 10, under which the consumption would be ξ_a/Σ times the delivery. Stoichiometric mode does the same with the gas reactant's mass coefficient in that mode, e.g. 16/12 = 1.33 kg of O₂ per kg of char in `char + 0.5 O2 = CO` ([#209](https://github.com/trymarz/porousGasificationFoam/issues/209)).

</details>

#### Energy

Gas and solid each have their own temperature, `T_g` and `T_s`. This table shows where each energy term goes; the paragraphs below explain them.

| Term | Gas | Solid |
|---|---|---|
| Convection | $+Q_{\mathrm{conv}}$ | $-Q_{\mathrm{conv}}$ |
| Gas products | $+Q_{\mathrm{prod}}$ | leave with the converted mass |
| Gas reactants | $+Q_{\mathrm{reac}}$ (< 0) | $-Q_{\mathrm{reac},s}$ |
| Reaction heat | | $+S_{\mathrm{chem}}$ |
| Radiation | $+S_{\mathrm{rad}}$ | $+S_{\mathrm{rad},s}$ |

The convection and interface terms are computed once per step, from the step-start temperatures, in cells whose solid is connected at the start of the step. Gas and solid read the same stored values, so what one phase loses the other gains in the same step. Which code computes each term: [code map](code-map.md#gassolid-energy-terms).

With `frozenTemperature` (in `pyrolysisCoeffs`) no energy equation is solved at all: both temperatures stay at their initial values, each phase its own, and all these terms are zero.

##### Convection

$Q_{\mathrm{conv}} = h_v\,(T_s - T_g)$, where `h_v` [W/m³/K] is the volumetric heat transfer coefficient from the model chosen in `heatTransferProperties`; it is zero where there is no solid. With `subintegrateHeatTransfer` the code uses the exact two-temperature relaxation over the step instead, which stays stable for large `h_v` (`volPyrolysis/gasSolidHeatExchange/gasSolidHeatExchange.H:32`).

<details>
<summary>What the exact relaxation computes</summary>

Over one step, the cell's gas and solid are taken as two heat capacities joined by `h_v`, with nothing else acting:

$$
C_g = \varepsilon\,\rho_g c_{p,g}, \qquad C_s = (1-\varepsilon)\,\rho_s c_{p,s}, \qquad \tau = \frac{C_g C_s}{h_v\,(C_g + C_s)}
$$

Both temperatures then relax towards their capacity-weighted mean with the time constant `τ`, and the gas's change over the step is booked as the exchange:

$$
Q_{\mathrm{conv}} = \frac{C_g\,\Delta T_g}{\Delta t}, \qquad \Delta T_g = \frac{C_s}{C_g + C_s}\,(T_s - T_g)\,\bigl(1 - e^{-\Delta t/\tau}\bigr)
$$

For `Δt ≪ τ` this is `h_v (T_s − T_g)`. The plain form instead carries the gas past `T_s` in one step once `Δt > C_g/h_v`, while the relaxed form stops at the common temperature. `C_g` is small where the cell is nearly all solid; there the gas fraction is floored at 10⁻⁴ to keep it finite.

Most tutorials switch it on; `canonical/noSubintegration` tests the plain form. Source: `GasSolidHeatExchange::relaxedGasTemperatureChange`, `gasSolidHeatExchange.C:218`.

</details>

##### Mass crossing the interface

Gas that crosses carries its sensible enthalpy `h_i` at the temperature of the phase it leaves, the donor. The sign of `S_ρ,i` picks the donor:

- A gas product (`S_ρ,i > 0`) is born in the solid and enters the gas at `T_s`.
- A gas reactant (`S_ρ,i < 0`) leaves the gas at `T_g`. The solid then warms it to `T_s`, where it reacts.

$$
Q_{\mathrm{prod}} = \sum_{S_{\rho,i}>0} S_{\rho,i}\,h_i(T_s), \qquad
Q_{\mathrm{reac}} = \sum_{S_{\rho,i}<0} S_{\rho,i}\,h_i(T_g)
$$

$$
Q_{\mathrm{reac},s} = \sum_{S_{\rho,i}<0} |S_{\rho,i}|\,\bigl(h_i(T_s) - h_i(T_g)\bigr)
$$

`Q_prod` and `Q_reac` go into the gas energy equation; both are `h` even when the gas solves for `e`, since entering mass brings its flow work. `Q_reac,s` is taken from the solid energy equation. Source: `gasSolidHeatExchange.H:38`.

<details>
<summary>Why the solid has no term for its gas products</summary>

The solid's storage terms use the pre-reaction mass, and `H` is then stored on the mass that remains. Together they equal $\frac{dH}{dt} - \sum_k R_k c_{p,k} T_s$, so the converted solid leaves with its sensible heat at `T_s`. An explicit term would count it twice.

Without this the heat of the converted mass stays behind. 100 kg/m³ of solid at 600 K that turns 1 kg/m³ into gas would read `T_s = 600 · 100/99 ≈ 606 K` with no heat added; repeated every step, `T_s` runs away ([#98](https://github.com/trymarz/porousGasificationFoam/issues/98)).

</details>

<details>
<summary>Why the mass enters at the donor's temperature</summary>

The gas energy equation is conservative: it solves for the energy in the cell, `ερ_g h_g` (`fvm::ddt(porosityRho, he) + fvm::div(phi, he)`, `EEqn.H`). Mass added by `S_ρ` without a matching energy source would arrive with `h = 0`, which for sensible enthalpy is 298.15 K. Fixing this closed most of the gap between `macroTGA_879K` and the paper: the mass left at 160 s went from 0.497 to 0.375 of the initial mass, against the paper's 0.370 ([#212](https://github.com/trymarz/porousGasificationFoam/issues/212), [#213](https://github.com/trymarz/porousGasificationFoam/issues/213)).

The alternative, adding the gas at `T_g` with the local mixture's enthalpy, was rejected. It agrees with the donor rule only to first order in `T_s − T_g`, and it uses the mixture's `c_p` instead of each released species' own.

In the non-conservative form, `ρ_g Dh_g/Dt`, the same omission is silent: new mass takes the cell's `h`, as if born at `T_g`. OpenFOAM's compressible solvers (`rhoPimpleFoam`, `reactingFoam`) use the conservative form too.

</details>

##### Reaction heat

The reaction heat is booked once, in the solid, as `S_chem`, with every participant at `T_s`. `solidReactionEnergyFromEnthalpy` in `chemistryProperties` (default `false`) picks how it is computed:

- `true`: from the enthalpies of all participants at `T_s`, with `h_a,i` the gas absolute enthalpy (formation plus sensible):

    $$
    S_{\mathrm{chem}} = -\sum_k R_k\,h_k(T_s) - \sum_i S_{\rho,i}\,h_{a,i}(T_s)
    $$

    Then $S_{\mathrm{chem}} - Q_{\mathrm{reac},s}$ is the solid's open-system balance, with gas reactants in at `T_g` and products out at `T_s`; `Q_reac,s` only splits it into two terms. Source: `ODESolid…/ODESolidHeterogeneousChemistryModel.C:765`.

- `false`: each reaction's `heatOfReaction` times its rate. `heatOfReaction` must then be the heat of reaction with all participants at `T_s`; `Q_reac,s` is what brings the gas reactants there. It is a constant, not corrected with temperature, so give the value at reaction temperature (e.g. from a TGA/DSC fit), not a 298 K standard value. Source: `ODESolidHeterogeneousChemistryModel.C:832`, from the heat the ODE integrates with the species.

The figure puts these terms together. Picture the reaction in an interface between gas and solid that holds nothing: what enters it also leaves it.

- **Step 1.** Gas reactants come down at `T_g`; heat from the solid warms them to `T_s` (`Q_reac,s`). Solid reactants come up from the solid at `T_s`.
- **Step 2.** The reaction turns all reactants into products at `T_s` and exchanges its heat with the solid (`S_chem`, negative when endothermic). Gas products go up to the gas, solid products down to the solid.

Each band's width is the energy it carries. The species bands carry sensible enthalpy, as the code does, so they balance only with the hatched band: chemical enthalpy that the reaction turns into sensible enthalpy where it happens. It is a source, not a flow.

![A solid reaction as an interface that holds nothing: the solid warms the gas reactants (step 1), then the reaction turns all reactants into products and heat (step 2); a hatched source, the chemical enthalpy turned sensible, closes the balance](img/solid-reaction-energy.svg)

In char oxidation, C + ½O₂ → CO, O₂ is the gas reactant, C the solid reactant and CO the gas product. By Hess's law the direct route from O₂ at `T_g` to CO at `T_s` gives the same total; the code books it in steps so that each has one sender and one receiver.

<details>
<summary>Why <code>heatOfReaction</code> is not corrected with temperature</summary>

A Kirchhoff correction would shift `heatOfReaction` by `Δc_p (T_s − T_ref)`. The values users give come from TGA/DSC fits at reaction temperature, as in the paper, and the solid `c_p` are constants, so the correction would be about as uncertain as `heatOfReaction` itself. Hence the rule to give the value at reaction temperature ([#212](https://github.com/trymarz/porousGasificationFoam/issues/212)). The shift is not small; how large, and which temperature a constant belongs to: [heat of reaction → temperature dependence](heat-of-reaction.md#temperature-dependence). A per-species correction that reaches both phases is a parked plan ([#105](https://github.com/trymarz/porousGasificationFoam/issues/105), open).

</details>

<details>
<summary>Reference temperatures: the gas from 298.15 K, the solid from 0 K</summary>

The gas `h_i` counts from 298.15 K, the solid `H` from 0 K. The offset is absorbed in `heatOfReaction` (it is defined at `T_s`) or, in enthalpy mode, in the `−c_p,k T_std` term of the solid `h_k(T)`; no temperature depends on it. It cancels exactly only for constant `c_p` ([#173](https://github.com/trymarz/porousGasificationFoam/issues/173)).

</details>

Two pages take this further, in order. [Reaction energy: absolute and sensible books](theory-reaction-energy.md) explains where the hatched band's energy comes from and what keeps it from being counted twice or not at all, in both modes, with two reactions worked to scale and a map of which code keeps which part of the books. [Heat of reaction](heat-of-reaction.md) then explains the constant of mode `false`: what it means physically and its limits.

##### Radiation

`S_rad` and `S_rad,s` are the radiation sources of the gas and the solid (`porousGasificationFoam/radiation.H`). The model is set in `radiationProperties` ([keys](case-transport.md#constantradiationproperties)); with `none` both are zero.

With `heterogeneousP1`, PGF solves the P1 equation for the incident radiation `G`. The gas and the solid each absorb from it and emit at their own temperature:

$$
\begin{aligned}
S_{\mathrm{rad}} &= a\,\bigl(G - 4\sigma T_g^4\bigr) - E \\
S_{\mathrm{rad},s} &= a_s\,\bigl(G - 4\sigma T_s^4\bigr)
\end{aligned}
$$

- `a` is the gas absorption coefficient, and `E` an extra constant sink, zero unless you mean to remove heat.
- `a_s` is the solid's absorption coefficient: `as` in every cell with more than trace solid, plus `borderAs` in cells at the edge of the bed, scaled by the thickness `borderL` of the surface layer over the cell size.
- The solid absorbs and emits only in [connected cells](#solid-regimes); elsewhere `S_rad,s` is zero.

The same emission terms feed the `G` equation, so a gas or solid at `G = 4σT⁴` has no net source. Source: `radiation/heterogeneousP1/heterogeneousP1.C:363` (solid, `G`) and `:403` (gas).

<details>
<summary><code>heterogeneousMeanTemp</code>: the solid's edge sees the walls</summary>

`heterogeneousMeanTemp` solves no equation for `G`. The gas gets no radiation source (`S_rad = 0`). The solid in connected cells at the edge of the bed exchanges radiation with the walls, at `T_w`, the area-weighted mean temperature of the `wall` patches:

$$
S_{\mathrm{rad},s} = 4\,a_b\,\sigma\bigl(T_w^4 - T_s^4\bigr)
$$

Here `a_b` is `borderAs`, scaled as for `heterogeneousP1`. A case without a `wall` patch stops with an error. Source: `radiation/heterogeneousMeanTemp/heterogeneousMeanTemp.H:28`.

</details>

---

### Solid

#### Solid motion

No equation solves for the solid velocity `U_s`. It is prescribed in `0/Us` (fixed in time) or, with DEM, interpolated from `UsDEM`, the raw cell mean of the DEM body velocities (`interpolationMode` in `constant/lambdaDict`; [DEM coupling](theory-DEM.md#the-idea)). The solid actually moves with the limited volume flux

$$
\varphi_s = L_f\,(\mathbf{U}_s\cdot\mathbf{S}_f), \qquad 0 \le L_f \le 1
$$

where `S_f` is the face area vector and `L_f` the factor from `solidFluxLimiter`, chosen so no cell gives more solid than it holds or takes more than it has room for. This keeps `Ym` non-negative. Source: `volPyrolysis/solidFluxLimiter/solidFluxLimiter.H:27`.

Room is counted in particle volume. A cell is full when its particles, pores included, fill the packing fraction `φ_p` (`packingFraction`):

$$
\alpha_{app} = \sum_k \frac{\mathrm{Ym}_k}{\rho_{app,k}} \le \varphi_p
$$

This is the measure `lambdaMode apparentVolume` uses, so as wood turns to char and its particles shrink, the cell makes room and more solid flows in. It is a transport rule for the continuous solid fields and holds the same with DEM, whose spheres only reproduce `U_s`. Every case whose solid moves needs `packingFraction` and `rhoApparent` for every specie; a case that starts above the cap stops at start-up ([#520](https://github.com/trymarz/porousGasificationFoam/issues/520); source: `volPyrolysis/solidPacking/solidPacking.H`). The skeletal fraction stays capped by `maxSolidFraction` too.

#### Solid species

They are solved in `SolidSpeciesTransport::solve`, stated at `volPyrolysis/solidSpeciesTransport/solidSpeciesTransport.H:30` (paper Eq. 3a, plus solid advection, which the paper does not have). `Ym_k` is the mass of solid species `k` per m³ of cell. It changes through the solid reactions (`R_k`) and, when the solid moves, through the solid flux `φ_s`:

$$
{\color{blue}\frac{\partial\,\mathrm{Ym}_k}{\partial t}} + {\color{orange}\nabla\cdot(\varphi_s\,\mathrm{Ym}_k)} = {\color{red}R_k}
$$

Within a step the reactions act first: the faces carry `Ym_k + Δt R_k`, the mass the reactions leave, so a species they use up moves nothing and cannot hold the rest of its cell back in the limiter ([#505](https://github.com/trymarz/porousGasificationFoam/issues/505)).

#### Porosity

Porosity is not transported: each step it is derived from the solid mass (`PorosityRecovery::updatePorosity`, `volPyrolysis/porosityRecovery/porosityRecovery.H:31`), so both chemistry and solid motion change it. How nearly empty cells are handled: [Solid step](solid-step.md), stages 9–10.

$$
1-\varepsilon = \sum_k \frac{\mathrm{Ym}_k}{\rho_{s,k}}
$$

<details>
<summary>Why porosity is derived and not transported</summary>

Porosity used to have its own transport equation beside the solid mass. A nonlinear limiter such as SuperBee moves a sharp front in one field differently from the same front in another, so at the edge of a moving bed the two drifted apart: a cell could report pure gas while still holding solid, and `T_s = H/(ρc_p)` then blew up. Every field-wide check stayed green, since neither field was out of range on its own. Deriving `ε` from the mass makes the contradiction impossible, and the two-sided flux limiter keeps the mass itself within bounds ([#53](https://github.com/trymarz/porousGasificationFoam/issues/53)).

</details>

#### Solid energy

It is solved in `SolidEnergy::solve`, after the species step, and stated at `volPyrolysis/solidEnergy/solidEnergy.H:34` (paper Eq. 3c). The solid enthalpy `H = Σₖ Ym_k c_p,k T_s` (`solidH`) is stored, advected with the solid and conducted through it:

$$
{\color{blue}\frac{\partial H}{\partial t}} + {\color{orange}\nabla\cdot\Bigl(\sum_k \varphi_{\mathrm{Ym},k}\,c_{p,k}T_s\Bigr)} - {\color{green}\nabla\cdot\bigl((1-\varepsilon)K_s A\,\nabla T_s\bigr)} = {\color{purple}S_{\mathrm{chem}}} {\color{red}\;-\;Q_{\mathrm{conv}} - Q_{\mathrm{reac},s} + S_{\mathrm{rad},s}}
$$

`A` is the optional `anisotropyK` tensor; `S_chem` is the solid reaction heat (`chemistrySh`), with all participants at `T_s`. The equation is solved for `T_s`; how the storage term handles this step's composition change: [Solid step](solid-step.md), stage 7. Exchange terms and reference temperatures: [Gas–solid exchange](#gassolid-exchange).

#### Solid regimes

Every cell is in one of four *solid regimes*, ordered by its solid volume fraction α = 1 − ε (`volPyrolysis/solidState/solidState.H:31`). The thresholds (`solidRegimes` in `pyrolysisProperties`, [keys](case-solid.md#constantpyrolysisproperties)) are solid fractions; each is the upper bound of the regime below it, included except for the trace bound:

| Regime | Solid fraction | What the solver does |
|---|---|---|
| empty | α = 0 | gas only |
| trace | α < `dispersedAboveSolidFraction` | too little solid to trust its own temperature: `T_s` is the gas temperature |
| dispersed | α ≤ `connectedAboveSolidFraction` | the solid no longer forms a connected matrix: no solid source terms, and the cell may be emptied (`emptyFlippedCells`) |
| connected | α ≤ `maxSolidFraction` | the full model |

The regimes hold at any scale: a cell may be a piece of one pellet, where α counts the pores inside it, or hold many pellets, where α counts the gaps between them too. Only the values are case-specific.

<details>
<summary>What each threshold and option does beyond the table</summary>

- `dispersedAboveSolidFraction` changes results. Below it, `T_s = H/(ρ c_p)` is a ratio of two vanishing numbers whose errors do not shrink with them. `heterogeneousP1` uses the same threshold: only cells above it attenuate radiation as solid.
- `connectedAboveSolidFraction` is also the threshold of the DEM coupling: where the solid is not connected, `lambdaDot` is off and the interpolation models treat the cell as outside the solid.
- `maxSolidFraction` caps the skeletal solid fraction: the solid flux limiter refuses any flux that would carry a cell past it. It must stay below 1, since the gas equations divide by the gas volume. The packing of particles is capped by `packingFraction` ([Solid motion](#solid-motion)), which must lie below it.
- `dispersedSolidTemperature gas` takes the gas temperature in dispersed cells too.
- Setting `T_s` to the gas temperature, in trace cells and with this option in dispersed cells, changes the solid's energy by `ρc_p (T_g − T_s)`, which neither phase books. It is small where the solid has nearly gone, but it has not been measured ([#313](https://github.com/trymarz/porousGasificationFoam/issues/313), open).
- A cell that has just crossed into the connected regime can jump tens of kelvin towards `T_g` in one step. `constCONV` gives a speck of solid the full exchange area, while species transfer scales with the mass ([#305](https://github.com/trymarz/porousGasificationFoam/issues/305), open).

</details>

Where each piece lives in the source, and the order the solver runs them: [code map](code-map.md).

[← Back to the table of contents](README.md)
