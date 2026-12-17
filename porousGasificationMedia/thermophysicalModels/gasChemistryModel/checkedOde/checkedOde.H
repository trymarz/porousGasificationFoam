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
    Foam::checkedOde

Description
    Chemistry solver that integrates with any OpenFOAM ODE solver and repeats
    a step that met an impossible temperature.

    It replaces OpenFOAM's ode for a chemistry model that throws
    invalidTemperature. Such a step is undone and retried with a tenth of its
    size, so no result computed from an invalid state is ever kept. The run
    stops with a FatalError when the step size underflows. Without such a step
    the step sequence is that of ODESolver::solve(xStart, xEnd, y, dxTry).

SourceFiles
    checkedOde.C

\*---------------------------------------------------------------------------*/

#ifndef checkedOde_H
#define checkedOde_H

#include "chemistrySolver.H"
#include "ODESolver.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{

/*---------------------------------------------------------------------------*\
                         Class checkedOde Declaration
\*---------------------------------------------------------------------------*/

template<class ChemistryModel>
class checkedOde
:
    public chemistrySolver<ChemistryModel>
{
    // Private Data

        dictionary coeffsDict_;

        mutable autoPtr<ODESolver> odeSolver_;

        //- Maximum number of steps, as read by ODESolver
        const label maxSteps_;

        //- Solution vector (concentrations, T, p)
        mutable scalarField cTp_;

        //- Solution vector at the start of the current step
        mutable scalarField cTp0_;


    // Private Member Functions

        //- Integrate cTp_ from 0 to xEnd; dxTry is the step size to try first
        //  and returns the one to try next
        void integrate(const scalar xEnd, scalar& dxTry) const;

        //- Take one step of at most step.dxTry from x, repeating it with a
        //  smaller size while it meets an invalid temperature
        void takeStep
        (
            scalar& x,
            const scalar xEnd,
            ODESolver::stepState& step
        ) const;


public:

    //- Runtime type information
    TypeName("checkedOde");


    // Constructors

        //- Construct from thermo
        checkedOde(typename ChemistryModel::reactionThermo& thermo);


    //- Destructor
    virtual ~checkedOde() = default;


    // Member Functions

        //- Update the concentrations and return the chemical time
        virtual void solve
        (
            scalarField& c,
            scalar& T,
            scalar& p,
            scalar& deltaT,
            scalar& subDeltaT
        ) const;
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#ifdef NoRepository
    #include "checkedOde.C"
#endif

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
