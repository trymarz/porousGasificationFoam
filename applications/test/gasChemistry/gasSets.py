"""Gas sets and mixtures for the one-cell gas chemistry tests.

A step is (OpenFOAM equation, reversible, A, beta, Ta), in kmol, m3, s, K.
"a X^n" has coefficient a and order n; without ^n the order is the coefficient.
"""

H2, CO = (2.2e9, 0, 13110.42), (1e10, 0, 15155.16)


def shift(A):
    return ("CO + H2O = CO2 + H2", True, A, 0, 1510.705)


def whole(factor):
    """H2 and CO oxidation with whole orders, `factor` times the listed A."""
    return [("2 H2 + O2 = 2 H2O", True, H2[0]*factor, *H2[1:]),
            ("2 CO + O2 = 2 CO2", True, CO[0]*factor, *CO[1:])]


SMR = ("CH4 + H2O = CO + 3 H2", False, 3e8, 0, 15034.88)
CH4_O2 = [("CH4 + 1.5 O2 = CO + 2 H2O", False, 4.4e11, 0, 15155.16), SMR,
          ("CH4 + 0.5 O2 = CO + 2 H2", False, 4.99e13, 0, 24368.53)]
CH4_O2_1 = [("CH4 + 1.5 O2^1 = CO + 2 H2O", False, 4.4e11, 0, 15155.16), SMR,
            ("CH4 + 0.5 O2^1 = CO + 2 H2", False, 4.99e13, 0, 24368.53)]
TAR3 = ("tar + 3 O2 = 6 CO + 3 H2", False, 1.58e15, 0, 24368.53)
TAR1 = ("tar + 3 O2^1 = 6 CO + 3 H2", False, 1.58e15, 0, 24368.53)
PRESENT = whole(1) + [("CO + H2O = CO2 + H2", True, 2.35e10, 0, 34640.4)] + CH4_O2

# A and Ta fitted to heat-up times of detailed chemistry by fit.py, not published;
# the set in the tutorials, e.g. flameEquilibrium/base/constant/reactions
FIT = [("2 H2 + O2 = 2 H2O", True, 1.29e12, 0, 11131),
       ("2 CO + O2 = 2 CO2", True, 3.43e12, 0, 16968),
       ("CO + H2O = CO2 + H2", True, 4.78e11, 0, 32506),
       ("CH4 + 0.5 O2^1 = CO + 2 H2", False, 1.04e14, 0, 32054)]
FIT_TAR = ("tar + 3 O2^1 = 6 CO + 3 H2", False, 6.37e13, 0, 31945)
FIT_STEAM = [("CH4 + H2O = CO + 3 H2", False, 2.29e16, 0, 47176),
             ("tar + 6 H2O^1 = 6 CO + 9 H2", False, 3.57e20, 0, 60579)]


def half(reversible):
    return [("H2 + 0.5 O2 = H2O", reversible, *H2),
            ("CO + 0.5 O2 = CO2", reversible, *CO)]


SETS = {
    # the tutorials' set before they changed to `fitted`
    "present": PRESENT + [TAR3],
    # the same, tar oxidation first order in O2
    "tar_only": PRESENT + [TAR1],
    "int": whole(1) + [shift(277.8)] + CH4_O2 + [TAR3],
    "half_irr": half(False) + [shift(277.8)] + CH4_O2 + [TAR3],
    "half_rev": half(True) + [shift(277.8)] + CH4_O2 + [TAR3],
    "ord1_irr": [("H2 + 0.5 O2^1 = H2O", False, *H2),
                 ("CO + 0.5 O2^1 = CO2", False, *CO), shift(277.8)] + CH4_O2 + [TAR3],
    # orders as printed in the papers quoted in issue 464; zero coefficients
    # give the reverse step the orders that keep the equilibrium right
    "lit_rev": [("H2 + 0.5 O2^1 = H2O + 0 O2^0.5", True, *H2),
                ("CO + 0.5 O2^0.5 + 0 H2O^0.5 = CO2 + 0 H2O^0.5", True, *CO),
                shift(2778)] + CH4_O2 + [TAR1],
    "whole1": whole(1) + [shift(2778)] + CH4_O2_1 + [TAR1],
    "whole10": whole(10) + [shift(2778)] + CH4_O2_1 + [TAR1],
    "whole100": whole(100) + [shift(2778)] + CH4_O2_1 + [TAR1],
    "fitted": FIT + [FIT_TAR] + FIT_STEAM,
    # without the tar + steam step
    "fitted_nosteam": FIT + [FIT_TAR] + FIT_STEAM[:1],
}

MIXTURES = {  # moles
    "CO_lean": dict(CO=1, O2=1, H2O=.1, N2=3.76),
    "CO_rich": dict(CO=2, O2=.5, H2O=.1, N2=1.88),
    "H2_lean": dict(H2=1, O2=1, N2=3.76),
    "H2_rich": dict(H2=2, O2=.5, N2=1.88),
    "CH4_rich": dict(CH4=1, O2=.75, N2=2.82),
    "tar_rich": dict(tar=1, O2=3, N2=11.28),
    "CH4_steam": dict(CO=.3, H2=.2, CO2=.1, H2O=.35, CH4=.08),
    "tar_steam": dict(CO=.3, H2=.2, CO2=.1, H2O=.35, tar=.03),
    "shift": dict(CO=1, H2O=1),
    "producer": dict(CO=.25, H2=.25, CO2=.15, H2O=.2, CH4=.05, N2=.1, O2=.08),
    "pyro": dict(CO=.25, CO2=.15, H2=.1, H2O=.35, CH4=.08, tar=.03, O2=.12),
}
T0 = (1000, 1200, 1500, 2000)  # K
P0 = 1e5                       # Pa

SPECIES = ("N2", "H2O", "CO", "O2", "H2", "CO2", "CH4", "tar")
W = dict(N2=28.0134, H2O=18.0153, CO=28.0106, O2=31.9988, H2=2.01594,
         CO2=44.01, CH4=16.0428, tar=78.1147)
CHO = dict(N2=(0, 0, 0), H2O=(0, 2, 1), CO=(1, 0, 1), O2=(0, 0, 2),
           H2=(0, 2, 0), CO2=(1, 0, 2), CH4=(1, 4, 0), tar=(6, 6, 0))


def foam_reactions(name):
    """constant/reactions for one set."""
    out = ["species\n(\n    %s\n);\n\nreactions\n{" % " ".join(SPECIES)]
    for i, (eq, rev, A, beta, Ta) in enumerate(SETS[name]):
        kind = "reversible" if rev else "irreversible"
        out.append(f'    r{i}\n    {{\n        type     {kind}ArrheniusReaction;\n'
                   f'        reaction "{eq}";\n        A        {A};\n'
                   f'        beta     {beta};\n        Ta       {Ta};\n    }}')
    return "\n".join(out) + "\n}\n"
