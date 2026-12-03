# Theory

This page describes what the solver models: the physics, its assumptions and the equations, checked against the code. Read it to understand what a run computes; the [code map](code-map.md) shows where each piece lives in the source and the order the solver runs them.

The model was first described in [Żuk et al. 2022](https://doi.org/10.1016/j.cpc.2022.108407) (CPC 278, 108407). Its §2.2–2.4 also cover reaction kinetics, diffusive resistance, reaction enthalpies, heat-transfer correlations and the radiation models.

*Where PGF differs from the paper.* In the paper the solid stays in place, and its porosity changes through a chemistry source term. Here the solid can move with the velocity `Us`, and porosity is recomputed each step from the solid mass in the cell. The solid equations below therefore differ from the paper's (3a–3c).

## Model overview

Each cell holds gas and solid in proportions set by the *porosity* `ε` (`porosityF`): `ε = 1` is pure gas, `ε = 0` pure solid, and anything in between is a porous medium.

Gas and solid exchange mass and energy. The solid reactions can consume and produce both solid and gas species, and release or absorb heat; the two phases also exchange heat by convection, and radiation reaches both.

*Momentum goes one way only.* The solid slows the gas through the Darcy–Forchheimer resistance, but the gas does not push the solid, and gas released by the solid brings no momentum with it.

The solid's velocity `U_s` is given in `0/Us` or comes from DEM. The idea and the body size models: [DEM coupling](theory-DEM.md); the exchange step: [DEM exchange](dem-exchange.md).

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

---

### Gas

#### Gas continuity

It is solved in `rhoEqn.H` (paper Eq. 2b).

$$
{\color{blue}\frac{\partial(\varepsilon\rho_g)}{\partial t}} + {\color{orange}\nabla\cdot\varphi_g} = {\color{red}S_\rho}
$$

#### Gas species

They are solved in `YEqn.H` (paper Eq. 2a). Fractions are clipped at 0 and renormalised to sum to 1 after each solve.

$$
{\color{blue}\frac{\partial(\varepsilon\rho_g Y_{g,i})}{\partial t}} + {\color{orange}\nabla\cdot(\varphi_g Y_{g,i})} - {\color{green}\nabla\cdot(\mu_{\mathrm{eff}}\nabla Y_{g,i})} = {\color{purple}\varepsilon R_{\mathrm{hom},i}} + {\color{red}S_{\rho,i}}
$$

`R_hom,i` is the gas-phase reaction rate per unit gas volume, hence the `ε`. The interface sources `S_ρ` and `S_ρ,i` are per unit total volume and carry none.

#### Gas momentum

It is solved in `UEqn.H`, with the resistance from `fieldPorosityModel` (paper Eq. 2d).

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

It is solved in `EEqn.H` (paper Eq. 2c), for sensible enthalpy `h_g` or internal energy, depending on the thermo type. `K` is kinetic energy.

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

Solved for internal energy `e`, the pressure work `− ε ∂p/∂t` becomes `∇·(φ_g/ρ_g p) + p ∂ε/∂t` (from `h = e + p/ρ`; see the `EEqn.H` Description).

This branch never ran until [#165](https://github.com/trymarz/porousGasificationFoam/pull/165), since no tutorial solved for `e`, and two of its terms were wrong. Its pressure work divided `φ_g` by `ερ_g`, an interstitial flux `1/ε` too large, and it had no `p ∂ε/∂t`. On `canonical/pyrolysis` its `T` differed from the `h` form's by up to 249 K; after the fix, by 3.3 K, a gap that comes from the `h` form's `∂p/∂t` lagging one step. `canonical/pyrolysisE` and `canonical/darcyE` now check the `e` form against the `h` form.

</details>

<details>
<summary>Which terms carry <code>ε</code>, and why</summary>

A term carries `ε` when it is defined per unit gas volume, and none when it is per unit total volume:

- **Per gas volume, so `× ε`:** the storage terms, the gas reaction rate `R_hom,i` and its heat `Q̇_chem`, and the pressure work.
- **Per total volume, so no `ε`:** the fluxes `φ_g` (built on the superficial `U_g`) and every exchange source `S_ρ`, `S_ρ,i`, `Q_conv`, `Q_prod`, `Q_reac`, `S_rad`. The solid chemistry already returns them per m³ of cell.

Each rule was once broken, and each fix showed up as a mass or energy budget that would not close:

- `S_ρ` had an extra `(1 − ε)` in continuity and the pressure equation, though not in the species. In a sealed box the gas gained only 52 % of the mass the solid lost ([#114](https://github.com/trymarz/porousGasificationFoam/issues/114), fixed in [#125](https://github.com/trymarz/porousGasificationFoam/issues/125)).
- `R_hom,i` had no `ε`, so in porous cells the species reacted at `1/ε` times the rate the heat release implied ([#226](https://github.com/trymarz/porousGasificationFoam/issues/226)).
- The pressure work had no `ε`, so at `ε = 0.4` it was 2.5 times too strong ([#132](https://github.com/trymarz/porousGasificationFoam/issues/132)).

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

What each rate is normalised by, how it is split among species and which quantities stay fixed while the ODE is integrated: the `Description` at the top of `ODESolidHeterogeneousChemistryModel.H` ([#209](https://github.com/trymarz/porousGasificationFoam/issues/209); paper Eq. 4–6, 10, 12).

Inside the step the rates follow the ODE's own state, so a reactant that runs out stops reacting before the step ends. Until [#209](https://github.com/trymarz/porousGasificationFoam/issues/209) they read the step-start fields instead, so nothing slowed the consumption, and with `diffusionLimitedReactions false` the char gasification tutorial stalled for hundreds of seconds of CPU per step ([#200](https://github.com/trymarz/porousGasificationFoam/issues/200)).

</details>

#### Solid reaction rates

Each solid reaction's rate is defined per kg of its solid substrate (Żuk et al. 2022, Eq. 4–5), and every coefficient is a mass per kg of that substrate. In `hem = 0.6 CH4 + 0.4 char`, 1 kg of hem gives 0.4 kg of char. So:

- **A lone solid substrate's coefficient has no effect.** `2 wood = 2 tar` behaves like `wood = tar`. The solver warns about it at start-up when the reaction has no gas reactant. To split one solid among competing branches, give each branch its own reaction and put the branch fraction into its `A`.
- **Gas substrates count per kg of solid too** (Eq. 6). In `char + 1.33 O2 = 2.33 CO`, each kg of char consumed takes 1.33 kg of O₂ and gives 2.33 kg of CO, and `heatOfReaction` is per kg of char.

<details>
<summary>How this convention was settled, and inputs written before it</summary>

The paper defines every rate per kg of solid substrate, and the code now follows it exactly. Two departures were tried and dropped:

- **Gas reactants in the divisor.** Until [#201](https://github.com/trymarz/porousGasificationFoam/issues/201) the code divided each rate by the sum of the solid *and* gas coefficients, so every reaction with a gas reactant ran that many times slower than Eq. 6. The tutorials had been tuned to it. The fix rescaled their inputs (`A → A/Σ`, `heatOfReaction → heatOfReaction·Σ`), so their results did not change. Old inputs need the same rescale: [case guide → reaction inputs from before #201](case-guide.md#reaction-inputs-from-before-201).
- **A lone solid coefficient that scales the rate.** It was merged and reverted, because it broke the per-kg convention that the inputs assume ([#92](https://github.com/trymarz/porousGasificationFoam/issues/92)); the start-up warning came instead. A mass-based extent of reaction, in which `2 wood = 2 tar` would run twice as fast, is parked as a possible opt-in ([#204](https://github.com/trymarz/porousGasificationFoam/issues/204), open).

</details>

<details>
<summary>The diffusion limit, and how it departs from the paper's Eq. 10</summary>

With `diffusionLimitedReactions`, each gas reactant's resistance in Eq. 10, 1/Ω_diff, is multiplied by its mass coefficient (ξ_a/Σ, e.g. 1.33 for O₂ above). At the diffusion limit the reactant consumed then equals what Eq. 9 delivers.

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

With `frozenTemperature` (formerly `equilibrium`, in `pyrolysisCoeffs`) no energy equation is solved at all: both temperatures stay at their initial values, each phase its own, and all these terms are zero.

##### Convection

$Q_{\mathrm{conv}} = h_v\,(T_s - T_g)$, where `h_v` [W/m³/K] is the volumetric heat transfer coefficient from the model chosen in `heatTransferProperties`; it is zero where there is no solid. With `subintegrateHeatTransfer` the code uses the exact two-temperature relaxation over the step instead, which stays stable for large `h_v`.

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

Most tutorials switch it on; `canonical/noSubintegration` tests the plain form. Source: `GasSolidHeatExchange::relaxedGasTemperatureChange`.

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

`Q_prod` and `Q_reac` go into the gas energy equation; both are `h` even when the gas solves for `e`, since entering mass brings its flow work. `Q_reac,s` is taken from the solid energy equation.

<details>
<summary>Why the solid has no term for its gas products</summary>

The solid's storage terms use the pre-reaction mass, and `H` is then stored on the mass that remains. Together they equal $\frac{dH}{dt} - \sum_k R_k c_{p,k} T_s$, so the converted solid leaves with its sensible heat at `T_s`. An explicit term would count it twice.

Without this the heat of the converted mass stays behind. 100 kg/m³ of solid at 600 K that turns 1 kg/m³ into gas would read `T_s = 600 · 100/99 ≈ 606 K` with no heat added; repeated every step, `T_s` runs away ([#98](https://github.com/trymarz/porousGasificationFoam/issues/98)).

</details>

<details>
<summary>Why the mass enters at the donor's temperature</summary>

The gas energy equation is conservative: it solves for the energy in the cell, `ερ_g h_g` (`fvm::ddt(porosityRho, he) + fvm::div(phi, he)`, `EEqn.H`). Mass added by `S_ρ` without a matching energy source would arrive with `h = 0`, which for sensible enthalpy is 298.15 K. That was the case before [#213](https://github.com/trymarz/porousGasificationFoam/issues/213); the old `heatUpGas` term only partly corrected it. It was most of the gap between `macroTGA_879K` and the paper: the mass left at 160 s went from 0.497 to 0.375 of the initial mass, against the paper's 0.370 ([#212](https://github.com/trymarz/porousGasificationFoam/issues/212)).

The alternative, adding the gas at `T_g` with the local mixture's enthalpy, was rejected. It agrees with the donor rule only to first order in `T_s − T_g`, and it uses the mixture's `c_p` instead of each released species' own.

In the non-conservative form, `ρ_g Dh_g/Dt`, the same omission is silent: new mass takes the cell's `h`, as if born at `T_g`. OpenFOAM's compressible solvers (`rhoPimpleFoam`, `reactingFoam`) use the conservative form too.

</details>

##### Reaction heat

The reaction heat is booked once, in the solid, as `S_chem`, with every participant at `T_s`. `solidReactionEnergyFromEnthalpy` in `chemistryProperties` (default `true`) picks how it is computed:

- `true`: from the enthalpies of all participants at `T_s`, with `h_a,i` the gas absolute enthalpy (formation plus sensible):

    $$
    S_{\mathrm{chem}} = -\sum_k R_k\,h_k(T_s) - \sum_i S_{\rho,i}\,h_{a,i}(T_s)
    $$

    Then $S_{\mathrm{chem}} - Q_{\mathrm{reac},s}$ is the solid's open-system balance, with gas reactants in at `T_g` and products out at `T_s`; `Q_reac,s` only splits it into two terms.

- `false`: each reaction's `heatOfReaction` times its rate. `heatOfReaction` must then be the heat of reaction with all participants at `T_s`; `Q_reac,s` is what brings the gas reactants there. It is a constant, not corrected with temperature, so give the value at reaction temperature (e.g. from a TGA/DSC fit), not a 298 K standard value.

<details>
<summary>Why <code>heatOfReaction</code> is not corrected with temperature</summary>

A Kirchhoff correction would shift `heatOfReaction` by `Δc_p (T_s − T_ref)`. The values users give come from TGA/DSC fits at reaction temperature, as in the paper, and the solid `c_p` are constants, so the correction would be about as uncertain as `heatOfReaction` itself. It is not small: for the wood reactions of `macroTGA` it is about −3·10⁵ J/kg between 298 K and 700 K. Hence the rule to give the value at reaction temperature ([#212](https://github.com/trymarz/porousGasificationFoam/issues/212)). A per-species correction that reaches both phases is a parked plan ([#105](https://github.com/trymarz/porousGasificationFoam/issues/105), open).

</details>

The figure puts these terms together. Picture the reaction in an interface between gas and solid that holds nothing: whatever mass and energy enter it also leave it. Gas reactants come down from the gas at `T_g`; heat and solid reactants come up from the solid. In step 1 that heat warms the gas reactants to `T_s`. In step 2 the reaction turns all reactants into gas and solid products at `T_s` and gives its heat to the solid. The gas products then go up to the gas, the solid products and the heat down to the solid. Each band's width stands for the energy it carries. The species bands carry sensible enthalpy, as the code does, so they balance only with one more band: the hatched one, the chemical enthalpy the reaction turns into sensible enthalpy where it happens. It is a source, not a flow; it crosses no boundary.

![A solid reaction as an interface that holds nothing: the solid warms the gas reactants (step 1), then the reaction turns all reactants into products and heat (step 2); a hatched source, the chemical enthalpy turned sensible, closes the balance](img/solid-reaction-energy.svg)

In char oxidation, C + ½O₂ → CO, O₂ is the gas reactant, C the solid reactant and CO the gas product. By Hess's law the direct route from O₂ at `T_g` to CO at `T_s` gives the same total; the code books it in steps so that each has one sender and one receiver.

<details>
<summary>Reference temperatures: the gas from 298.15 K, the solid from 0 K</summary>

The gas `h_i` counts from 298.15 K, the solid `H` from 0 K. The offset is absorbed in `heatOfReaction` (it is defined at `T_s`) or, in enthalpy mode, in the `−c_p,k T_std` term of the solid `h_k(T)`; no temperature depends on it. It cancels exactly only for constant `c_p` ([#173](https://github.com/trymarz/porousGasificationFoam/issues/173)).

</details>

##### Chemical energy, booked once

The hatched band in the figure raises two questions. Where is the energy of the chemical bonds before the reaction releases it? And what makes sure it is counted once, not twice or not at all? This part answers them in small steps, each in its own box: three kinds of enthalpy and where their zero lies; two reactions, each drawn in two sets of books, to scale and with real numbers; the one rule that keeps the books right; and how PGF's code keeps them. The boxes are meant to be read in order, but each one stands on its own.

**Three enthalpies.** A species' *sensible* enthalpy is the heat that warmed it. Its *formation* enthalpy is the energy in its chemical bonds, counted from its elements. Their sum, the *absolute* enthalpy, is all the energy the species carries. A model can let each species carry its absolute enthalpy, or only its sensible one. These are the two sets of books.

<details>
<summary>Sensible, formation and absolute enthalpy</summary>

The *sensible enthalpy* of species `i` is the heat that warms it from the standard temperature, 298.15 K, to `T` without changing it chemically:

$$
h_{s,i}(T) = \int_{298.15\,\mathrm{K}}^{T} c_{p,i}\,dT'
$$

The *formation enthalpy* `Δh_f,i` is the heat taken in when one mole of `i` forms from its elements, all at 298.15 K and 1 bar. Elements in their standard state (graphite, O₂) have `Δh_f = 0` by definition. CO has −110.5 kJ/mol: forming it from graphite and O₂ releases 110.5 kJ per mol.

The *absolute enthalpy* is the sum of the two, $h_{a,i}(T) = \Delta h_{f,i} + h_{s,i}(T)$. It depends only on the species and its state, never on the reaction that made it. So the first law for any open system needs no reaction term: what flows in equals what flows out,

$$
\sum_{\mathrm{in}} \dot n_i\,h_{a,i}(T_{\mathrm{in}}) + \sum Q_{\mathrm{in}} = \sum_{\mathrm{out}} \dot n_i\,h_{a,i}(T_{\mathrm{out}}) + \sum Q_{\mathrm{out}}
$$

The reaction heat follows from the difference of states; the chemistry is inside each `h_a`.

</details>

<details>
<summary>Where the zero lies: elements, or heating values</summary>

Only differences of enthalpy are measured, so the zero is a choice, a *gauge*. One constant per element can be added to every species' `h_a` without changing any balance, since a reaction keeps every atom it starts with. A constant per species cannot: that would change the reaction heat.

The thermodynamic tables put the elements at zero, and so does PGF: the gas formation enthalpies come from the JANAF data, so a solid's `Hf` must be counted from the elements at 298.15 K too.

The figures below use another gauge, only to draw: they put the products of complete combustion at zero, CO₂ and O₂ here (and H₂O(l) for fuels with hydrogen). This adds 393.5 kJ to each C atom, so every species' chemical part becomes its *heating value*, the heat its complete combustion releases: 393.5 kJ/mol for C, 283.0 for CO, 0 for O₂ and CO₂. The physics is the same in both gauges; in this one every band is positive and can be drawn.

</details>

**Example 1: char burns to CO.** C(s) + ½O₂ → CO releases heat and leaves no solid behind. The boxes follow one mole of carbon through the interface, first in absolute and then in sensible enthalpy, and then compare the two.

<details>
<summary>The data: NIST-JANAF values for C + ½O₂ → CO</summary>

Per mol of C, with the gas at `T_g` = 1000 K and the solid at `T_s` = 1200 K. The data are from the NIST-JANAF tables (graphite, O₂, CO, CO₂), in kJ, rounded to 0.1 kJ so the printed sums close. Graphite stands in for char: PGF's char is a solid with a constant `c_p` and a user-given `Hf`, so the code's values differ.

| | ½ O₂ at `T_g` | ½ O₂ at `T_s` | C(s) at `T_s` | CO at `T_s` |
|---|---|---|---|---|
| Sensible enthalpy, `h_s` | 11.4 | 14.9 | 16.2 | 28.4 |
| Formation enthalpy, `Δh_f` | 0 | 0 | 0 | −110.5 |
| Heating value | 0 | 0 | 393.5 | 283.0 |

</details>

<details>
<summary>In absolute enthalpy: the bands balance by themselves</summary>

[![C(s) + ½O₂ → CO in absolute enthalpy, kJ per mol C: every band carries its species' whole enthalpy, chemical part hatched, and the bands in equal the bands out](img/solid-reaction-energy-absolute.svg)](img/solid-reaction-energy-absolute.svg "Open full size")

A band's width is the enthalpy it carries. Green is gas, brown is solid, gold is heat; the hatched part of a band is its chemical part (its heating value), the plain part its sensible part. Node 1 warms the O₂ from `T_g` to `T_s` with heat taken from the solid: 11.4 + 3.5 = 14.9. Node 2 is the reaction at `T_s`. The interface holds nothing, so at each node and overall the bands in equal the bands out:

$$
\underbrace{11.4}_{\text{O}_2} + \underbrace{3.5}_{Q_{\mathrm{reac},s}} + \underbrace{393.5 + 16.2}_{\text{C}} \;=\; 424.6 \;=\; \underbrace{283.0 + 28.4}_{\text{CO}} + \underbrace{113.2}_{S_{\mathrm{chem}}}
$$

Of the 393.5 kJ of chemical energy in the carbon, 283.0 stay in the CO and 110.5 turn into heat.

</details>

<details>
<summary>In sensible enthalpy: a source closes the balance</summary>

Here each species carries only `h_s`. The chemical energy is then in no band, and the balance closes only with a source:

$$
\sum_{\mathrm{in}} \dot n_i\,h_{s,i}(T_{\mathrm{in}}) + \sum Q_{\mathrm{in}} \;-\; \dot r \sum_i \nu_i\,\Delta h_{f,i} = \sum_{\mathrm{out}} \dot n_i\,h_{s,i}(T_{\mathrm{out}}) + \sum Q_{\mathrm{out}}
$$

`ν_i` is the stoichiometric coefficient, positive for products and negative for reactants, and `ṙ` the reaction rate; the figures use 1 mol of C reacted. For this reaction $-\sum_i \nu_i \Delta h_{f,i} = -(-110.5 - 0 - 0) = 110.5$. This source crosses no boundary: it is chemical enthalpy turned into sensible enthalpy where the reaction happens. It needs no gauge either, because the constant per element cancels in $\sum_i \nu_i$.

[![C(s) + ½O₂ → CO in sensible enthalpy, kJ per mol C: the species carry only their sensible enthalpy, and the source −Σν Δh_f, which is not a flow, closes the balance](img/solid-reaction-energy-sensible.svg)](img/solid-reaction-energy-sensible.svg "Open full size")

The purple band is the source; it enters node 2 from nowhere. The balance:

$$
\underbrace{11.4}_{\text{O}_2} + \underbrace{3.5}_{Q_{\mathrm{reac},s}} + \underbrace{16.2}_{\text{C}} + \underbrace{110.5}_{-\sum\nu\Delta h_f} \;=\; 141.6 \;=\; \underbrace{28.4}_{\text{CO}} + \underbrace{113.2}_{S_{\mathrm{chem}}}
$$

The two figures are drawn to different scales, 0.3 and 1.2 px per kJ, so that the thin bands stay visible, and no band is drawn thinner than 3 px; the numbers, not the widths, compare across them.

</details>

<details>
<summary>What both books agree on: the heats, Kirchhoff's law, the split at <code>T_s</code></summary>

**The heats.** Every heat and every temperature is the same: `Q_reac,s` = 3.5 and `S_chem` = 113.2 in both figures. A heat is a difference of enthalpies, so neither the gauge nor the choice of books changes it. The reaction heat at `T_s` comes out the same both ways:

- In absolute enthalpy, reactants minus products at `T_s`: $S_{\mathrm{chem}} = -\Delta H_r(T_s) = (393.5 + 16.2 + 14.9) - (283.0 + 28.4) = 113.2$.
- In sensible enthalpy, the source plus the sensible heat the reactants bring, minus what the products take away: $110.5 + (16.2 + 14.9) - 28.4 = 113.2$. This is *Kirchhoff's law*, $\Delta H_r(T_s) = \Delta H_r(298.15\,\mathrm{K}) + \int_{298.15\,\mathrm{K}}^{T_s} \Delta c_p\,dT = -110.5 - 2.7$.

**What differs** is only what a species band carries. "The bands in equal the bands out" holds for the species and heat bands alone only in absolute enthalpy; in sensible enthalpy it needs the source. A figure or an equation is exact only if it says which books it keeps, and in sensible books it shows the source.

**The split at `T_s`.** Steps 1 and 2 split the interface at `T_s`; Hess's law makes the total independent of the path. The solid's net gain, `S_chem − Q_reac,s` = 113.2 − 3.5 = 109.7, equals the open-system balance with each stream at its own temperature: what flows in, O₂ at `T_g` and C at `T_s`, minus what flows out, CO at `T_s`: (11.4 + 393.5 + 16.2) − (283.0 + 28.4) = 109.7. Another split temperature would move heat between `Q_reac,s` and `S_chem`, never change their difference.

</details>

**Example 2: char gasified by CO₂.** Char + CO₂ → 2 CO + ash differs from the first example in two ways. It takes heat in instead of giving it out, so the source becomes a sink. And it leaves a solid product, the ash, which passes through the reaction unchanged, provided the char's `Hf` is given to match.

<details>
<summary>The data: char with 10% ash</summary>

Char is taken as 0.9 C + 0.1 ash by mass, so each mol of C (12.011 g) comes with 1.335 g of ash. The ash is inert, with an assumed `c_p` = 1 kJ/(kg·K); its value cancels from every balance. Gas at `T_g` = 1000 K, solid at `T_s` = 1200 K, kJ per mol of C, NIST-JANAF data rounded to 0.1 per molecule; the 2 CO column is twice the rounded CO value, so that the printed sums close:

| | CO₂ at `T_g` | CO₂ at `T_s` | C in char at `T_s` | ash at `T_s` | 2 CO at `T_s` |
|---|---|---|---|---|---|
| Sensible enthalpy, `h_s` | 33.4 | 44.5 | 16.2 | 1.2 | 56.8 |
| Formation enthalpy, `Δh_f` | −393.5 | −393.5 | 0 | any, unchanged | −221.0 |
| Heating value | 0 | 0 | 393.5 | 0 | 566.0 |

At 298.15 K the reaction takes in $\Delta H_r = \sum_i \nu_i \Delta h_{f,i} = -221.0 - (-393.5) = +172.5$ kJ: it is endothermic, the Boudouard reaction.

</details>

<details>
<summary>In absolute enthalpy: the solid pays for the reaction</summary>

[![char + CO₂ → 2 CO + ash in absolute enthalpy, kJ per mol C: the solid gives heat to the reaction, the ash passes through, and the bands in equal the bands out](img/solid-reaction-energy-boudouard-absolute.svg)](img/solid-reaction-energy-boudouard-absolute.svg "Open full size")

The figure reads like the first example's: a band's width is the enthalpy it carries; green is gas, brown is solid, gold is heat; the hatched part of a band is its chemical part (its heating value). Node 1 warms the CO₂ to `T_s` with 11.1 from the solid: 33.4 + 11.1 = 44.5. The reaction at node 2 needs more energy than its reactants bring, so the heat band now runs the other way, from the solid into the reaction: $-S_{\mathrm{chem}} = \Delta H_r(T_s) = (566.0 + 56.8) - (393.5 + 16.2 + 44.5) = 168.6$. The ash enters with 1.2 and leaves with 1.2. In equals out:

$$
\underbrace{33.4}_{\text{CO}_2} + \underbrace{11.1}_{Q_{\mathrm{reac},s}} + \underbrace{393.5 + 16.2}_{\text{C}} + \underbrace{1.2}_{\text{ash}} + \underbrace{168.6}_{-S_{\mathrm{chem}}} \;=\; 624.0 \;=\; \underbrace{566.0 + 56.8}_{2\,\text{CO}} + \underbrace{1.2}_{\text{ash}}
$$

The carbon's 393.5 kJ of chemical energy all go into the CO, and 172.5 of sensible enthalpy join them, 168.6 of it the solid's heat and 3.9 the surplus the reactants bring: two CO hold 566.0.

</details>

<details>
<summary>In sensible enthalpy: the source turns into a sink</summary>

[![char + CO₂ → 2 CO + ash in sensible enthalpy, kJ per mol C: the heat from the solid ends mostly in a sink, the sum of ν Δh_f, which is not a flow](img/solid-reaction-energy-boudouard-sensible.svg)](img/solid-reaction-energy-boudouard-sensible.svg "Open full size")

The term $-\sum_i \nu_i \Delta h_{f,i}$ is now −172.5: sensible enthalpy turned into chemical enthalpy. The figure draws it as a purple band that leaves node 2 into nowhere, the mirror of the first example's source. The balance:

$$
\underbrace{33.4}_{\text{CO}_2} + \underbrace{11.1}_{Q_{\mathrm{reac},s}} + \underbrace{16.2}_{\text{C}} + \underbrace{1.2}_{\text{ash}} + \underbrace{168.6}_{-S_{\mathrm{chem}}} \;=\; 230.5 \;=\; \underbrace{56.8}_{2\,\text{CO}} + \underbrace{1.2}_{\text{ash}} + \underbrace{172.5}_{\sum\nu\Delta h_f}
$$

Kirchhoff's law gives the same heat as the absolute books: $\Delta H_r(T_s) = 172.5 + (56.8 - 16.2 - 44.5) = 172.5 - 3.9 = 168.6$. The solid loses `−S_chem + Q_reac,s` = 168.6 + 11.1 = 179.7 in all, which is again the open-system balance with each stream at its own temperature: (566.0 + 56.8 + 1.2) − (33.4 + 393.5 + 16.2 + 1.2) = 179.7.

Per kg of char: 1 kg char + 3.298 kg CO₂ → 4.198 kg CO + 0.1 kg ash, and the sink is 12.9 MJ, which is (1 − 0.1) times the reaction's 14.36 MJ per kg of carbon reacted.

The two figures are drawn to different scales, 0.25 and 1.0 px per kJ; bands thinner than 3 px (the ash, and `Q_reac,s` in the absolute figure) are drawn 3 px wide.

</details>

<details>
<summary>Ash passes through only if the char's <code>Hf</code> says so</summary>

The ash's formation enthalpy is the same before and after the reaction, so it cancels, but only if the char's `Hf` contains it. Per kg, with an ash fraction `x`:

$$
H_{f,\mathrm{char}} = (1-x)\,H_{f,\mathrm{C}} + x\,H_{f,\mathrm{ash}}
$$

Break the rule and the ash's formation enthalpy turns into heat. Take an ash like SiO₂, −15.16 MJ/kg, but give the char `Hf` = 0, as if it were pure carbon. In enthalpy mode the reaction then finds 0.1 × 15.16 = 1.52 MJ per kg char that is not there: the sink of 12.9 MJ/kg shrinks by 12%. Any ash `Hf` is fine, as long as the char's `Hf` is built from the same one.

The heat capacity is a separate, smaller matter. PGF gives the char one `c_p`, so its sensible enthalpy need not equal $(1-x)\,h_{s,\mathrm{C}} + x\,h_{s,\mathrm{ash}}$. Kirchhoff's correction then gains $x\,h_{s,\mathrm{ash}} - \bigl[h_{s,\mathrm{char}} - (1-x)\,h_{s,\mathrm{C}}\bigr]$. That is a choice of how the heat capacity is modelled, not a gap in the energy balance.

</details>

**One rule: each chemical energy is booked once.** The reaction that destroys a species releases its chemical energy; the reaction that makes it takes it. In between, the energy travels with the species, booked or not.

<details>
<summary>Where the CO's chemical energy goes</summary>

In the first example's sensible figure the CO leaves with 28.4; its 283.0 are not drawn, but they are not lost. They travel unbooked with the CO until a gas reaction, CO + ½O₂ → CO₂, releases them as its own source, $-\sum_i \nu_i \Delta h_{f,i} = -(-393.5 + 110.5) = 283.0$. Over both reactions the sources add up to 110.5 + 283.0 = 393.5, the heating value of carbon.

The second example shows the same from the other side. The CO's 566.0 are carbon's 393.5 plus the 172.5 the sink took from sensible enthalpy, mostly the solid's heat: 566.0 − 172.5 = 393.5. When the CO burns later, the gas gets both back.

</details>

<details>
<summary>Two ways to break the rule: counted twice, fixed twice</summary>

- **Counted twice.** Booking carbon's full heating value, 393.5, as the heat of C + ½O₂ → CO, while the gas then also burns the CO for 283.0, releases 676.5 kJ from a fuel that holds 393.5.
- **Fixed twice.** A given `heatOfReaction` is not a second source of energy: it defines the solid's `Δh_f`, as the value for which it equals $\sum_i \nu_i h_{a,i}$ at `T_s`, that is $\sum_i \nu_i \Delta h_{f,i}$ plus the Kirchhoff shift (with `ν_i` in kg per kg of substrate, since `heatOfReaction` is per kg). Energy is made or lost from nothing only when the same solid's `Δh_f` is fixed a second time and the two disagree: by another reaction of that solid with a different heat, or by its `Hf` when `solidReactionEnergyFromEnthalpy` is switched. The heat released from fuel to CO₂ then differs from the fuel's heating value by the mismatch.

How to give `Hf` and `heatOfReaction` so that neither happens: [case guide → consistent `Hf` and `heatOfReaction`](case-guide.md#consistent-hf-and-heatofreaction).

</details>

**In PGF's code.** The code keeps sensible books in both phases. Each reaction's source enters where the reaction happens: a gas reaction's in the gas energy equation, a solid reaction's in `S_chem`.

<details>
<summary>Which code keeps which part of the books</summary>

| Part of the books | What the code does | Where |
|---|---|---|
| Gas species | carry sensible enthalpy `h_s`; mass crossing the interface brings it at the donor's temperature | `EEqn.H`; `GasSolidHeatExchange` |
| Gas reactions | add the source $-\sum_i \nu_i \Delta h_{f,i}$, from each species' formation enthalpy | OpenFOAM's `Qdot`, added in `EEqn.H` |
| Solid species | carry `c_p T_s`, counted from 0 K, in the solid's storage; converted mass leaves with it | `SolidEnergy` |
| Warming gas reactants | `Q_reac,s`, taken from the solid | `GasSolidHeatExchange`; `SolidEnergy::solidSources` |
| Solid reaction, `solidReactionEnergyFromEnthalpy true` | `S_chem` from the absolute enthalpies of all participants at `T_s`: the solid's $c_p (T - T_{\mathrm{std}}) + H_f$ and the gas's `Ha` | `ODESolidHeterogeneousChemistryModel::Sh`; `constSolidThermo::h` |
| Solid reaction, `false` | `S_chem` = −rate × `heatOfReaction`, integrated with the species in the same ODE step | `ODESolidHeterogeneousChemistryModel` (its heat equation), `::Sh` |

In enthalpy mode the code computes `S_chem` with absolute enthalpies, as in the absolute figures, and hands it to the solid as one heat; the species then move on in sensible books. Both give the same heat, as the box on what both books agree on shows. The gas products enter the gas with `h_s` only, so their chemical energy waits for a gas reaction to release it, as the rule asks.

</details>

Sources: NIST-JANAF Thermochemical Tables, <https://janaf.nist.gov>; S. R. Turns, *An Introduction to Combustion*, ch. 2 (formation enthalpy, heat of reaction, heating values); T. Poinsot and D. Veynante, *Theoretical and Numerical Combustion*, ch. 1 (energy equations in absolute and in sensible enthalpy).

##### Radiation

`S_rad` and `S_rad,s` are the radiation sources of the gas and the solid (`radiation.H`). The model is set in `radiationProperties` ([keys](case-transport.md#constantradiationproperties)); with `none` both are zero.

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

The same emission terms feed the `G` equation, so a gas or solid at `G = 4σT⁴` has no net source.

<details>
<summary><code>heterogeneousMeanTemp</code>: the solid's edge sees the walls</summary>

`heterogeneousMeanTemp` solves no equation for `G`. The gas gets no radiation source (`S_rad = 0`). The solid in connected cells at the edge of the bed exchanges radiation with the walls, at `T_w`, the area-weighted mean temperature of the `wall` patches:

$$
S_{\mathrm{rad},s} = 4\,a_b\,\sigma\bigl(T_w^4 - T_s^4\bigr)
$$

Here `a_b` is `borderAs`, scaled as for `heterogeneousP1`. A case without a `wall` patch stops with an error.

</details>

---

### Solid

#### Solid motion

No equation solves for the solid velocity `U_s`. It is prescribed in `0/Us` (fixed in time) or, with DEM, interpolated from `UsDEM`, the raw cell mean of the DEM body velocities (`interpolationMode` in `constant/lambdaDict`; [DEM coupling](theory-DEM.md#the-idea)). The solid actually moves with the limited volume flux

$$
\varphi_s = L_f\,(\mathbf{U}_s\cdot\mathbf{S}_f), \qquad 0 \le L_f \le 1
$$

where `S_f` is the face area vector and `L_f` the factor from `solidFluxLimiter`, chosen so no cell gives more solid than it holds or takes more than it has room for. This keeps `Ym` non-negative.

#### Solid species

They are solved in `SolidSpeciesTransport::solve` (paper Eq. 3a, plus solid advection, which the paper does not have). `Ym_k` is the mass of solid species `k` per m³ of cell. It changes through the solid reactions (`R_k`) and, when the solid moves, through the solid flux `φ_s`:

$$
{\color{blue}\frac{\partial\,\mathrm{Ym}_k}{\partial t}} + {\color{orange}\nabla\cdot(\varphi_s\,\mathrm{Ym}_k)} = {\color{red}R_k}
$$

#### Porosity

Porosity is not transported: each step it is derived from the solid mass (`PorosityRecovery::updatePorosity`), so both chemistry and solid motion change it. How nearly empty cells are handled: [Solid step](solid-step.md), stages 9–10.

$$
1-\varepsilon = \sum_k \frac{\mathrm{Ym}_k}{\rho_{s,k}}
$$

<details>
<summary>Why porosity is derived and not transported</summary>

Porosity used to have its own transport equation beside the solid mass. A nonlinear limiter such as SuperBee moves a sharp front in one field differently from the same front in another, so at the edge of a moving bed the two drifted apart: a cell could report pure gas while still holding solid, and `T_s = H/(ρc_p)` then blew up. Every field-wide check stayed green, since neither field was out of range on its own. Deriving `ε` from the mass makes the contradiction impossible, and the two-sided flux limiter keeps the mass itself within bounds ([#53](https://github.com/trymarz/porousGasificationFoam/issues/53)).

</details>

#### Solid energy

It is solved in `SolidEnergy::solve`, after the species step (paper Eq. 3c). The solid enthalpy `H = Σₖ Ym_k c_p,k T_s` (`solidH`) is stored, advected with the solid and conducted through it:

$$
{\color{blue}\frac{\partial H}{\partial t}} + {\color{orange}\nabla\cdot\Bigl(\sum_k \varphi_{\mathrm{Ym},k}\,c_{p,k}T_s\Bigr)} - {\color{green}\nabla\cdot\bigl((1-\varepsilon)K_s A\,\nabla T_s\bigr)} = {\color{purple}S_{\mathrm{chem}}} {\color{red}\;-\;Q_{\mathrm{conv}} - Q_{\mathrm{reac},s} + S_{\mathrm{rad},s}}
$$

`A` is the optional `anisotropyK` tensor; `S_chem` is the solid reaction heat (`chemistrySh`), with all participants at `T_s`. The equation is solved for `T_s`; how the storage term handles this step's composition change: [Solid step](solid-step.md), stage 7. Exchange terms and reference temperatures: [Gas–solid exchange](#gassolid-exchange).

#### Solid regimes

Every cell is in one of four *solid regimes*, ordered by its solid volume fraction α = 1 − ε. The thresholds (`solidRegimes` in `pyrolysisProperties`, [keys](case-solid.md#constantpyrolysisproperties)) are solid fractions, and each one ends the regime below it:

| Regime | Solid fraction | What the solver does |
|---|---|---|
| empty | α = 0 | gas only |
| trace | α ≤ `dispersedAboveSolidFraction` | too little solid to trust its own temperature: `T_s` is the gas temperature |
| dispersed | α ≤ `connectedAboveSolidFraction` | the solid no longer forms a connected matrix: no solid source terms, and the cell may be emptied (`bedCollapse`, `emptyFlippedCells`) |
| connected | α ≤ `maxSolidFraction` | the full model |

The regimes hold at any scale: a cell may be a piece of one pellet, where α counts the pores inside it, or hold many pellets, where α counts the gaps between them too. Only the values are case-specific.

<details>
<summary>What each threshold and option does beyond the table</summary>

- `dispersedAboveSolidFraction` changes results. Below it, `T_s = H/(ρ c_p)` is a ratio of two vanishing numbers whose errors do not shrink with them. `heterogeneousP1` uses the same threshold: only cells above it attenuate radiation as solid.
- `connectedAboveSolidFraction` is also the threshold of the DEM coupling: where the solid is not connected, `lambdaDot` is off and the interpolation models treat the cell as outside the solid.
- `maxSolidFraction` is the packing cap: the solid flux limiter refuses any flux that would carry a cell past it. It must stay below 1, since the gas equations divide by the gas volume.
- `dispersedSolidTemperature gas` takes the gas temperature in dispersed cells too.
- Setting `T_s` to the gas temperature, in trace cells and with this option in dispersed cells, changes the solid's energy by `ρc_p (T_g − T_s)`, which neither phase books. It is small where the solid has nearly gone, but it has not been measured ([#313](https://github.com/trymarz/porousGasificationFoam/issues/313), open).
- A cell that has just crossed into the connected regime can jump tens of kelvin towards `T_g` in one step. `constCONV` gives a speck of solid the full exchange area, while species transfer scales with the mass ([#305](https://github.com/trymarz/porousGasificationFoam/issues/305), open).

</details>

Where each piece lives in the source, and the order the solver runs them: [code map](code-map.md).

[← Back to the table of contents](README.md)
