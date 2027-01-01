rho = thermo.rho();

volScalarField rAU(1.0/UEqn.A());
surfaceScalarField rhorAUf("rhorAUf", fvc::interpolate(rho*rAU));
volVectorField HbyA(constrainHbyA(rAU*UEqn.H(), U, p));

if (pimple.nCorrPISO() <= 1)
{
    tUEqn.clear();
}

if (pimple.transonic())
{
    // The transonic form has no porosity or Srho term (#402)
    FatalErrorInFunction
        << "PIMPLE transonic is not supported: the transonic pressure"
        << " equation has no porosity or pyrolysis gas source." << nl
        << "Set transonic no in system/fvSolution PIMPLE."
        << exit(FatalError);
}
else
{
    surfaceScalarField phiHbyA
    (
        "phiHbyA",
        (
            fvc::flux(rho*HbyA)
        )
    );

    gasInertia->correctFlux(phiHbyA, rho, rAU);

    MRF.makeRelative(fvc::interpolate(rho), phiHbyA);

    // Update the pressure BCs to ensure flux consistency
    constrainPressure(p, rho, U, phiHbyA, rhorAUf, MRF);

    // d(porosityF*rho)/dt in full (porosityF and psi change within the step),
    // implicit only in p; built once so correction() and rho share one p.
    fvScalarMatrix pDDtEqn
    (
        fvc::ddt(porosityF, rho)
      + porosityF*psi*correction(fvm::ddt(p))
      + fvc::div(phiHbyA)
     ==
        fvOptions(psi * porosityF, p, rho.name())
      + Srho
    );

    while (pimple.correctNonOrthogonal())
    {
        fvScalarMatrix pEqn(pDDtEqn - fvm::laplacian(rhorAUf, p));

        pEqn.solve();

        if (pimple.finalNonOrthogonalIter())
        {
            phi = phiHbyA + pEqn.flux();
        }
    }
}

#include "rhoEqn.H"
#include "compressibleContinuityErrs.H"

// Explicitly relax pressure for momentum corrector
if (!pimple.finalIter())
{
    p.relax();
    rho.relax();
}

Info<< "rho max/min : " << max(rho).value()
    << " " << min(rho).value() << endl;

U = HbyA - rAU*fvc::grad(p);
U.correctBoundaryConditions();
fvOptions.correct(U);

if (thermo.dpdt())
{
    dpdt = fvc::ddt(p);
}
