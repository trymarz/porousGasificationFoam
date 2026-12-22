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

#include "solidSpeciesTransport.H"
#include "fvm.H"
#include "fvc.H"
#include "fvMatrices.H"
#include "OStringStream.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace heterogeneousPyrolysisModels
{

// * * * * * * * * * * * * * * Static Data Members * * * * * * * * * * * * * //

defineTypeNameAndDebug(SolidSpeciesTransport, 0);


// * * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * //

SolidSpeciesTransport::SolidSpeciesTransport
(
    const SolidFields& solid,
    DemCoupling& demCoupling,
    const SolidDiagnostics& solidDiagnostics
)
:
    mesh_(solid.mesh),
    solidThermo_(solid.thermo),
    chemistry_(solid.chemistry),
    Ym_(solid.Ym),
    Ys_(solid.Ys),
    porosity_(solid.porosity),
    Us_(solid.Us),
    phiSolid_(solid.phiSolid),
    demCoupling_(demCoupling),
    solidDiagnostics_(solidDiagnostics),
    active_(solid.active),
    cumulativeYmClip_(0.0),
    phiYm_(solid.Ym.size())
{}


// * * * * * * * * * * * * * * * * Destructor  * * * * * * * * * * * * * * * //

SolidSpeciesTransport::~SolidSpeciesTransport()
{}


// * * * * * * * * * * * * * Private Member Functions  * * * * * * * * * * * //

void SolidSpeciesTransport::checkSpecieMass
(
    const label i,
    const volScalarField& divYmFlux,
    const volScalarField& sRhoSi
) const
{
    const label badCell =
        solidDiagnostics_.firstInvalidExtensive(Ym_[i]);

    if (badCell != -1)
    {
        OStringStream context;
        context
            << "    specie       = " << Ys_[i].name() << nl
            << "    Us           = " << Us_[badCell] << nl
            << "    div(phiUs Ym)= " << divYmFlux[badCell] << nl
            << "    RRs          = " << sRhoSi[badCell] << nl
            << "    porosity     = " << porosity_[badCell];

        solidDiagnostics_.abort
        (
            "the solid specie mass equation in SolidSpeciesTransport::solve()",
            Ym_[i],
            badCell,
            context.str()
        );
    }
}

void SolidSpeciesTransport::clipNegativeSpecieMass(volScalarField& Ym_i)
{
    cumulativeYmClip_ +=
        gSum(max(-Ym_i.field(), 0.0)*mesh_.V());

    Ym_i.max(0.0);                       // mass concentration >= 0
}

void SolidSpeciesTransport::solveSpecieMass
(
    const label i,
    const volScalarField& YmAfterChemistry_i
)
{
    volScalarField& Ym_i = Ym_[i];
    volScalarField sRhoSi = chemistry_.RRs(i);

    // lambdaDot reads sRhoSi, which the Ym equation uses unchanged, and
    // Ym_i before it is solved.
    demCoupling_.addChemistryTerm
    (
        sRhoSi,
        Ym_i,
        solidThermo_.composition().components()[i]
    );

    Ym_i.correctBoundaryConditions();

    // Kept for the energy step: the mass that crosses, after chemistry.
    phiYm_.set(i, fvc::flux(phiSolid_, YmAfterChemistry_i, "div(phiSolid)"));

    // The already-limited flux, settled once per step so every solid
    // field rides the same value at each face.
    volScalarField divYmFlux
    (
        fvc::div(phiSolid_, YmAfterChemistry_i, "div(phiSolid)")
    );

    fvScalarMatrix YmEqn
    (
        fvm::ddt(Ym_i)
     ==
        sRhoSi
      - divYmFlux
    );

    YmEqn.relax();
    YmEqn.solve("Ys");

    checkSpecieMass(i, divYmFlux, sRhoSi);
    clipNegativeSpecieMass(Ym_i);

    Info<< "solid " << Ys_[i].name()
        << " equation solved. Sources min/max   = " << gMin(sRhoSi)
        << ", " << gMax(sRhoSi)
        << "; values min Ym = " << gMin(Ym_[i])
        << " max Ym = " << gMax(Ym_[i]) << endl;
}


// * * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * * //

void SolidSpeciesTransport::massAfterChemistry
(
    PtrList<volScalarField>& YmAfterChemistry
) const
{
    YmAfterChemistry.setSize(Ym_.size());

    forAll(Ym_, i)
    {
        const volScalarField sRhoSi(chemistry_.RRs(i));

        YmAfterChemistry.set
        (
            i,
            SolidState::massAfterChemistry(Ym_[i], sRhoSi).ptr()
        );

        const label badCell =
            solidDiagnostics_.firstInvalidExtensive
            (
                YmAfterChemistry[i],
                Ym_[i]
            );

        if (badCell != -1)
        {
            OStringStream context;
            context
                << "    specie       = " << Ys_[i].name() << nl
                << "    Ym           = " << Ym_[i][badCell] << nl
                << "    dt*RRs       = "
                << mesh_.time().deltaTValue()*sRhoSi[badCell] << nl
                << "    Chemistry alone takes more of this specie than the"
                << " cell holds in one step; no limit on the solid flux can"
                << " keep it non-negative. Shorten deltaT.";

            solidDiagnostics_.abort
            (
                "the solid chemistry step, applied before transport",
                YmAfterChemistry[i],
                badCell,
                context.str()
            );
        }
    }
}


void SolidSpeciesTransport::solve
(
    const PtrList<volScalarField>& YmAfterChemistry
)
{
    if (debug)
    {
        Info<< "SolidSpeciesTransport:+solve()" << endl;
    }

    if (!active_)
    {
        return;
    }

    // Reset lambdaDot; the chemistry term accumulates per specie in
    // solveSpecieMass(), the temperature term follows the energy step.
    demCoupling_.beginStep();

    for (label i = 0; i < Ys_.size(); ++i)
    {
        solveSpecieMass(i, YmAfterChemistry[i]);
    }

    SolidState::deriveYiFromYm(Ym_, Ys_);

    // The patches follow the solved mass, for the stages that read them.
    forAll(Ym_, i)
    {
        Ym_[i].correctBoundaryConditions();
    }
}


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace heterogeneousPyrolysisModels
} // End namespace Foam

// ************************************************************************* //
