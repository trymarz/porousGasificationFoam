Info<< "Creating flow resistance" << nl << endl;

autoPtr<flowResistanceModel> flowResistance
(
    flowResistanceModel::New(porosityF, solidThermo)
);

autoPtr<gasInertiaModel> gasInertia
(
    gasInertiaModel::New(porosityF, solidThermo)
);
