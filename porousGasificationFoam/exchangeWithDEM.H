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

// Last exchange: run() will be false before the next one (Time::run()).
const label every = lambdaDotUpdater->exchangeEvery();
const scalar dt = runTime.deltaTValue();
const bool lastExchange =
    runTime.value() + (every - 1)*dt >= runTime.endTime().value() - 0.5*dt;

lambdaDotUpdater->updateDemAction();

addProfiling(demExchange, "pgf::DEM::exchange");
const bool demRunning = pgfCoupling->exchange(every*dt, lastExchange);
endProfiling(demExchange);

if (demRunning)
{
    addProfiling(demFields, "pgf::DEM::updateParticleFields");
    lambdaDotUpdater->updateParticleFields();
}
else
{
    // Writes now and again at the step's end, with this step's fields.
    Info<< "DEM side stopped: ending the run after this step" << endl;
    runTime.writeAndEnd();
}
