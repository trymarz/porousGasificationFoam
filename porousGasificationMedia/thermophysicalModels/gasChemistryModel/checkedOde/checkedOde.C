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

#include "checkedOde.H"

// * * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * //

template<class ChemistryModel>
Foam::checkedOde<ChemistryModel>::checkedOde
(
    typename ChemistryModel::reactionThermo& thermo
)
:
    chemistrySolver<ChemistryModel>(thermo),
    coeffsDict_(this->subDict("odeCoeffs")),
    odeSolver_(ODESolver::New(*this, coeffsDict_)),
    maxSteps_(coeffsDict_.getOrDefault<label>("maxSteps", 10000)),
    cTp_(this->nEqns()),
    cTp0_(this->nEqns())
{}


// * * * * * * * * * * * * * Private Member Functions  * * * * * * * * * * * //

template<class ChemistryModel>
void Foam::checkedOde<ChemistryModel>::takeStep
(
    scalar& x,
    const scalar xEnd,
    ODESolver::stepState& step
) const
{
    const label Ti = this->nSpecie();
    const scalar x0 = x;
    scalar dx = step.dxTry;
    cTp0_ = cTp_;

    while (true)
    {
        scalar Tinvalid = 0;

        try
        {
            odeSolver_->solve(x, cTp_, step);
            this->checkTemperature(cTp_[Ti]);
            return;
        }
        catch (const typename ChemistryModel::invalidTemperature& err)
        {
            Tinvalid = err.T;
        }

        DebugInfo
            << "Step of " << dx << " s from T = " << cTp0_[Ti]
            << " K met T = " << Tinvalid << " K; repeating it, state "
            << cTp0_ << endl;

        x = x0;
        cTp_ = cTp0_;
        dx *= 0.1;

        if (dx < SMALL*xEnd)
        {
            FatalErrorInFunction
                << "No gas chemistry step keeps the temperature within the"
                << " thermo data (" << this->Tlow() << " to "
                << this->Thigh() << " K)" << nl
                << "    Last trial temperature: " << Tinvalid << " K" << nl
                << "    Time into the chemistry step: " << x0 << " of "
                << xEnd << " s" << nl
                << "    State at the start of the failed step"
                << " (concentrations [kmol/m3], T, p): " << cTp0_
                << exit(FatalError);
        }

        // prevReject makes seulex compute its Jacobian again
        step.dxTry = dx;
        step.reject = false;
        step.prevReject = true;
    }
}


template<class ChemistryModel>
void Foam::checkedOde<ChemistryModel>::integrate
(
    const scalar xEnd,
    scalar& dxTry
) const
{
    ODESolver::stepState step(dxTry);
    scalar x = 0;

    for (label nStep = 0; nStep < maxSteps_; ++nStep)
    {
        const scalar dxTry0 = step.dxTry;

        step.reject = false;

        // Shorten the last step to end at xEnd
        if ((x + step.dxTry - xEnd)*(x + step.dxTry) > 0)
        {
            step.last = true;
            step.dxTry = xEnd - x;
        }

        takeStep(x, xEnd, step);

        if (x >= xEnd)
        {
            dxTry = (nStep > 0 && step.last) ? dxTry0 : step.dxTry;
            return;
        }

        step.first = false;

        if (step.reject)
        {
            step.prevReject = true;
        }
    }

    FatalErrorInFunction
        << "Integration steps greater than maximum " << maxSteps_ << nl
        << "    xEnd = " << xEnd << ", x = " << x
        << ", dxDid = " << step.dxDid << nl
        << "    y = " << cTp_
        << exit(FatalError);
}


// * * * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

template<class ChemistryModel>
void Foam::checkedOde<ChemistryModel>::solve
(
    scalarField& c,
    scalar& T,
    scalar& p,
    scalar& deltaT,
    scalar& subDeltaT
) const
{
    const label nSpecie = this->nSpecie();

    for (label i = 0; i < nSpecie; ++i)
    {
        cTp_[i] = c[i];
    }
    cTp_[nSpecie] = T;
    cTp_[nSpecie + 1] = p;

    integrate(deltaT, subDeltaT);

    for (label i = 0; i < nSpecie; ++i)
    {
        c[i] = max(0.0, cTp_[i]);
    }
    T = cTp_[nSpecie];
    p = cTp_[nSpecie + 1];
}


// ************************************************************************* //
