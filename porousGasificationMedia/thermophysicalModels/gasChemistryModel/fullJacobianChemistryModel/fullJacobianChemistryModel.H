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

Class
    Foam::fullJacobianChemistryModel

Description
    OpenFOAM's standard gas chemistry model with the complete Jacobian.

    StandardChemistryModel::jacobian leaves the dT/dt row at zero, so the
    stiff ODE solvers do not see the heat release. Fast exothermic reversible
    reactions then go unstable near equilibrium. This model fills that row;
    the rates, heat release and integration loop stay OpenFOAM's.

    Selected in constant/chemistryProperties:
    \verbatim
    chemistryType
    {
        solver  ode;
        method  fullJacobian;
    }
    \endverbatim

SourceFiles
    fullJacobianChemistryModel.C
    fullJacobianChemistryModels.C

\*---------------------------------------------------------------------------*/

#ifndef fullJacobianChemistryModel_H
#define fullJacobianChemistryModel_H

#include "StandardChemistryModel.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{

/*---------------------------------------------------------------------------*\
                 Class fullJacobianChemistryModel Declaration
\*---------------------------------------------------------------------------*/

template<class ReactionThermo, class ThermoType>
class fullJacobianChemistryModel
:
    public StandardChemistryModel<ReactionThermo, ThermoType>
{
public:

    //- Runtime type information
    TypeName("fullJacobian");


    // Constructors

        //- Construct from thermo
        fullJacobianChemistryModel(ReactionThermo& thermo);


    //- Destructor
    virtual ~fullJacobianChemistryModel() = default;


    // Member Functions

        //- Explicit time derivative dfdt (zero) and Jacobian dfdc of
        //  derivatives(), with c = (concentrations, T, p)
        virtual void jacobian
        (
            const scalar t,
            const scalarField& c,
            scalarField& dfdt,
            scalarSquareMatrix& dfdc
        ) const;
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#ifdef NoRepository
    #include "fullJacobianChemistryModel.C"
#endif

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
