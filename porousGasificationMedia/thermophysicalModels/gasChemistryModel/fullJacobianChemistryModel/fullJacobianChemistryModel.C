/*---------------------------------------------------------------------------*\
  =========                 |
  \\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\    /   O peration     | Website:  https://openfoam.org
    \\  /    A nd           |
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

#include "fullJacobianChemistryModel.H"

// * * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * //

template<class ReactionThermo, class ThermoType>
Foam::fullJacobianChemistryModel<ReactionThermo, ThermoType>::
fullJacobianChemistryModel
(
    ReactionThermo& thermo
)
:
    StandardChemistryModel<ReactionThermo, ThermoType>(thermo),
    Tlow_(SMALL),
    Thigh_(GREAT)
{
    for (const ThermoType& specie : this->specieThermo_)
    {
        narrowRange(specie, 0);
    }
}


// * * * * * * * * * * * * * Private Member Functions  * * * * * * * * * * * //

template<class ReactionThermo, class ThermoType>
template<class Thermo>
auto Foam::fullJacobianChemistryModel<ReactionThermo, ThermoType>::narrowRange
(
    const Thermo& specie,
    int
) -> decltype(specie.Tlow())
{
    Tlow_ = max(Tlow_, specie.Tlow());
    Thigh_ = min(Thigh_, specie.Thigh());
    return Tlow_;
}


template<class ReactionThermo, class ThermoType>
template<class Thermo>
Foam::scalar
Foam::fullJacobianChemistryModel<ReactionThermo, ThermoType>::narrowRange
(
    const Thermo&,
    long
)
{
    return Tlow_;
}


// * * * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

template<class ReactionThermo, class ThermoType>
void
Foam::fullJacobianChemistryModel<ReactionThermo, ThermoType>::checkTemperature
(
    const scalar T
) const
{
    if (!(T >= Tlow_ && T <= Thigh_))
    {
        throw invalidTemperature{T};
    }
}


template<class ReactionThermo, class ThermoType>
void Foam::fullJacobianChemistryModel<ReactionThermo, ThermoType>::derivatives
(
    const scalar t,
    const scalarField& c,
    scalarField& dcdt
) const
{
    checkTemperature(c[this->nSpecie_]);

    StandardChemistryModel<ReactionThermo, ThermoType>::derivatives
    (
        t, c, dcdt
    );
}


template<class ReactionThermo, class ThermoType>
void Foam::fullJacobianChemistryModel<ReactionThermo, ThermoType>::jacobian
(
    const scalar t,
    const scalarField& c,
    scalarField& dfdt,
    scalarSquareMatrix& dfdc
) const
{
    checkTemperature(c[this->nSpecie_]);

    // The species rows; sets c_ = max(c, 0) and returns the rates in dfdt
    StandardChemistryModel<ReactionThermo, ThermoType>::jacobian
    (
        t, c, dfdt, dfdc
    );

    const label n = this->nSpecie_;
    const scalarField& cPos = this->c_;
    const scalar T = c[n];
    const scalar p = c[n + 1];

    // dT/dt = -sum(h_i*w_i)/sum(c_i*cp_i), as in derivatives()
    scalar sumCCp = 0;
    scalar sumCDcpdT = 0;
    scalar sumHW = 0;
    scalar sumCpW = 0;
    for (label i = 0; i < n; ++i)
    {
        const ThermoType& specie = this->specieThermo_[i];
        const scalar cp = specie.cp(p, T);
        sumCCp += cPos[i]*cp;
        sumCDcpdT += cPos[i]*specie.dcpdT(p, T);
        sumHW += specie.ha(p, T)*dfdt[i];
        sumCpW += cp*dfdt[i];
    }
    const scalar dTdt = -sumHW/sumCCp;

    // Its derivatives by the concentrations and by T
    for (label j = 0; j <= n; ++j)
    {
        scalar sumHdW = 0;
        for (label i = 0; i < n; ++i)
        {
            sumHdW += this->specieThermo_[i].ha(p, T)*dfdc(i, j);
        }

        const scalar rest =
            j < n
          ? dTdt*this->specieThermo_[j].cp(p, T)
          : dTdt*sumCDcpdT + sumCpW;

        dfdc(n, j) = -(sumHdW + rest)/sumCCp;
    }

    // derivatives() has no explicit time dependence
    dfdt = Zero;
}


// ************************************************************************* //
