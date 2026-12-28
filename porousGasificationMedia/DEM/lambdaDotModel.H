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

#ifndef lambdaDotModel_H
#define lambdaDotModel_H

#include "DynamicList.H"
#include "autoPtr.H"
#include "fvMesh.H"
#include "demParticle.H"

namespace Foam
{

template<class Type> class InterpolationModel;

class lambdaDotModel
{
private:
    const fvMesh& mesh_;
    volScalarField& lambdaDot_;
    volScalarField& nParticles_;  // number of particles
    volVectorField& UsDEM_;     // velocity of spheres
    volVectorField& Us_;    // interpolated sphere velocity
    volScalarField& lambdaDEM_;   // raw per-cell average of the particles' lambda
    volScalarField& lambda_;      // interpolated particle length scale
    volScalarField& porosityF_;   // from the main solver
    scalar connectedBelowPorosity_; // from constant/pyrolysisProperties
    scalar lambdaDotNeutral_;     // what lambdaDot_ gates to: 0 rate, 1 factor

    // Hold count per cell, and the action code sent to the DEM (#493).
    volScalarField& disconnectedExchanges_;
    volScalarField& demAction_;
    Switch removeDisconnected_;
    label removeAfterExchanges_;

    // What the next exchange sends: lambdaDot_ folded over the solver steps
    // since the last one, their product (factor) or mean (rate).
    volScalarField& lambdaDotToSend_;
    label exchangeEvery_;   // solver steps per exchange, constant/lambdaDict
    label step_;            // solver steps since this start; step 0 exchanges
    bool exchangeDue_;

    // Particles located on this rank at the last exchange (either backend).
    const demParticleList& particles_;

    // Us from UsDEM: raw per-cell average, smoothed over the solid region.
    Switch interpolateUs_;
    scalar solidPorosityCutoff_;
    autoPtr<InterpolationModel<vector>> usInterpolationModel_;

    // lambda from lambdaDEM, the same way, on its own dictionary keys.
    Switch interpolateLambda_;
    scalar lambdaBackgroundValue_;
    autoPtr<InterpolationModel<scalar>> lambdaInterpolationModel_;

public:
    lambdaDotModel
    (
        const fvMesh& mesh,
        volScalarField& lambdaDot,
        volScalarField& nParticles,
        volVectorField& UsDEM,   // velocity of spheres
        volVectorField& Us, // interpolated sphere velocity
        volScalarField& lambdaDEM, // raw per-cell average of particle lambda
        volScalarField& lambda, // interpolated particle length scale
        volScalarField& porosityF, // from the main solver
        volScalarField& disconnectedExchanges,
        volScalarField& demAction,
        volScalarField& lambdaDotToSend,
        const demParticleList& particles
    );

    ~lambdaDotModel();

    //- Zero lambdaDot outside the mechanically active solid region before
    //  particles read it (volPyrolysis assembles the value itself), and fold
    //  it into lambdaDotToSend. Call once per solver step.
    void updateLambdaDot();

    //- Whether the current solver step exchanges with the DEM.
    bool exchangeDue() const { return exchangeDue_; }

    //- Solver steps per exchange.
    label exchangeEvery() const { return exchangeEvery_; }

    //- Before an exchange: count each cell's not-connected exchanges and set
    //  demAction from them.
    void updateDemAction();

    //- Average the located particles' state onto the mesh (count, UsDEM_,
    //  lambdaDEM_), then smooth each into its continuous field (Us_, lambda_).
    void updateParticleFields();

};

} // namespace Foam

#endif
