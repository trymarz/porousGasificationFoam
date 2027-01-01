// Stop the run when the linear solve of a gas species failed (#582): called on
// the solution as solved, before clipping at 0 and renormalising hide it.
static void checkGasSpecieSolve(const volScalarField& Yi)
{
    // Far outside 0..1, past any undershoot or drift of the sum of fractions
    const scalar maxMagY = 2.0;

    label nBad = 0;
    scalar minY = GREAT;
    scalar maxY = -GREAT;

    for (const scalar y : Yi.primitiveField())
    {
        // Negated, so that NaN counts as bad too
        if (!(mag(y) <= maxMagY))
        {
            ++nBad;
        }
        minY = min(minY, y);
        maxY = max(maxY, y);
    }

    reduce(nBad, sumOp<label>());
    reduce(minY, minOp<scalar>());
    reduce(maxY, maxOp<scalar>());

    if (nBad)
    {
        FatalErrorInFunction
            << "The solve of gas species " << Yi.name() << " failed at time "
            << Yi.time().timeName() << ": its mass fraction is beyond +-"
            << maxMagY << " in " << nBad << " cells (min " << minY
            << ", max " << maxY << ")." << nl
            << "    If Yi uses PBiCG in system/fvSolution, try PBiCGStab;"
            << " otherwise reduce the time step."
            << exit(FatalError);
    }
}


// ************************************************************************* //
