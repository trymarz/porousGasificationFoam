/*---------------------------------------------------------------------------*\
  =========                 |
  \\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\    /   O peration     | Website:  https://openfoam.org
    \\  /    A nd           | Copyright (C) 2011-2018 OpenFOAM Foundation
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

Application
    porousGasificationFoam

Description
    Solver for reactive flow through porous medium

\*---------------------------------------------------------------------------*/

#include "fvCFD.H"
#include "turbulentFluidThermoModel.H"
#include "psiReactionThermo.H"
#include "CombustionModel.H"
#include "multivariateScheme.H"
#include "pimpleControl.H"
#include "pressureControl.H"
#include "fvOptions.H"
#include "localEulerDdtScheme.H"
#include "fvcSmooth.H"
#include "fieldPorosityModel.H"
#include "porousThermoSolidChemistryModel.H"
#include "heterogeneousPyrolysisModel.H"
#include "heterogeneousRadiationModel.H"
#include "HGSSolidThermo.H"
#include "processorPolyPatch.H"
#include "IFstream.H"

#ifdef WITH_YADE 
    #include "lambdaDotModel.H"
    #include "pgfDemCoupler.H"
#endif // WITH_YADE 


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //
int main(int argc, char *argv[])
{
    #include "postProcess.H"
    #include "setRootCaseLists.H"
    #include "createTime.H"
    #include "createMesh.H"
    #include "checkDecomposition.H"
    #include "createControl.H"
    #include "createTimeControls.H"
    #include "initContinuityErrs.H"
    #include "createFields.H"

    #ifdef WITH_YADE
        #include "createDEMFields.H"
    #endif // WITH_YADE

    #include "createFieldRefs.H"
    #include "createPorosity.H"
    #include "createPyrolysisModel.H"
    #include "readPyrolysisTimeControls.H"
    #include "createHeterogeneousRadiationModel.H"
    #include "readChemistryTimeControls.H"
    #ifdef WITH_YADE
        #include "createYadeCoupling.H"
    #endif // WITH_YADE

    turbulence->validate();
    if (!LTS)
    {
        #include "compressibleCourantNo.H"
        #include "setInitialDeltaT.H"
    }

    // * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

    Info<< "\nStarting time loop\n" << endl;

    while (runTime.run())
    {
        #include "readTimeControls.H"

        if (LTS)
        {
            #include "setRDeltaT.H"
        }
        else
        {
            #include "compressibleCourantNo.H"
            #include "solidRegionDiffusionNo.H"
            #include "setMultiRegionDeltaT.H"
            #include "updateChemistryTimeStep.H"

            Info<< "deltaT = " <<  runTime.deltaT().value() << endl;
        }

        runTime++;

        Info<< "Time = " << runTime.timeName() << nl << endl;

        #ifdef WITH_YADE
        if (DEM)
        {
            // Last step: run() will be false after it (Time::run()).
            const bool lastStep =
                runTime.value()
             >= runTime.endTime().value() - 0.5*runTime.deltaTValue();

            lambdaDotUpdater->updateLambdaDot();
            if (pgfCoupling->exchange(runTime.deltaTValue(), lastStep))
            {
                lambdaDotUpdater->updateParticleFields();
            }
            else
            {
                // Writes now and again at the step's end, with this step's fields.
                Info<< "DEM side stopped: ending the run after this step" << endl;
                runTime.writeAndEnd();
            }
        }
        #endif

        #include "radiation.H"
        pyrolysisZone.evolve();

        #include "rhoEqn.H"

        // porosityF and rho both hold this step's values now; refresh the
        // stand-in weight before EEqn.H/YEqn.H need it (see EEqn.H banner).
        porosityRho = porosityF * rho;

        while (pimple.loop())
        {
            // Later passes: the previous pEqn re-solved rhoEqn with its new phi;
            // match the YEqn/EEqn ddt weight to that rho, or sum Y drifts (#488).
            if (!pimple.firstIter())
            {
                porosityRho = porosityF*rho;
            }

            if (pimple.nCorrPIMPLE() > 0)
            {
                p.storePrevIter();
                rho.storePrevIter();
                U.storePrevIter();
            }

            #include "UEqn.H"
            #include "YEqn.H"
            #include "EEqn.H"

            // --- Pressure corrector loop
            while (pimple.correct())
            {
                if (pimple.consistent())
                {
                    #include "pcEqn.H"
                }
                else
                {
                    #include "pEqn.H"
                }
            }
        }

        if (pimple.turbCorr())
        {
            turbulence->correct();
        }

        rho = thermo.rho();
        // Next step's porosityRho.oldTime() must be the porosityF*rho that
        // rhoEqn's ddt starts from, or YEqn/EEqn break continuity.
        porosityRho = porosityF * rho;

        Info<< "rho max/min : " << max(rho).value()
            << " " << min(rho).value() << endl;

        runTime.write();

        Info<< "ExecutionTime = " << runTime.elapsedCpuTime() << " s"
            << "  ClockTime = " << runTime.elapsedClockTime() << " s"
            << nl << endl;
    }

    #ifdef WITH_YADE
    if (DEM)
    {
        pgfCoupling->close();
    }
    #endif

    Info<< "End\n" << endl;

    return 0;
}


// ************************************************************************* //
