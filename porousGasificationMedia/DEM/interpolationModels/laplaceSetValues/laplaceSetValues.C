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

/*
 * Hard set-values Laplacian interpolation. Cells with particles and cells
 * outside the solid region are pinned via setValues() and the solve fills the
 * gaps between them. Interface faces are disconnected first, so smoothing
 * cannot reach outside the solid region.
 */

#include "laplaceSetValues.H"
#include "surfaceInterpolate.H"
#include "fvmDdt.H"
#include "fvmLaplacian.H"
#include "processorPolyPatch.H"
#include "DynamicList.H"

namespace Foam
{

// Per-field key names: corrector count, and the solid-mask field's name and
// write option. Only Us's mask is written out.
template<class Type>
struct laplaceSetValuesKeys;

template<>
struct laplaceSetValuesKeys<vector>
{
    static word nCorrectors() { return "nLaplaceSetValuesCorrectors"; }
    static word solidOccupancyName() { return "solidVelocityInterpolationOccupancy"; }
    static IOobject::writeOption solidOccupancyWriteOpt()
    {
        return IOobject::AUTO_WRITE;
    }
};

template<>
struct laplaceSetValuesKeys<scalar>
{
    static word nCorrectors() { return "nLaplaceSetValuesLambdaCorrectors"; }
    static word solidOccupancyName() { return "solidLambdaInterpolationOccupancy"; }
    static IOobject::writeOption solidOccupancyWriteOpt()
    {
        return IOobject::NO_WRITE;
    }
};


template<class Type>
LaplaceSetValuesInterpolation<Type>::LaplaceSetValuesInterpolation
(
    const dictionary& dict,
    const fvMesh& mesh,
    GeometricField<Type, fvPatchField, volMesh>& fieldDEM,
    GeometricField<Type, fvPatchField, volMesh>& field,
    const volScalarField& nParticles,
    const volScalarField& porosityF,
    const Type& backgroundValue
)
:
    InterpolationModel<Type>
    (
        dict,
        mesh,
        fieldDEM,
        field,
        nParticles,
        porosityF,
        backgroundValue
    ),
    nSetValuesCorrectors_
    (
        dict.lookupOrDefault<label>
        (
            laplaceSetValuesKeys<Type>::nCorrectors(), 0
        )
    )
{}


template<class Type>
void LaplaceSetValuesInterpolation<Type>::interpolate()
{
    // Cells containing particles already hold the values YADE sent.
    this->field_ = this->fieldDEM_;

    // Mask of the connected solid (porosityF below the connected threshold).
    volScalarField connectedSolid
    (
        IOobject
        (
            laplaceSetValuesKeys<Type>::solidOccupancyName(),
            this->mesh_.time().timeName(),
            this->mesh_,
            IOobject::NO_READ,
            laplaceSetValuesKeys<Type>::solidOccupancyWriteOpt()
        ),
        pos(-(this->porosityF_ - scalar(this->solidPorosityCutoff_)))
    );

    // Interpolated to faces so interface faces can be detected: a face with
    // 0 < value < 1 has one solid and one non-solid side.
    surfaceScalarField connectedSolidAtFaces = fvc::interpolate(connectedSolid);

    // Diffusivity of the interpolation Laplacian. Only the matrix structure
    // affects the converged solution, not this magnitude.
    dimensionedScalar coeffD
    (
        "solidInterpolationDiffusivity",
        dimensionSet(0, 2, 0, 0, 0, 0, 0),
        1e-4
    );

    dimensionedScalar coeffDt
    (
        "solidInterpolationCorrectorDt",
        dimensionSet(0, 0, 1, 0, 0, 0, 0),
        1e-4
    );

    const dictionary controls(this->solverControls(this->field_.name()));

    Type oldInitialResidual(1e6*pTraits<Type>::one);
    bool solved = false;
    label keepSolving = 0;

    // Repeat until the residual is small and no longer moving, or 5 tries.
    while ((keepSolving < 5) && (!solved))
    {
        fvMatrix<Type> fieldLap
        (
            fvm::laplacian(coeffD, this->field_)
        );

        // Disconnect solid-region interface faces. Only upper() is zeroed:
        // upper()/lower() share storage on this symmetric matrix, so zeroing
        // both would flip it asymmetric.
        forAll(connectedSolidAtFaces, faceI)
        {
            if ((connectedSolidAtFaces[faceI] > 0) && (connectedSolidAtFaces[faceI] < 1))
            {
                fieldLap.upper()[faceI] = 0.0;
            }
        }

        // Same treatment on processor boundaries, for parallel runs.
        forAll(connectedSolidAtFaces.boundaryField(), patchI)
        {
            if (isA<processorPolyPatch>(this->mesh_.boundaryMesh()[patchI]))
            {
                forAll(connectedSolidAtFaces.boundaryField()[patchI], faceI)
                {
                    if
                    (
                        (connectedSolidAtFaces.boundaryField()[patchI][faceI] > 0)
                     && (connectedSolidAtFaces.boundaryField()[patchI][faceI] < 1)
                    )
                    {
                        fieldLap.boundaryCoeffs()[patchI][faceI] =
                            pTraits<Type>::zero;
                        fieldLap.internalCoeffs()[patchI][faceI] =
                            pTraits<Type>::zero;
                    }
                }
            }
        }

        // Rebuild the diagonal from the modified coefficients; clear the source.
        fieldLap.diag() = 0;
        fieldLap.negSumDiag();
        fieldLap.source() = pTraits<Type>::zero;

        fvMatrix<Type> fieldEqn
        (
            fieldLap
        );

        // DynamicList: List::append copies the whole list each call (#519).
        DynamicList<label> cellList(this->fieldDEM_.size());
        DynamicList<Type> valueList(this->fieldDEM_.size());

        forAll(this->fieldDEM_, cellI)
        {
            // Cells containing particles keep the DEM value.
            if (this->nParticles_[cellI] > 0.5)
            {
                cellList.append(cellI);
                valueList.append(this->fieldDEM_[cellI]);
            }
            // Cells outside the solid region hold the background value.
            else if (connectedSolid[cellI] < 0.5)
            {
                cellList.append(cellI);
                valueList.append(this->backgroundValue_);
            }
            // Cells left with a zero diagonal are disconnected from every
            // neighbour; pin them too rather than leave the matrix singular.
            else if (mag(fieldLap.diag()[cellI]) < SMALL)
            {
                cellList.append(cellI);
                valueList.append(this->backgroundValue_);
            }
        }

        const labelUList& cellUList = cellList;
        const UList<Type>& valueUList = valueList;

        // Apply the hard constraints collected above.
        fieldEqn.setValues(cellUList, valueUList);

        fieldEqn.relax();

        // A cell disconnected from every neighbour has a zero diagonal,
        // which symGaussSeidel divides by zero on -- pin it instead.
        forAll(fieldEqn.diag(), cellI)
        {
            scalar& diag = fieldEqn.diag()[cellI];

            if (!std::isfinite(diag) || mag(diag) < SMALL)
            {
                diag = 1.0;
                fieldEqn.source()[cellI] = this->backgroundValue_;
                this->field_[cellI] = this->backgroundValue_;
            }
        }

        SolverPerformance<Type> sp = fieldEqn.solve(controls);

        if
        (
            mag
            (
                mag(oldInitialResidual)
               /max(mag(sp.initialResidual()), VSMALL)
              - 1.0
            ) < 1e-1
         && mag(sp.initialResidual()) < 1e-3
        )
        {
            solved = true;
        }

        oldInitialResidual = sp.initialResidual();

        keepSolving++;
    }

    // Optional pseudo-time smoothing after the set-values solve.
    if (solved && nSetValuesCorrectors_ > 0)
    {
        fvMatrix<Type> fieldLap
        (
            fvm::laplacian(coeffD, this->field_)
        );

        forAll(connectedSolidAtFaces, faceI)
        {
            if ((connectedSolidAtFaces[faceI] > 0) && (connectedSolidAtFaces[faceI] < 1))
            {
                fieldLap.upper()[faceI] = 0.0;
            }
        }

        forAll(connectedSolidAtFaces.boundaryField(), patchI)
        {
            if (isA<processorPolyPatch>(this->mesh_.boundaryMesh()[patchI]))
            {
                forAll(connectedSolidAtFaces.boundaryField()[patchI], faceI)
                {
                    if
                    (
                        (connectedSolidAtFaces.boundaryField()[patchI][faceI] > 0)
                     && (connectedSolidAtFaces.boundaryField()[patchI][faceI] < 1)
                    )
                    {
                        fieldLap.boundaryCoeffs()[patchI][faceI] =
                            pTraits<Type>::zero;
                        fieldLap.internalCoeffs()[patchI][faceI] =
                            pTraits<Type>::zero;
                    }
                }
            }
        }

        fieldLap.diag() = 0;
        fieldLap.negSumDiag();
        fieldLap.source() = pTraits<Type>::zero;

        for (label corr = 0; corr < nSetValuesCorrectors_; ++corr)
        {
            fvMatrix<Type> fieldCorrectorEqn
            (
                fvm::ddt(coeffDt, this->field_)
              - fieldLap
            );

            fieldCorrectorEqn.solve(controls);
        }
    }

    this->field_.correctBoundaryConditions();
}

} // namespace Foam

template class Foam::LaplaceSetValuesInterpolation<Foam::vector>;
template class Foam::LaplaceSetValuesInterpolation<Foam::scalar>;
