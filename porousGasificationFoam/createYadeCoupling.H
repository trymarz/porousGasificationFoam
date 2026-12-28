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

autoPtr<pgfDemCoupler> pgfCoupling(nullptr);
autoPtr<lambdaDotModel> lambdaDotUpdater(nullptr);

// What the next exchange sends; lambdaDotModel fills it from lambdaDot.
autoPtr<volScalarField> lambdaDotToSend(nullptr);

if (DEM)
{
  // Tells Yade at startup how to apply what PGF sends per particle: a rate it
  // integrates, or the apparentVolume factor it multiplies lambda by.
  const PgfDemBridge::LambdaMode yadeLambdaMode =
      IOdictionary
      (
          IOobject
          (
              "lambdaDict", runTime.constant(), mesh,
              IOobject::MUST_READ, IOobject::NO_WRITE, false
          )
      ).lookupOrDefault<word>("lambdaMode", "constant") == "apparentVolume"
    ? PgfDemBridge::LambdaMode::apparentVolume
    : PgfDemBridge::LambdaMode::rate;

  // After the pyrolysis model, which gives lambdaDot its dimensions.
  lambdaDotToSend.reset
  (
      new volScalarField
      (
          IOobject
          (
              "lambdaDotToSend", runTime.timeName(), mesh,
              IOobject::READ_IF_PRESENT, IOobject::NO_WRITE
          ),
          mesh,
          dimensionedScalar
          (
              "neutral",
              lambdaDot.dimensions(),
              yadeLambdaMode == PgfDemBridge::LambdaMode::apparentVolume ? 1.0 : 0.0
          )
      )
  );

  pgfCoupling.reset(new pgfDemCoupler(mesh, *lambdaDotToSend, demAction,
                                      yadeLambdaMode));

  lambdaDotUpdater.reset(new lambdaDotModel(mesh, lambdaDot, nParticles, UsDEM,
                                        Us, lambdaDEM, lambda, porosityF,
                                        disconnectedExchanges, demAction,
                                        *lambdaDotToSend,
                                        pgfCoupling->particles()));
}
