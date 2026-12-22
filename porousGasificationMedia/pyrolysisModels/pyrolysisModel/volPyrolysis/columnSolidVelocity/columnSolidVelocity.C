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

#include "columnSolidVelocity.H"
#include "gravityMeshObject.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace heterogeneousPyrolysisModels
{

// * * * * * * * * * * * * * Private Member Functions  * * * * * * * * * * * //

void ColumnSolidVelocity::readCoeffs(const dictionary& dict)
{
    tau_ = dict.get<scalar>("relaxationTime");
    withdrawalVelocity_ = dict.get<scalar>("withdrawalVelocity");

    if (tau_ <= 0)
    {
        FatalIOErrorInFunction(dict)
            << "relaxationTime must be positive; got " << tau_
            << exit(FatalIOError);
    }

    const scalar targetOfCap =
        dict.getOrDefault<scalar>("packingTargetFractionOfCap", 0.99);

    if (targetOfCap <= 0 || targetOfCap >= 1)
    {
        FatalIOErrorInFunction(dict)
            << "packingTargetFractionOfCap must lie above 0 and below 1;"
            << " got " << targetOfCap << exit(FatalIOError);
    }

    EPack_ = targetOfCap*cap();
}


scalar ColumnSolidVelocity::cap() const
{
    return
        packing_.capped()
      ? packing_.maxApparentVolumeFraction()
      : solidState_.maxSkeletalVolumeFraction();
}


void ColumnSolidVelocity::volumeAndRate
(
    scalarField& E,
    scalarField& dEdt
) const
{
    if (packing_.capped())
    {
        E = packing_.apparentFraction(Ym_)().primitiveField();

        const scalarList& vPerM = packing_.apparentVolumePerMass();
        dEdt = Zero;
        forAll(Ym_, i)
        {
            dEdt += chemistry_.RRs(i)().primitiveField()*vPerM[i];
        }
        return;
    }

    // alphaS and its rate, as the solid flux limiter counts them
    E = Zero;
    forAll(Ym_, i)
    {
        E += Ym_[i].primitiveField();
    }
    E /= max(rho_.primitiveField(), SMALL);
    dEdt = -chemistry_.RRpor(T_)().primitiveField();
}


void ColumnSolidVelocity::buildColumns()
{
    if (Pstream::parRun())
    {
        FatalErrorInFunction
            << "columnSolidVelocity runs on one rank only: a column must"
            << " not cross a processor boundary" << exit(FatalError);
    }

    const scalar cosTol = 1e-6;
    const labelUList& owner = mesh_.owner();
    const labelUList& neighbour = mesh_.neighbour();
    const vectorField& Sf = mesh_.faceAreas();
    const scalarField magSf(mag(Sf));
    const cellList& cells = mesh_.cells();

    forAll(cells, cellI)
    {
        // Outward-normal component along the descent: +1 bottom, -1 top
        scalar cosBottom = -GREAT;
        scalar cosTop = GREAT;

        for (const label faceI : cells[cellI])
        {
            const scalar sign = (owner[faceI] == cellI) ? 1 : -1;
            const scalar c = sign*(Sf[faceI] & gHat_)/magSf[faceI];

            if (c > cosBottom) { cosBottom = c; bottomFace_[cellI] = faceI; }
            if (c < cosTop) { cosTop = c; topFace_[cellI] = faceI; }
        }

        if (cosBottom < 1 - cosTol || cosTop > -1 + cosTol)
        {
            FatalErrorInFunction
                << "cell " << cellI << " at " << mesh_.C()[cellI]
                << " has no top and bottom face normal to the descent direction " << gHat_
                << ": columnSolidVelocity needs cells in columns along it"
                << exit(FatalError);
        }
    }

    // Chain upwards from the cells whose bottom face is a boundary face
    const label nInternal = mesh_.nInternalFaces();
    boolList visited(mesh_.nCells(), false);
    DynamicList<labelList> columns;

    forAll(cells, cellI)
    {
        if (bottomFace_[cellI] < nInternal)
        {
            continue;
        }

        DynamicList<label> column;
        label c = cellI;

        while (true)
        {
            if (visited[c])
            {
                FatalErrorInFunction
                    << "cell " << c << " at " << mesh_.C()[c]
                    << " lies in two columns" << exit(FatalError);
            }
            visited[c] = true;
            column.append(c);

            const label faceI = topFace_[c];
            if (faceI >= nInternal)
            {
                break;
            }

            const label above =
                (owner[faceI] == c) ? neighbour[faceI] : owner[faceI];

            if (bottomFace_[above] != faceI)
            {
                FatalErrorInFunction
                    << "cell " << above << " at " << mesh_.C()[above]
                    << " does not sit on the top face of cell " << c
                    << exit(FatalError);
            }
            c = above;
        }

        columns.append(column);
    }

    forAll(visited, cellI)
    {
        if (!visited[cellI])
        {
            FatalErrorInFunction
                << "cell " << cellI << " at " << mesh_.C()[cellI]
                << " is in no column reaching a bottom boundary"
                << exit(FatalError);
        }
    }

    columns_.transfer(columns);

    Info<< "columnSolidVelocity: " << columns_.size() << " columns along "
        << gHat_ << endl;
}


void ColumnSolidVelocity::setFaceFlux(const label faceI, const scalar Q)
{
    const vector& Sf = mesh_.faceAreas()[faceI];
    const scalar phi = Q/(EPack_*mag(Sf))*(gHat_ & Sf);

    if (faceI < mesh_.nInternalFaces())
    {
        phi_[faceI] = phi;
        return;
    }

    const label patchI = mesh_.boundaryMesh().whichPatch(faceI);
    const label start = mesh_.boundaryMesh()[patchI].start();
    phi_.boundaryFieldRef()[patchI][faceI - start] = phi;
}


// * * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * //

ColumnSolidVelocity::ColumnSolidVelocity
(
    const dictionary& coeffs,
    const SolidFields& solid,
    const SolidPacking& packing
)
:
    mesh_(solid.mesh),
    Ym_(solid.Ym),
    chemistry_(solid.chemistry),
    rho_(solid.rho),
    T_(solid.T),
    solidState_(solid.state),
    packing_(packing),
    Us_(solid.mesh.lookupObjectRef<volVectorField>("Us")),
    active_(coeffs.found("columnSolidVelocity")),
    EPack_(0),
    tau_(0),
    withdrawalVelocity_(0),
    gHat_(Zero),
    columns_(),
    bottomFace_(solid.mesh.nCells(), -1),
    topFace_(solid.mesh.nCells(), -1),
    phi_
    (
        IOobject
        (
            "phiSolidColumn",
            solid.mesh.time().timeName(),
            solid.mesh,
            IOobject::NO_READ,
            IOobject::NO_WRITE
        ),
        solid.mesh,
        dimensionedScalar("zero", dimVolume/dimTime, 0.0)
    )
{
    if (!active_)
    {
        return;
    }

    readCoeffs(coeffs.subDict("columnSolidVelocity"));

    const dictionary& dict = coeffs.subDict("columnSolidVelocity");
    const vector down = dict.getOrDefault<vector>
    (
        "direction",
        meshObjects::gravity::New(mesh_.time()).value()
    );
    if (mag(down) == 0)
    {
        FatalIOErrorInFunction(dict)
            << "columnSolidVelocity needs a direction: g is zero"
            << exit(FatalIOError);
    }
    gHat_ = down/mag(down);

    buildColumns();

    Info<< "columnSolidVelocity: packs to " << EPack_ << " = "
        << EPack_/cap() << " (packingTargetFractionOfCap) * " << cap()
        << (
               packing_.capped()
             ? " (maxApparentVolumeFraction)"
             : " (maxSkeletalVolumeFraction)"
           )
        << ", relaxationTime " << tau_ << " s, withdrawalVelocity "
        << withdrawalVelocity_ << " m/s" << endl;
}


// * * * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

void ColumnSolidVelocity::update()
{
    if (!active_)
    {
        return;
    }

    scalarField E(mesh_.nCells());
    scalarField dEdt(mesh_.nCells());
    volumeAndRate(E, dEdt);

    const scalarField& V = mesh_.V();
    const scalarField magSf(mag(mesh_.faceAreas()));

    for (const labelList& column : columns_)
    {
        // Downward solid volume flux at the face below the current cell
        scalar Q =
            withdrawalVelocity_*EPack_*magSf[bottomFace_[column[0]]];
        setFaceFlux(bottomFace_[column[0]], Q);

        for (const label cellI : column)
        {
            const scalar uBottom = Q/(EPack_*magSf[bottomFace_[cellI]]);

            Q += -dEdt[cellI]*V[cellI] + (EPack_ - E[cellI])*V[cellI]/tau_;
            setFaceFlux(topFace_[cellI], Q);

            const scalar uTop = Q/(EPack_*magSf[topFace_[cellI]]);
            Us_[cellI] = 0.5*(uBottom + uTop)*gHat_;
        }
    }

    Us_.correctBoundaryConditions();
}


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace heterogeneousPyrolysisModels
} // End namespace Foam

// ************************************************************************* //
