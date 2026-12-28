// The gas chemistry is solved once per step, from the state the step starts
// from, as ddt(porosityRho, Yi) is. Solved again in a later pass, it would start
// from gas that already reacted, and the passes would not converge.
if (pimple.firstIter())
{
    addProfiling(gasChemistry, "pgf::YEqn::reaction");
    reaction->correct();
    endProfiling(gasChemistry);
}

#include "speciesTransport.H"
