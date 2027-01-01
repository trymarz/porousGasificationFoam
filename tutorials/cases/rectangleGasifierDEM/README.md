# rectangleGasifierDEM

`rectangleGasifier` with every piece of the DEM scaffold switched on, as the
acceptance case of the mesh-scaffold contract (#482 step 6, #498). The gas,
the solid chemistry, the mesh and the starting bed are rectangleGasifier's;
`Allrun` copies them from the checkout's `rectangleGasifier` and lays `overlay/` on top.
Operating values are provisional, as there.

## In terms of the contract (doc/theory-DEM.md → The mesh and its scaffold)

- **Scaffold.** One hexagonal layer of 4 mm spheres in the xz-plane, settled
  under gravity up to the feed level (`relax.py`, `demGeometry.py`).
- **Coverage (rule 3).** The spheres fill the whole bed, wall to wall, from the
  outlet up to the feed layer, so every solid cell has a sphere within reach.
- **Volume change (rule 1) and motion (rule 2).** `lambdaMode apparentVolume`
  sends each sphere r, and `coupled.py` sets radius = r0·λ. The spheres'
  velocity comes back as `Us`; no gas drag on them, by design.
- **Kinematics (rule 4).** Checked by `pgf contract --measure area` after
  the run, with the wood fed into the mesh read from `log.coupled`.
- **Split of boundaries (rule 5).** On the mesh: O₂ at the ports, gas out of
  the bottom, fresh wet wood added by the `solidFeed` layer (top cell row).
  In the DEM: gravity, the walls, the outlet as a grate (a wall only), removal
  of spheres whose cell has been not connected for 3 exchanges
  (`removeDisconnected`, #493) or that have shrunk below 0.2 of the fresh radius
  (`parkBelow`, #557), and refill of every column below the feed
  level from a pool of parked spares (`bedFeed.py`, #490).

## Run

    ./Allrun               # 0.5 s smoke run, 2 Yade + 2 OpenFOAM ranks
    ./Allrun --end 4000 --write 10   # longer; ask before anything over 10 minutes
    touch stop             # end at the next write; ./Allrun goes on from there
    ./Allclean

`log.coupled` carries the `[bedFeed]` removal and refill lines and the mesh's
`solid feed:` lines; `log.contract` the contract report; `log.checkGas` the
C/H/O balance, with the wood fed read from the log.
`log.checkEnergy` has the energy balance.
