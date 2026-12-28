/*---------------------------------------------------------------------------*\
  =========                 |
  \\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\    /   O peration     |
    \\  /    A nd           | Copyright held by original author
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

#include "lambdaDotModel.H"
#include "InterpolationModel.H"
#include "IOdictionary.H"
#include "connectedBelowPorosity.H"

namespace Foam
{

lambdaDotModel::lambdaDotModel
(
    const fvMesh& mesh,
    volScalarField& lambdaDot,
    volScalarField& nParticles,
    volVectorField& UsDEM,
    volVectorField& Us,
    volScalarField& lambdaDEM,
    volScalarField& lambda,
    volScalarField& porosityF,
    volScalarField& disconnectedExchanges,
    volScalarField& demAction,
    volScalarField& lambdaDotToSend,
    const demParticleList& particles
)
:
    mesh_(mesh),
    lambdaDot_(lambdaDot),
    nParticles_(nParticles),
    UsDEM_(UsDEM),
    Us_(Us),
    lambdaDEM_(lambdaDEM),
    lambda_(lambda),
    porosityF_(porosityF),
    lambdaDotNeutral_(0.0),
    disconnectedExchanges_(disconnectedExchanges),
    demAction_(demAction),
    removeDisconnected_(false),
    removeAfterExchanges_(0),
    lambdaDotToSend_(lambdaDotToSend),
    exchangeEvery_(1),
    step_(0),
    exchangeDue_(false),
    particles_(particles),
    interpolateUs_(true),
    solidPorosityCutoff_(1),
    interpolateLambda_(true),
    lambdaBackgroundValue_(1.0)
{
    IOdictionary lambdaDict
    (
        IOobject
        (
            "lambdaDict",
            mesh.time().constant(),
            mesh,
            IOobject::MUST_READ,
            IOobject::NO_WRITE
        )
    );

    IOdictionary pyrolysisProperties
    (
        IOobject
        (
            "pyrolysisProperties",
            mesh.time().constant(),
            mesh,
            IOobject::MUST_READ,
            IOobject::NO_WRITE
        )
    );

    // Required entry, shared with the interpolation models: where the solid
    // is not connected a cell holds too little to carry the DEM skeleton,
    // so lambdaDot is switched off there.
    connectedBelowPorosity_ =
        connectedBelowPorosity(pyrolysisProperties.subDict("pyrolysisCoeffs"));

    // apparentVolume sends a factor r, whose "no change" is 1; the rate
    // models send m/s, whose "no change" is 0.
    lambdaDotNeutral_ =
        lambdaDict.lookupOrDefault<word>("lambdaMode", "constant")
     == "apparentVolume" ? 1.0 : 0.0;

    exchangeEvery_ = lambdaDict.lookupOrDefault<label>("exchangeEvery", 1);
    if (exchangeEvery_ < 1)
    {
        FatalIOErrorInFunction(lambdaDict)
            << "exchangeEvery must be >= 1, got " << exchangeEvery_
            << exit(FatalIOError);
    }
    if
    (
        exchangeEvery_ > 1
     && mesh.time().controlDict().getOrDefault<Switch>("adjustTimeStep", false)
    )
    {
        FatalIOErrorInFunction(lambdaDict)
            << "exchangeEvery " << exchangeEvery_ << " needs a fixed deltaT;"
            << " set adjustTimeStep no" << exit(FatalIOError);
    }

    // Only a resumed run reads it, and only between exchanges is it partial.
    lambdaDotToSend_.writeOpt
    (
        exchangeEvery_ > 1 ? IOobject::AUTO_WRITE : IOobject::NO_WRITE
    );

    // A body leaves when its cell has been not connected for the hold: the
    // matrix failed, and the dispersed solid stays on the mesh (#493).
    removeDisconnected_ =
        lambdaDict.lookupOrDefault<Switch>("removeDisconnected", false);
    if (removeDisconnected_)
    {
        removeAfterExchanges_ = lambdaDict.get<label>("removeAfterExchanges");
        if (removeAfterExchanges_ < 1)
        {
            FatalIOErrorInFunction(lambdaDict)
                << "removeAfterExchanges must be >= 1, got "
                << removeAfterExchanges_ << exit(FatalIOError);
        }
    }

    interpolateUs_ =
        lambdaDict.lookupOrDefault<Switch>("interpolateUs", true);

    solidPorosityCutoff_ =
        lambdaDict.lookupOrDefault<scalar>("solidPorosityCutoff", 1);

    if (interpolateUs_)
    {
        usInterpolationModel_ = InterpolationModel<vector>::New
        (
            "interpolationMode",
            lambdaDict,
            mesh_,
            UsDEM_,
            Us_,
            nParticles_,
            porosityF_,
            pTraits<vector>::zero
        );
    }

    // On their own keys, so a case can smooth lambda and Us differently.
    // Read here rather than in the model: the non-interpolating branch of
    // updateParticleFields() needs them too.
    interpolateLambda_ =
        lambdaDict.lookupOrDefault<Switch>("interpolateLambda", true);

    lambdaBackgroundValue_ =
        lambdaDict.lookupOrDefault<scalar>("lambdaBackgroundValue", 1.0);

    if (interpolateLambda_)
    {
        lambdaInterpolationModel_ = InterpolationModel<scalar>::New
        (
            "lambdaInterpolationMode",
            lambdaDict,
            mesh_,
            lambdaDEM_,
            lambda_,
            nParticles_,
            porosityF_,
            lambdaBackgroundValue_
        );
    }
}


void lambdaDotModel::updateLambdaDot()
{
    // lambdaDot drives deformation of the DEM skeleton, so it must not stay
    // active outside the solid region. SolidSpeciesTransport::solve()
    // assembles it later in the step, so the value gated and pushed to
    // particles here is the previous step's.
    forAll(lambdaDot_, cellI)
    {
        if (porosityF_[cellI] >= connectedBelowPorosity_)
        {
            lambdaDot_[cellI] = lambdaDotNeutral_;
        }
    }
    lambdaDot_.correctBoundaryConditions();

    // The step after an exchange starts a new fold (every step if N = 1).
    exchangeDue_ = step_ % exchangeEvery_ == 0;
    if (step_ % exchangeEvery_ == 1 % exchangeEvery_)
    {
        lambdaDotToSend_.primitiveFieldRef() = lambdaDotNeutral_;
    }

    const bool factor = lambdaDotNeutral_ > 0.5;
    forAll(lambdaDot_, cellI)
    {
        if (factor)
        {
            lambdaDotToSend_[cellI] *= lambdaDot_[cellI];
        }
        else
        {
            lambdaDotToSend_[cellI] += lambdaDot_[cellI]/exchangeEvery_;
        }
    }

    ++step_;

    // A resumed run exchanges on its first step, so a write must come just
    // before an exchange, or the two sides restart at different times.
    if (mesh_.time().writeTime() && step_ % exchangeEvery_ != 0)
    {
        FatalErrorInFunction
            << "The write at time " << mesh_.time().timeName()
            << " falls between two DEM exchanges; make writeInterval a"
            << " multiple of exchangeEvery*deltaT = "
            << exchangeEvery_*mesh_.time().deltaTValue()
            << exit(FatalError);
    }
}


void lambdaDotModel::updateDemAction()
{
    forAll(demAction_, cellI)
    {
        const bool connected = porosityF_[cellI] < connectedBelowPorosity_;

        disconnectedExchanges_[cellI] =
            connected ? 0 : disconnectedExchanges_[cellI] + 1;

        demAction_[cellI] =
            removeDisconnected_
         && disconnectedExchanges_[cellI] >= removeAfterExchanges_
          ? 1.0 : 0.0;
    }

    disconnectedExchanges_.correctBoundaryConditions();
    demAction_.correctBoundaryConditions();
}


lambdaDotModel::~lambdaDotModel() = default;

void lambdaDotModel::updateParticleFields()
{
    // count particles per cell, and sum the per-particle state YADE owns
    // (velocity, length scale) per cell
    nParticles_ = 0.0;
    UsDEM_ = dimensionedVector("zero", UsDEM_.dimensions(), vector::zero);
    lambdaDEM_ = dimensionedScalar("zero", lambdaDEM_.dimensions(), 0.0);

    for (const demParticle& p : particles_)
    {
        const label cellI = p.cell;
        if (cellI < 0) continue;

        nParticles_[cellI] += 1.0;

        // sum particle velocities into the cell
        UsDEM_[cellI] += p.U;

        // Length scale, owned by YADE (State::lambda_); PGF only reads it back.
        lambdaDEM_[cellI] += p.lambda;
    }

    // Average over occupied cells; empty cells stay zero. Both are raw
    // accumulators -- Us_/lambda_ carry the defined value everywhere.
    forAll(UsDEM_, cellI)
    {
        if (nParticles_[cellI] > 0.5)
        {
            UsDEM_[cellI] /= nParticles_[cellI];
            lambdaDEM_[cellI] /= nParticles_[cellI];
        }
        else
        {
            UsDEM_[cellI] = vector::zero;
            lambdaDEM_[cellI] = 0.0;
        }
    }

    UsDEM_.correctBoundaryConditions();
    lambdaDEM_.correctBoundaryConditions();

    if (interpolateUs_)
    {
        usInterpolationModel_->interpolate();
    }
    else
    {
        Us_ = UsDEM_;

        forAll(Us_, cellI)
        {
            if (porosityF_[cellI] >= solidPorosityCutoff_)
            {
                Us_[cellI] = vector::zero;
            }
        }

        Us_.correctBoundaryConditions();
    }

    // Same for lambda, raw cells falling back to the background value. No
    // PGF equation reads lambda; it is diagnostic output.
    if (interpolateLambda_)
    {
        lambdaInterpolationModel_->interpolate();
    }
    else
    {
        forAll(lambda_, cellI)
        {
            if (nParticles_[cellI] > 0.5)
            {
                lambda_[cellI] = lambdaDEM_[cellI];
            }
            else
            {
                lambda_[cellI] = lambdaBackgroundValue_;
            }
        }

        lambda_.correctBoundaryConditions();
    }
}

} // namespace Foam
