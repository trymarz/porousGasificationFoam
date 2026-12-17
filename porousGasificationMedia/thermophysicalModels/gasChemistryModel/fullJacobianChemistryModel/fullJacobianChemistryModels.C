/*---------------------------------------------------------------------------*\
  =========                 |
  \\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\    /   O peration     | Website:  https://openfoam.org
    \\  /    A nd           |
     \\/     M anipulation  |
-------------------------------------------------------------------------------
License
    This file is part of OpenFOAM.

    OpenFOAM is free software: you can redistribute it and/or modify it
    under the terms of the GNU General Public License as published by
    the Free Software Foundation, either version 3 of the License, or
    (at your option) any later version.

    OpenFOAM is distributed in the hope that it will be useful, but WITHOUT
    ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or
    FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public License
    for more details.

    You should have received a copy of the GNU General Public License
    along with OpenFOAM.  If not, see <http://www.gnu.org/licenses/>.

\*---------------------------------------------------------------------------*/

#include "addToRunTimeSelectionTable.H"
#include "checkedOde.H"
#include "fullJacobianChemistryModel.H"
#include "psiReactionThermo.H"
#include "thermoPhysicsTypes.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

// Register ode<fullJacobian<...>> for one gas thermo package, next to
// OpenFOAM's ode<standard<...>> (makeChemistrySolverTypes.H)
#define makeFullJacobianChemistry(Thermo)                                      \
                                                                               \
    typedef fullJacobianChemistryModel<psiReactionThermo, Thermo>              \
        fullJacobian##Thermo;                                                  \
                                                                               \
    defineTemplateTypeNameAndDebugWithName                                     \
    (                                                                          \
        fullJacobian##Thermo,                                                  \
        ("fullJacobian<psiReactionThermo," + Thermo::typeName() + ">").c_str(),\
        0                                                                      \
    );                                                                         \
                                                                               \
    typedef checkedOde<fullJacobian##Thermo> odeFullJacobian##Thermo;          \
                                                                               \
    defineTemplateTypeNameAndDebugWithName                                     \
    (                                                                          \
        odeFullJacobian##Thermo,                                               \
        ("ode<" + word(fullJacobian##Thermo::typeName_()) + "<"                \
        + word(psiReactionThermo::typeName_()) + "," + Thermo::typeName()      \
        + ">>").c_str(),                                                       \
        0                                                                      \
    );                                                                         \
                                                                               \
    BasicChemistryModel<psiReactionThermo>::                                   \
        addthermoConstructorToTable<odeFullJacobian##Thermo>                   \
        addodeFullJacobian##Thermo##ConstructorToTable_;


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
    // The ideal-gas packages with constant or JANAF heat capacity
    makeFullJacobianChemistry(constGasHThermoPhysics);
    makeFullJacobianChemistry(gasHThermoPhysics);
    makeFullJacobianChemistry(constGasEThermoPhysics);
    makeFullJacobianChemistry(gasEThermoPhysics);
}

// ************************************************************************* //
