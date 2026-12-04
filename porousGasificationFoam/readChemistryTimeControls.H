#ifndef READCHEMISTRYTIMECONTROLS_H
#define READCHEMISTRYTIMECONTROLS_H

if (mesh.lookupObject<dictionary>("chemistryProperties").found("gasChemistryTimeStepControl"))
{
    // Never had an effect (#367)
    WarningInFunction
        << "gasChemistryTimeStepControl is ignored and can be removed"
        << " from constant/chemistryProperties" << endl;
}

Switch solidChemistryTimeStepControl
(
    mesh.lookupObject<dictionary>
        ("chemistryProperties").lookupOrDefault("solidChemistryTimeStepControl", false)
);

#endif // READCHEMISTRYTIMECONTROLS_H
