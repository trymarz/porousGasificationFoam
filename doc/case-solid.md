# Solid and chemistry files

This page covers the two files that define the solid: what it is made of and how it reacts. The third, the solid model file, is on [its own page](case-pyrolysis.md). It is part of the [case reference](case-reference.md).

Each section has the same parts:

- What the file is for, an example, and its keys with their defaults.
- In the Default column, "Required" means the run stops without the key; a model name means only that model needs it.
- A last line naming a tutorial that uses the file and the source that reads it. Source paths are under `porousGasificationMedia/` unless they start with `porousGasificationFoam/`.

## `constant/solidThermophysicalProperties`

This file lists the solid components and the properties of each pure material. Every case needs it. Each name in `solidComponents` gets a `<name>Coeffs` dictionary here and a `Y<name>` field in `0/`.

`thermoType` picks how the heat capacity $c_p$ and the conductivity $K$ depend on temperature:

| Model | $c_p$ | $K$ |
|---|---|---|
| `constHeterogeneous`: the simplest, enough for most cases | constant | constant |
| `expoHeterogeneous`: each with its own `n0` and `Tref` | `C0·(T/Tref)^n0` | `K0·(T/Tref)^n0` |
| `linearHeterogeneous` | constant | `K0 + A·T` |

`rho` and `rhoApparent` are different densities ([theory → notation](theory.md#notation)), and mixing them up is a common error ([why it matters](case-tips.md#solid-thermophysical-properties-skeletal-density-not-bulk)). Every component needs `rhoApparent` when the case uses one of these:

- `limitApparentVolume on` in [`pyrolysisProperties`](case-pyrolysis.md#constantpyrolysisproperties);
- `lambdaMode apparentVolume` in a DEM case ([`lambdaDict`](case-dem.md#constantlambdadict));
- `resistanceModel Ergun` ([`porosityProperties`](case-transport.md#constantporosityproperties-optional)).

```cpp
thermoType solidMixtureThermo<constHeterogeneous>;   // or expoHeterogeneous, linearHeterogeneous

solidComponents (ash wood);

woodCoeffs              // one per component
{
    // constHeterogeneous
    transport       { K  0.341; }
    thermodynamics  { Cp 1800; Hf -1.04e6; }   // Hf: enthalpy mode only

    // expoHeterogeneous, instead
    // transport       { K0 0.341; n0 0.5; Tref 300; }
    // thermodynamics  { C0 1800;  n0 1;   Tref 300; Hf -1.04e6; }

    // linearHeterogeneous, instead of K
    // transport       { K0 0.2; A 5e-4; }

    density         { rho 1050; rhoApparent 630; }

    kappa       0;
    sigmaS      0;
    emissivity  0;
}

ashCoeffs { ... }
```

In the table, `const`, `expo` and `linear` stand for the three models.

| Key | What it is | Default |
|---|---|---|
| `thermoType` | Property model | required |
| `solidComponents` | Component names | required |
| `K` | Conductivity [W/m/K] | `const` |
| `Cp` | Heat capacity [J/kg/K] | `const`, `linear` |
| `Hf` | Heat of formation [J/kg]; needed only with `solidReactionEnergyFromEnthalpy true`, which stops with an error naming any solid without it | optional |
| `K0` | Conductivity at `Tref`, or at 0 K [W/m/K] | `expo`, `linear` |
| `C0` | Heat capacity at `Tref` [J/kg/K] | `expo` |
| `n0` | Exponent | `expo` |
| `Tref` | Reference temperature [K] | `expo` |
| `A` | Conductivity slope [W/m/K²] | `linear` |
| `rho` | Skeletal density [kg/m³] | required |
| `rhoApparent` | Density of one particle with its pores [kg/m³] | 0; required in the three cases above |
| `kappa` | Radiation absorption | 0 |
| `sigmaS` | Radiation scattering | 0 |
| `emissivity` | Emissivity | 0 |

Example: [`canonical/pyrolysis`](../tutorials/cases/canonical/pyrolysis/constant/solidThermophysicalProperties). Read by [`thermophysicalModels/HGSSolidThermo/`](../porousGasificationMedia/thermophysicalModels/HGSSolidThermo/) (the component list) and [`thermophysicalModels/solid/`](../porousGasificationMedia/thermophysicalModels/solid/) (each component's keys).

## `constant/chemistryProperties`

This file sets the solid chemistry: the gas species the solid exchanges, the solid reactions, and how they are solved. Every case needs it. With `chemistry off` the solid does not react.

**Rates and coefficients.** Rates are per kg of solid substrate, and every coefficient is a mass per kg of solid substrate. [Theory → solid reaction rates](theory-exchange.md#solid-reaction-rates) explains what that means for a coefficient on a lone solid, for gas substrates and under `diffusionLimitedReactions`, which also needs [`specieTransferProperties`](case-transport.md#constantspecietransferproperties).

**Reaction heat.** It comes either from the components' `Hf` or from each reaction's `heatOfReaction`, as `solidReactionEnergyFromEnthalpy` picks ([theory → reaction heat](theory-exchange-energy.md#reaction-heat)). The tutorials mostly set `false`, and [choose a `heatOfReaction`](choose-heat-of-reaction.md) says which value to give.

**Time step.** `solidChemistryTimeStepControl` lets the solid chemistry shorten the time step when `adjustTimeStep` is on; step 1 of the [code map](code-map.md#per-time-step-flow) says what the cap does.

**Gas reactions** are separate from all of this. They go through OpenFOAM's `CombustionModel`, set up by `chemistryType`, `odeCoeffs`, the gas `reactions` and, where a case has one, `constant/combustionProperties`. Their keys are OpenFOAM's, as in its `reactingFoam` tutorials, plus one PGF choice: `method fullJacobian;` in `chemistryType`, for fast reversible reactions.

To let equilibrium cap the flame temperature, make the oxidation and shift steps reversible: [write reversible gas reactions](reversible-gas-reactions.md).

```cpp
chemistry           on;

solidChemistryType
{
    solver              solidOde;
    method              ODESolidHeterogeneousChemistryModel;
    solidThermoType     const<constRad<constThermo<constRho>>>;
}

initialChemicalTimeStep         1e-5;

solidReactionEnergyFromEnthalpy false;
stoichiometricReactions         false;
diffusionLimitedReactions       false;
showRelativeReactionRates       false;
solidChemistryTimeStepControl   false;

solidOdeCoeffs
{
    solver      seulex;
    maxSteps    10000;
}

species (CO N2 O2);

solidReactions
(
    irreversibleSolidArrheniusHeterogeneousReaction
    wood + 1.25 O2 = 0.5 ash + 1.75 CO
    (5.61e9 1.96e4 300 -6.22e6 1.0 1.0)
);
```

The three entries of `solidChemistryType` are required and have only one valid value each, the one shown.

| Key | What it does | Default |
|---|---|---|
| `chemistry` | Turn the solid chemistry on | required |
| `initialChemicalTimeStep` | First chemistry sub-step [s] | required |
| `solidReactionEnergyFromEnthalpy` | `true`: heat from `Hf`; `false`: from `heatOfReaction` | `false` |
| `stoichiometricReactions` | Mass-conserving stoichiometry | `false` |
| `diffusionLimitedReactions` | Limit rates by mass transfer | `false` |
| `showRelativeReactionRates` | Print the relative reaction rates | `false` |
| `solidChemistryTimeStepControl` | Let the solid chemistry cap Δt | `false` |
| `solidOdeCoeffs/solver` | OpenFOAM ODE integrator | required |
| `solidOdeCoeffs/maxSteps` | Most integration steps | 10000 |
| `species` | Gas species the solid exchanges | required |
| `solidReactions` | The reactions | required |

### Writing a solid reaction

Each reaction takes three lines:

1. **Its type**, one of
    - `irreversibleSolidArrheniusHeterogeneousReaction`
    - `irreversibleSolidTemperatureArrheniusHeterogeneousReaction`
    - `irreversibleSolidModArrHeterogeneousReaction`
    - `irreversibleSolidConstHeterogeneousReaction`
2. **Its equation.** Each name in it must be in `solidComponents` or `species`.
3. **Its parameters** in brackets, `(A Ta Tcrit heatOfReaction n1 n2 …)`.

| Parameter | What it is | Unit |
|---|---|---|
| `A` | Pre-exponential factor | varies |
| `Ta` | Activation temperature `Ea/R` | K |
| `Tcrit` | Lowest temperature at which it runs | K |
| `heatOfReaction` | Heat per kg of solid substrate, < 0 exothermic | J/kg |
| `n1, n2, …` | Order for each left-hand species, in order | - |

`species` and `solidReactions` may also sit in a file that `chemistryProperties` pulls in with `#include`; some tutorials keep them in `constant/reactions` this way.

<details>
<summary>Old keys</summary>

`chemistrySolver` is an older name for `solver`. `maxChemicalTimeStep` is read, but no code uses it. `gasChemistryTimeStepControl` is ignored with a warning. `Treact` is no longer read; each reaction's `Tcrit` is the cut-off.

</details>

Example: [`canonical/pyrolysis`](../tutorials/cases/canonical/pyrolysis/constant/chemistryProperties), which takes `species` from an included [`constant/reactions`](../tutorials/cases/canonical/pyrolysis/constant/reactions). Read by [`thermophysicalModels/porousSolidChemistryModel/`](../porousGasificationMedia/thermophysicalModels/porousSolidChemistryModel/); the reactions by [`thermophysicalModels/solid/reaction/`](../porousGasificationMedia/thermophysicalModels/solid/reaction/), the time-step key by [`readChemistryTimeControls.H`](../porousGasificationFoam/readChemistryTimeControls.H).

The next file, `constant/pyrolysisProperties`, has [its own page](case-pyrolysis.md).

[← Back to the case reference](case-reference.md) · [table of contents](README.md)
