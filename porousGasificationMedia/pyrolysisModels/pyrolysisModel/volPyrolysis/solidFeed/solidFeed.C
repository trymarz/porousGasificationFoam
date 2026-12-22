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

#include "solidFeed.H"
#include "OStringStream.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace heterogeneousPyrolysisModels
{

// * * * * * * * * * * * * * Private Member Functions  * * * * * * * * * * * //

void SolidFeed::readFeed(const dictionary& dict)
{
    const word zoneName(dict.lookup("cellZone"));
    const label zoneI = mesh_.cellZones().findZoneID(zoneName);
    if (zoneI < 0)
    {
        FatalIOErrorInFunction(dict)
            << "solidFeed: no cellZone " << zoneName << " in the mesh"
            << exit(FatalIOError);
    }
    cells_ = mesh_.cellZones()[zoneI];

    // Every specie named, as on a declaring patch: a missing one is a typo.
    const dictionary& Ydict = dict.subDict("Y");
    Yfeed_.setSize(Ys_.size());
    scalar sumY = 0.0;
    forAll(Ys_, i)
    {
        if (!Ydict.found(Ys_[i].name()))
        {
            FatalIOErrorInFunction(Ydict)
                << "solidFeed: Y names no " << Ys_[i].name()
                << "; give every solid specie" << exit(FatalIOError);
        }
        Yfeed_[i] = readScalar(Ydict.lookup(Ys_[i].name()));
        if (Yfeed_[i] < 0)
        {
            FatalIOErrorInFunction(Ydict)
                << "solidFeed: Y of " << Ys_[i].name() << " is negative"
                << exit(FatalIOError);
        }
        sumY += Yfeed_[i];
    }
    if (mag(sumY - 1.0) > 1e-6)
    {
        FatalIOErrorInFunction(Ydict)
            << "solidFeed: Y sums to " << sumY << ", not 1"
            << exit(FatalIOError);
    }

    alphaFeed_ = 1.0 - readScalar(dict.lookup("porosity"));
    if (alphaFeed_ <= 0 || alphaFeed_ > solidState_.maxSkeletalVolumeFraction())
    {
        FatalIOErrorInFunction(dict)
            << "solidFeed: porosity " << 1.0 - alphaFeed_ << " gives a"
            << " solid fraction outside (0, maxSkeletalVolumeFraction = "
            << solidState_.maxSkeletalVolumeFraction() << "]" << exit(FatalIOError);
    }

    Tfeed_ = readScalar(dict.lookup("T"));
    if (Tfeed_ <= 0)
    {
        FatalIOErrorInFunction(dict)
            << "solidFeed: T must be positive" << exit(FatalIOError);
    }

    const basicSolidMixture& mixture = thermo_.composition();
    rhoFeed_ = mixture.rhoOfComposition(Tfeed_, Yfeed_);
    hFeed_ = mixture.CpOfComposition(Tfeed_, Yfeed_)*Tfeed_;

    if (solidPacking_.capped())
    {
        forAll(Yfeed_, i)
        {
            apparentVolumeFeed_ +=
                Yfeed_[i]*solidPacking_.apparentVolumePerMass()[i];
        }
        checkApparentPacking(dict);
    }

    Info<< "solidFeed: cellZone " << zoneName << " ("
        << returnReduce(cells_.size(), sumOp<label>()) << " cells), porosity "
        << 1.0 - alphaFeed_ << ", T " << Tfeed_ << " K, skeletal density "
        << rhoFeed_ << " kg/m3" << endl;
}


void SolidFeed::checkApparentPacking(const dictionary& dict) const
{
    const scalar alphaApparent = alphaFeed_*rhoFeed_*apparentVolumeFeed_;
    const scalar cap = solidPacking_.maxApparentVolumeFraction();

    if (alphaApparent > cap + solidState_.checkTolerance())
    {
        FatalIOErrorInFunction(dict)
            << "solidFeed: porosity " << 1.0 - alphaFeed_ << " packs the"
            << " fresh feed to an apparent volume fraction of "
            << alphaApparent << ", above maxApparentVolumeFraction = " << cap
            << "; the lowest porosity this feed can have is "
            << 1.0 - cap/(rhoFeed_*apparentVolumeFeed_)
            << exit(FatalIOError);
    }
}


scalar SolidFeed::topUp(const label cellI) const
{
    const scalar skeletalRoom = alphaFeed_ - (1.0 - porosity_[cellI]);
    const scalar dm = skeletalRoom*rhoFeed_;

    if (!solidPacking_.capped())
    {
        return dm;
    }

    const scalar apparentRoom =
        solidPacking_.maxApparentVolumeFraction()
      - solidPacking_.apparentFraction(cellI);

    return min(dm, apparentRoom/apparentVolumeFeed_);
}


scalar SolidFeed::cellTemperature(const label cellI, const scalar H) const
{
    scalar totalYm = 0.0;
    forAll(Ym_, i)
    {
        totalYm += Ym_[i][cellI];
    }

    // H = totalYm Cp(T) T, the pairing SolidEnergy::storeH() uses.
    const basicSolidMixture& mixture = thermo_.composition();
    scalar T = T_[cellI];
    for (label iter = 0; iter < 100; ++iter)
    {
        const scalar Tnew = H/(totalYm*mixture.Cp(T, cellI));
        if (mag(Tnew - T) <= 1e-10*Tnew)
        {
            return Tnew;
        }
        T = Tnew;
    }

    FatalErrorInFunction
        << "solidFeed: Ts of fed cell " << cellI << " did not converge"
        << " (H = " << H << " J/m3, sum(Ym) = " << totalYm << " kg/m3, last"
        << " Ts = " << T << " K)" << exit(FatalError);

    return T;
}


// * * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * //

SolidFeed::SolidFeed
(
    const dictionary& coeffs,
    const SolidFields& solid,
    const SolidDiagnostics& solidDiagnostics,
    const SolidPacking& solidPacking
)
:
    mesh_(solid.mesh),
    thermo_(solid.thermo),
    T_(solid.T),
    rho_(solid.rho),
    Ym_(solid.Ym),
    Ys_(solid.Ys),
    solidH_(solid.solidH),
    porosity_(solid.porosity),
    solidState_(solid.state),
    solidDiagnostics_(solidDiagnostics),
    solidPacking_(solidPacking),
    active_(coeffs.isDict("solidFeed")),
    alphaFeed_(0),
    Tfeed_(0),
    rhoFeed_(0),
    hFeed_(0),
    apparentVolumeFeed_(0),
    fedMass_(0),
    fedEnthalpy_(0)
{
    if (active_)
    {
        readFeed(coeffs.subDict("solidFeed"));
    }
}


// * * * * * * * * * * * * * * * * Destructor  * * * * * * * * * * * * * * * //

SolidFeed::~SolidFeed()
{}


// * * * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

bool SolidFeed::feed()
{
    if (!active_)
    {
        return false;
    }

    const scalarField& V = mesh_.V();
    DynamicList<label> fedCells;
    DynamicList<scalar> fedH;
    scalar mass = 0.0;

    forAll(cells_, j)
    {
        const label cellI = cells_[j];
        const scalar dm = topUp(cellI);    // [kg/m3]
        if (dm <= 0)
        {
            continue;
        }

        forAll(Ym_, i)
        {
            Ym_[i][cellI] += Yfeed_[i]*dm;
        }
        fedCells.append(cellI);
        fedH.append(solidH_[cellI] + dm*hFeed_);
        mass += dm*V[cellI];
    }

    const label nFed = returnReduce(fedCells.size(), sumOp<label>());
    if (nFed == 0)
    {
        return false;
    }

    SolidState::deriveYiFromYm(Ym_, Ys_);

    forAll(fedCells, j)
    {
        const label cellI = fedCells[j];
        T_[cellI] = cellTemperature(cellI, fedH[j]);
        solidH_[cellI] = fedH[j];
    }

    // rho follows the new composition and Ts; porosity follows rho.
    thermo_.correct();
    porosity_.primitiveFieldRef() =
        SolidState::porosityFromMass
        (
            SolidState::totalMass(Ym_)(),
            rho_
        )().primitiveField();

    const label badCell = solidDiagnostics_.firstInvalidPorosity(porosity_);
    if (badCell != -1)
    {
        OStringStream context;
        context << "    a cell of the feed layer, or one whose rho the feed"
            << " changed; feed porosity = " << 1.0 - alphaFeed_;
        solidDiagnostics_.abort
        (
            "the mesh feed in SolidFeed::feed()",
            porosity_,
            badCell,
            context.str()
        );
    }

    reduce(mass, sumOp<scalar>());
    fedMass_ += mass;
    fedEnthalpy_ += mass*hFeed_;

    Info<< "solid feed: cells = " << nFed << ", mass = " << mass
        << " kg, enthalpy = " << mass*hFeed_ << " J; run totals "
        << fedMass_ << " kg, " << fedEnthalpy_ << " J" << endl;

    return true;
}


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace heterogeneousPyrolysisModels
} // End namespace Foam

// ************************************************************************* //
