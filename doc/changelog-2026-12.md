# December 2026

This page tells in plain words what changed in PGF in December 2026. Read it to follow the work without reading code; every number links to the change or issue behind it.

In short, the fire in the example cases became more realistic, and the bed of wood now sinks and refills instead of burning into holes. Two long runs have since shown that it stays full and alight. They also showed that such runs are too slow, so the work now goes into speed.

The gas, temperature and tar values from the gasifier runs on this page are provisional. Three faults found since in how the char reacts affect them, and the runs have to be repeated once these are fixed ([see below](#these-values-are-provisional)). What was merged in the new year is on the page for [January 2027](changelog-2027-01.md).

![Eight topics of the month and the number of merged changes per day, on one time line](img/changelog/2026-12/timeline.svg)

## The guides became a website

*2 to 5 December*

The guides were checked against the program and rewritten for people who are new to it ([#385](https://github.com/trymarz/porousGasificationFoam/pull/385)). They are now a website that you can search and read page by page, like a book ([#388](https://github.com/trymarz/porousGasificationFoam/pull/388)). The hardest topic, the heat that reactions give off or take up, got its own page ([#412](https://github.com/trymarz/porousGasificationFoam/pull/412)).

<div class="panels">

![Before: loose pages](img/changelog/2026-12/website-1.svg)
![Now: one website](img/changelog/2026-12/website-2.svg)

*Before, the guides were separate pages; now they are one website with parts, a menu, a search box and a next page button*

</div>

## Writing the guides uncovered mistakes

*4 and 5 December*

Explaining the program line by line showed places where it did something wrong:

- **Heat.** Two of the options for heat exchange passed too little heat between hot gas and the solid ([#415](https://github.com/trymarz/porousGasificationFoam/pull/415)).
- **Gas.** One option left out the gas that the solid gives off. It now stops the run and says so ([#420](https://github.com/trymarz/porousGasificationFoam/pull/420)).
- **Solid.** A feature meant to let the bed slump into a gap also left a copy of the top block in place, which made material out of nothing. No example used it, and it was taken out ([#427](https://github.com/trymarz/porousGasificationFoam/pull/427)).

Two more options did not start at all, and now they do ([#418](https://github.com/trymarz/porousGasificationFoam/pull/418)).

<div class="panels">

![Heat: too little before, the right amount now](img/changelog/2026-12/mistakes-1.svg)
![Gas: lost before, the run stops now](img/changelog/2026-12/mistakes-2.svg)
![Solid: one block too many](img/changelog/2026-12/mistakes-3.svg)

*Three mistakes as sketches: too little heat between gas and solid, gas that was lost, and one block of solid too many; the arrows are not to scale*

</div>

## Long simulations can be split

*14 to 21 December*

Simulations with moving spheres can take days. The spheres stand in for the moving bed; they are not real pieces of wood. On this page and in its pictures, "pieces" means these spheres. You can now stop such a simulation and continue it later, with practically the same result ([#432](https://github.com/trymarz/porousGasificationFoam/pull/432), [#481](https://github.com/trymarz/porousGasificationFoam/pull/481)). On a shared computer, a run now stays on the processor cores you give it ([#447](https://github.com/trymarz/porousGasificationFoam/pull/447)).

One slow step was found and fixed. A small test case now takes 101 instead of 185 seconds; another, which waits for the spheres most of the time, did not get faster ([#527](https://github.com/trymarz/porousGasificationFoam/pull/527)). Results are easier to look at too, with the gas and the pieces side by side ([#455](https://github.com/trymarz/porousGasificationFoam/pull/455)).

<div class="panels">

![A run in one go and in two parts](img/changelog/2026-12/long-runs-1.svg)
![Cores used before and now](img/changelog/2026-12/long-runs-2.svg)
![185 s before, 101 s now](img/changelog/2026-12/long-runs-3.svg)

*A run in two parts ends like a run in one go; PGF stays off cores that another user keeps busy; one small case runs almost twice as fast*

</div>

## The fire behaves more like a real one

*17 to 29 December*

In the example cases, gas burned far too slowly and often ended much too hot. That matters because the heat of the fire drives everything else in a gasifier.

First, the main reactions can now also run backwards, as they do in a real flame. This limits how hot the gas can get ([#457](https://github.com/trymarz/porousGasificationFoam/pull/457)). Then the reactions were fitted to a much more detailed model ([#477](https://github.com/trymarz/porousGasificationFoam/pull/477)), and the gas from heated wood now ends within about 80 K of it. [Gas reactions against detailed chemistry](gas-reaction-check.md) shows every mixture that was tested.

The chart below tests the reactions alone, not a whole gasifier. A small sealed box holds gas from heated wood, mixed with oxygen, at 1200 K. No heat gets out and nothing flows. The chart answers two questions: does the gas burn at the right moment, and does it end at the right temperature?

![Temperature of gas from heated wood burning with oxygen in a sealed box. The closer to the grey band, the better. Circles are PGF, lines a separate check program](img/changelog/2026-12/fire.svg)

How to read it:

- **Left to right is time in the simulation**, not the time the computer needed. The gas flares up within about two thousandths of a second, then changes slowly for the rest of the second. So each mark is ten times the one before (a *log scale*); on an ordinary scale, the flare-up would vanish into the left edge.
- **A steep rise is the gas burning.** The further right it is, the later the gas burns. The new reactions rise together with the detailed model, the old ones about 100 times later.
- **The right end is the final temperature.** From this start at 1200 K, the new reactions end within 10 K of the detailed model, the old ones about 400 K too hot.

Fast, realistic fire is also harder to calculate, and the program used to crash on it. That is fixed for the cases tested ([#471](https://github.com/trymarz/porousGasificationFoam/pull/471), [#476](https://github.com/trymarz/porousGasificationFoam/pull/476)). These are small tests; the check in a full reactor is still to come ([#467](https://github.com/trymarz/porousGasificationFoam/issues/467)).

### Extra rounds no longer start from burned gas

*28 December*

The program can calculate each time step in several rounds, to make the result more exact. But every extra round started the fire from gas that had already burned. The rounds then disagreed, and in a small test box the gas could heat up to an impossible 6000 K ([#565](https://github.com/trymarz/porousGasificationFoam/pull/565), [#564](https://github.com/trymarz/porousGasificationFoam/issues/564)).

Now all rounds use the same burning rates. In that test, 1, 2, 3 and 8 rounds give the same answer, 2808 K, which is the exact one. Runs with one round per step, such as the two long runs below, were never affected.

### The main loss of material is fixed

*28 December*

In one very hot run with pure oxygen, small amounts of material went missing while others appeared from nowhere. In each time step, the gases were moved with a flow that was slightly out of date. Now they are moved once more with the final flow of the step ([#560](https://github.com/trymarz/porousGasificationFoam/pull/560), [#524](https://github.com/trymarz/porousGasificationFoam/issues/524)).

In a 5-second repeat of that run, at most 0.02 % of the carbon, hydrogen or oxygen is unaccounted for. Before, it was up to 0.24 %. The extra work made that run about 8 % slower.

### Tar can now break down from heat, as an option

*29 December*

Real tar from wood breaks into gas when it gets hot enough. Our tar cannot, because benzene stands in for all of it, and benzene hardly breaks down below about 1500 K.

You can now add a second, fresh tar that does ([#568](https://github.com/trymarz/porousGasificationFoam/pull/568), [#567](https://github.com/trymarz/porousGasificationFoam/issues/567)). It comes as ready pieces for the input files, with a guide: [add tar that cracks from heat](tar-cracking.md). No example case uses it unless you add it.

In a small test that starts at 1100 K, 91 % of the fresh tar breaks down in half a second. That agrees with a separate calculation, so the program solves the reaction correctly. It does not show that the speed is right for real wood: two of its numbers could not be checked in the original paper yet.

## A simple test box revealed hidden errors

*18 and 19 December*

The simplest gasifier we could build is a plain box, with wood on top and oxygen from the sides ([#466](https://github.com/trymarz/porousGasificationFoam/pull/466)). In a box this simple, errors have nowhere to hide. Two showed up quickly:

- **First error.** With one solver setting, the gas suddenly became impossibly hot. This is fixed ([#492](https://github.com/trymarz/porousGasificationFoam/pull/492)).
- **Second error.** In an almost empty spot, the gas temperature fell in one jump and later shot up again. There is a remedy that you can switch on, but it has only had a short test ([#504](https://github.com/trymarz/porousGasificationFoam/pull/504)).

<div class="panels">

![The test box](img/changelog/2026-12/test-box-1.svg)
![First error: the temperature shot up](img/changelog/2026-12/test-box-2.svg)
![Second error: the temperature fell in one jump](img/changelog/2026-12/test-box-3.svg)

*The test box, and sketches of the gas temperature before and after for both errors; not to scale, the real box is four times as tall as it is wide*

</div>

## The bed of wood now stays full

*14 to 22 December*

In the test box, the bed sank at one fixed speed everywhere. The fire burned the char below the oxygen inlets faster than that, so holes opened along both walls and nothing filled them. In a real reactor the wood would sink into them.

Now it does. The bed follows the space that opens below it ([#496](https://github.com/trymarz/porousGasificationFoam/pull/496)), a layer at the top can add new wood ([#486](https://github.com/trymarz/porousGasificationFoam/pull/486)), and the bed can no longer be packed tighter than real wood ([#523](https://github.com/trymarz/porousGasificationFoam/pull/523)).

<div class="panels">

![Before: holes along both walls](img/changelog/2026-12/bed-1.svg)
![Now: the bed is full](img/changelog/2026-12/bed-2.svg)

*The bed cut through the middle. Before, after about 1100 s, holes ran down both walls and little char was left between them. Now, after about 750 s, the bed is full. Not to scale*

</div>

The rule that keeps each small box of the grid from overfilling was rewritten too. Before, a last trace of water in one box could hold back all the wood in it ([#508](https://github.com/trymarz/porousGasificationFoam/pull/508)). A tightly packed bed also could not slide down as one block ([#510](https://github.com/trymarz/porousGasificationFoam/pull/510)). Both are fixed. A trace of water can still hold the wood back in some steps, and that work goes on ([#506](https://github.com/trymarz/porousGasificationFoam/issues/506)).

The chart below shows how well the bed fills its holes. The computer divides the box into small cells, 200 of them below the oxygen inlets. A cell counts as *burnt out* when solid fills 2 % of it or less. A healthy bed has no such cells.

![Burnt-out cells below the oxygen inlets, in three versions of the test box without spheres. Lower is better; each dot is a saved moment of the run](img/changelog/2026-12/burnt-out-cells.svg)

The three lines are three versions of the same test box:

1. **Fixed speed everywhere.** The whole bed sinks at 0.2 mm per second, whatever burns below ([#463](https://github.com/trymarz/porousGasificationFoam/issues/463#issuecomment-7850359948)). After 1203 seconds, half of the cells are burnt out.
2. **The bed follows the fire, but jams.** This was an early version of [#496](https://github.com/trymarz/porousGasificationFoam/pull/496), run on 19 December ([results](https://github.com/trymarz/porousGasificationFoam/issues/494#issuecomment-7861857981)). The middle of the bed stayed full. Along both walls, the wood got stuck just above the inlets, so nothing fell into the holes below, and 27 cells burnt out.
3. **The jam is fixed.** This is the version of 21 December, with [#508](https://github.com/trymarz/porousGasificationFoam/pull/508), [#510](https://github.com/trymarz/porousGasificationFoam/pull/510) and [#523](https://github.com/trymarz/porousGasificationFoam/pull/523) ([results](https://github.com/trymarz/porousGasificationFoam/issues/494#issuecomment-7930462673)). No cell burnt out.

**Why the second version jammed.** The most likely cause is the last trace of water described above. When it dried up within one time step, the program held back everything in that cell, wood and char too ([#505](https://github.com/trymarz/porousGasificationFoam/issues/505)). The jam went away with the three changes together; they were not tested one by one.

**How far to trust the comparison.** The third run is shorter: its last saved moment is at 753 seconds, when the second version had only just begun to fail. A later run of the finished version lasted 12,003 seconds, and no cell was burnt out at any moment that was checked ([#463](https://github.com/trymarz/porousGasificationFoam/issues/463)). The three runs also started with differently packed beds, with about 144, 263 and 176 g of char below the inlets. So compare how the lines develop, not the exact numbers.

The version with spheres ("pieces") works alike. The pieces shrink as the wood around them burns, and the ones above follow. Where a spot burns out completely, its piece is taken away ([#495](https://github.com/trymarz/porousGasificationFoam/pull/495)), and spare pieces fill the top ([#491](https://github.com/trymarz/porousGasificationFoam/pull/491)).

**Why pieces are parked, not deleted.** A piece that leaves is not deleted, and no new one is created. It is *parked*: moved out of the way, where it touches nothing and takes no part in the run. When the top of the bed sinks, a parked piece returns there at full size.

- **The set of pieces stays the same.** In a large run, the pieces are divided between several processes that work side by side. All spares are made before the run starts, so no new piece has to be fitted into that divided set later ([#490](https://github.com/trymarz/porousGasificationFoam/issues/490)).
- **No wood is lost.** The pieces only show how the bed moves; the wood itself is counted in the grid. So a piece can leave the bottom and return at the top without moving any wood with it.

The number of spares is chosen before the run. If they run out while the bed still needs one, the run stops and says so.

A new example puts it all together ([#539](https://github.com/trymarz/porousGasificationFoam/pull/539)). In its first 10 seconds, spares were added but no piece had to leave yet; that step has only been seen in smaller tests.

<div class="panels">

![1. Pieces shrink and burn](img/changelog/2026-12/pieces-1.svg)
![2. Burnt-out pieces leave](img/changelog/2026-12/pieces-2.svg)
![3. Spares fill the top](img/changelog/2026-12/pieces-3.svg)

*Pieces near the oxygen shrink and burn, burnt-out pieces leave and the ones above sink, spares fill the top; a sketch, the real bed has thousands of pieces*

</div>

## Two long runs passed

*22 to 29 December*

Until now, the longest runs with a full bed were short. So we let the test box run twice for much longer, once without and once with spheres. The spheres ("pieces" in the table and the pictures) stand in for the moving bed and are not real pieces of wood. Both ended normally. The fire kept burning, and no hole opened below the oxygen inlets at any saved moment.

### These values are provisional

*Added on 2 January 2027*

After these runs, three faults were found in how the char reacts in this example. None is fixed yet, and how much each one changes the results has not been tested in a run:

- **Char reacts too fast with CO₂ and steam.** The speeds in the example are far above those measured for wood char. The gas then probably has too much CO and too little CO₂ and water ([#607](https://github.com/trymarz/porousGasificationFoam/issues/607)).
- **Oxygen is counted twice.** Char burns to CO and to CO₂. Each of the two reactions gets the whole supply of oxygen, when they should share it ([#606](https://github.com/trymarz/porousGasificationFoam/issues/606)).
- **One setting is easy to get wrong.** It says how much char surface the gas can reach. The guide does not say clearly what it is measured against, and the example probably has the wrong value ([#604](https://github.com/trymarz/porousGasificationFoam/issues/604)).

The walls of the box also took up heat radiation that they should have sent back. That is [fixed now](changelog-2027-01.md#the-walls-no-longer-swallow-heat), but both long runs still had it.

So treat every gas, temperature and tar value from a gasifier run on this page as provisional. How fast the bed burns depends on the same reactions. The [fire chart](#the-fire-behaves-more-like-a-real-one) is not affected, because the sealed box holds no char.

### What was run

Both runs use the same box and the same starting bed. Wood sinks from the top, oxygen enters through both side walls about halfway up, and the gas leaves at the bottom.

| | Without pieces | With pieces |
|---|---|---|
| Simulated time | 12,003 s | 4,000 s |
| Computing time | 2.2 days | 5.7 days |
| Processor cores | 1 | 4 |
| Results | [#463](https://github.com/trymarz/porousGasificationFoam/issues/463#issuecomment-8061711215) | [#498](https://github.com/trymarz/porousGasificationFoam/issues/498#issuecomment-8142383956) |

<details>
<summary>More about the setup</summary>

- **Box:** 0.2 m wide and 0.8 m tall, one thin layer deep. The grid has 400 cells of 20 mm.
- **Oxygen:** pure, 0.084 g per second, a quarter of what it would take to burn the wood completely.
- **Wood:** 10 % of its weight is water. The planned supply is 0.24 g of dry wood per second.
- **How the bed moves:** without pieces, it is drawn down at the bottom and sinks into the space that opens ([#496](https://github.com/trymarz/porousGasificationFoam/pull/496)). With pieces, it rests on a grate, and wood is only added where there is room at the top ([#539](https://github.com/trymarz/porousGasificationFoam/pull/539)).
- **Pieces:** round, 4 mm in radius when fresh. There were 2,756 in the bed after 10 s and 5,508 at the end. In between, 2,820 spares were added and none was taken out.
- **Time step:** without pieces, 0.0005 s for the first 3 s, then 0.001 s; with pieces, 0.0005 s.

These are test values, not those of a real gasifier. The cases are [`rectangleGasifier`](../tutorials/cases/rectangleGasifier) and [`rectangleGasifierDEM`](../tutorials/cases/rectangleGasifierDEM).

</details>

### How the runs went

**Without pieces.** After about 1,000 seconds, the fire hardly changed: the hottest gas and the hottest wood cooled by only about 10 K until the end. After 4,000 seconds, no gas changed by more than 0.7 of a percentage point. Only the bed was still changing ([see below](#why-the-bed-without-pieces-kept-gaining-wood)).

**With pieces.** This fire is less even. The hottest wood cooled from about 1550 K to 1420 K in the first 1,500 seconds, then went up and down between about 1420 and 1490 K. The gas needed about 2,000 seconds to settle, and the wood in the bed about 3,000. Char still fell a little, by about 2 g per 1,000 seconds.

<div class="panels">

![Gas leaving the bed without pieces: 60 % CO, 21 % H₂, 13 % CO₂ and 5 % CH₄ after 4,000 s](img/changelog/2026-12/long-gas-1.svg)
![Gas leaving the bed with pieces: 55 % CO, 18 % H₂, 19 % CO₂ and 6 % CH₄ after 4,000 s](img/changelog/2026-12/long-gas-2.svg)

*What the gas is made of, as it leaves at the bottom. Both runs settle; after that, the lines are flat*

</div>

<div class="panels">

![Hottest gas over time: steady near 1,720 K without pieces, between about 1,500 and 1,750 K with pieces](img/changelog/2026-12/long-temp-1.svg)
![Hottest wood or char over time: steady near 1,535 K without pieces, between about 1,420 and 1,490 K with pieces](img/changelog/2026-12/long-temp-2.svg)

*The hottest spot in the bed, read every 50 seconds. Without pieces it is steady, with pieces it jumps up and down*

</div>

The pictures below show the whole box from the front. The small triangles mark the oxygen inlets. Once the hot start has faded, the fire sits at the inlets in both runs, and the wood above it stays cold.

<div class="panels">

![Temperature of the wood and char without pieces, from 3 s to 12,003 s](img/changelog/2026-12/long-bed-heat-1.svg)
![Temperature of the wood and char with pieces, from 10 s to 4,000 s](img/changelog/2026-12/long-bed-heat-2.svg)

*Temperature of the wood and char. Darker is hotter. The hot start of the test fades within the first 1,000 seconds*

</div>

### Why the bed without pieces kept gaining wood

With pieces, the amount of wood in the bed levelled off. Without them, it was still growing at the end:

![Wood in the bed during the two long runs: with spheres it levels off, without them it still grows slowly at the end](img/changelog/2026-12/long-wood.svg)

The likely reason is what happens at the bottom of the box:

- **Without pieces, the bottom is open.** The bed is drawn out there at a set pace, 2 cm every 1,000 seconds, however much has burned. This pulls the whole bed down. In the middle, far from the oxygen, wood passes the fire before it has turned into char.
- **With pieces, the bottom is closed.** The bed rests on a grate, and new wood comes in only where old wood was used up. The bed cannot be pulled past the fire, so the amount of wood levels off.

The pictures fit this. Without pieces, a tongue of wood grows down the middle until the end. With pieces, it stays short: it grows only a little between 2,000 and 4,000 seconds.

<div class="panels">

![Share of wood without pieces: a tongue of wood reaches almost to the bottom at 12,003 s](img/changelog/2026-12/long-bed-where-1.svg)
![Share of wood with pieces: the tongue of wood stays short](img/changelog/2026-12/long-bed-where-2.svg)

*Where the solid is still wood (dark) and where it is already char (light). The wood at the top is a little lighter because it holds 10 % water*

</div>

After 12,003 seconds, the tongue had only just reached the bottom. So this bed was still filling with wood, by about 12 g per 1,000 seconds. It may level off once wood also leaves at the bottom, but the run was too short to show it. The reason itself is read from the program and the pictures ([explanation](https://github.com/trymarz/porousGasificationFoam/issues/498#issuecomment-8144863714)).

**Closing the bottom almost stopped the growth (29 December).** A new run continues from the end of the long one for 4,000 seconds, with only one change: nothing is drawn out at the bottom any more. The wood now grows by about 1 g per 1,000 seconds, ten times more slowly than before ([results](https://github.com/trymarz/porousGasificationFoam/issues/463#issuecomment-8182454256)). So the reason given above explains most of the growth. Where the small rest comes from is not known. The bed also kept the wood it had already gathered.

### How much of the gas we put in ourselves

*29 December*

When wood gets hot, it breaks down into char, tar and gases. How much of each it gives is not calculated; we type it in. The numbers in the example are assumed. They add up correctly, but they don't come from a measurement.

That matters more than we thought, because much of this gas leaves the box without reacting. Without pieces, about three quarters of the methane and two thirds of the tar get out unchanged. With pieces, it is more than 90 % of both ([#463](https://github.com/trymarz/porousGasificationFoam/issues/463#issuecomment-8182404809)). Most of the oxygen burns at the walls, and the middle of the box stays cool.

So the gas at the outlet partly shows what we put in. **If it looks like a measured gas, that alone does not prove the model right.**

Six more runs without pieces changed one number at a time:

- **Methane from the wood.** In three of them, each extra 2 % of the wood's weight given off as methane added about 1.5 percentage points of methane at the outlet ([results](https://github.com/trymarz/porousGasificationFoam/issues/463#issuecomment-8162894564)). In another run, doubling it from 4 to 8 % added 3.7 points.
- **How fast char reacts with CO₂.** Three times slower gave 3.6 points less CO, three times faster 2.9 points more.

**Where the oxygen enters matters more.** Oxygen blown in from below did not burn where the char at the bottom had cooled down, and 10 % or more of the outlet gas was unused oxygen. In this box, it has to enter where the bed is already hot.

### The two runs in numbers

These values are [provisional](#these-values-are-provisional).

The gas is given without its water and tar, in percent by volume, averaged over the last 50 seconds in every column. The material gap is the largest share of carbon, hydrogen or oxygen that is not accounted for:

| | Without, 4,003 s | Without, 12,003 s | With, 4,000 s |
|---|---|---|---|
| CO | 59.8 % | 59.2 % | 54.6 % |
| H₂ | 21.2 % | 21.3 % | 18.5 % |
| CO₂ | 13.2 % | 13.7 % | 18.7 % |
| CH₄ | 5.0 % | 5.1 % | 6.2 % |
| O₂ | 0.7 % | 0.7 % | 2.1 % |
| Hottest gas | 1721 K | 1721 K | 1688 K |
| Hottest wood or char | 1534 K | 1533 K | 1487 K |
| Wood in the bed | 445 g | 544 g | 479 g |
| Largest material gap | 0.42 % | 0.41 % | 0.58 % |

One checking tool reported a very bad number after the run with pieces. The tool was wrong, not the run ([see below](#the-check-was-wrong-not-the-run)).

### What the runs show, and what they do not

**What this shows**

- The program can run a full, burning bed for one to three hours of simulated time without crashing.
- The bed keeps refilling the space that the fire opens, with and without pieces.
- In both runs, the fire keeps burning at the inlets and the gas settles. With pieces, the amount of wood settles too.
- Two different ways of moving the bed lead to a similar fire. The gas is similar but not the same: with pieces, it has 5 percentage points less CO and 5 more CO₂.

**What it does not show yet**

- **That the gas is right.** Much of it follows from what we assumed about the wood ([see above](#how-much-of-the-gas-we-put-in-ourselves)).
- **That the bed without pieces settles.** It was still gaining wood at the end. With the bottom closed, it still gains a little ([see above](#why-the-bed-without-pieces-kept-gaining-wood)).
- **That all heat is accounted for.** A heat balance cannot be made from the saved data: the heat lost through the walls and by radiation was not recorded.
- **That all material is accounted for.** Much of the gap probably comes from the checking tool. Without pieces, it leaves out some gas exchange at the oxygen inlets, and a hand estimate brings the gap below 0.1 % ([#524](https://github.com/trymarz/porousGasificationFoam/issues/524#issuecomment-8145543431)). With pieces, a 5-second test that counted every step closed to within 0.004 %, but the long run was not checked that way. Both runs were also made before the fix for lost material ([#560](https://github.com/trymarz/porousGasificationFoam/pull/560)).
- **That a finer grid gives the same result.** That test is still to come ([#463](https://github.com/trymarz/porousGasificationFoam/issues/463)).

## Making runs faster

*28 December*

The long run with pieces took almost six days for 4,000 simulated seconds. That is too slow for trying many settings. Two changes now help, and one new problem was found.

### What slowed the long run down

The run became about four times slower while the number of pieces grew. Small, burnt-down leftovers gathered at the walls below the oxygen inlets, and that pile may be the reason. The leftovers hardly change how the bed sinks there, so they do no harm to the result.

<div class="panels">

![Leftovers pile up](img/changelog/2026-12/pile-1.svg)
![More pieces](img/changelog/2026-12/pile-2.svg)
![A slower run](img/changelog/2026-12/pile-3.svg)

*Leftovers gather at both walls (a sketch), the number of pieces grows, and each simulated second takes longer*

</div>

### Almost used-up pieces are taken out

Leftovers no longer have to pile up. A piece can now leave once it has shrunk below a fifth of its fresh radius ([#562](https://github.com/trymarz/porousGasificationFoam/pull/562)). The wood it stood for is not lost: it stays in the grid of small boxes and goes on burning there.

The new example with pieces uses this rule; elsewhere it is off unless you turn it on. In a test of 20 simulated seconds, the bed hardly changed. How much time the rule saves in a long run has not been shown yet.

### The two programs swap numbers less often

Two programs work together in a run with pieces. One calculates the fire, the other moves the pieces. Until now they swapped their numbers at every time step, although the pieces hardly move in one step.

A new setting lets them swap only every few steps ([#558](https://github.com/trymarz/porousGasificationFoam/pull/558)). In a test of 5 simulated seconds, swapping every 10 steps made each step about 30 % shorter, and the bed sank at nearly the same speed. The setting is off unless you turn it on, and longer runs still have to confirm the result.

<div class="panels">

![Every step before, every 10 steps now](img/changelog/2026-12/swap-1.svg)
![23.4 ms before, 16.5 ms now](img/changelog/2026-12/swap-2.svg)

*The two programs swap numbers less often (a sketch), and each time step takes less real time (measured in the test box with pieces)*

</div>

### What is still slow

A run with pieces becomes about 1.5 times slower after it is stopped and resumed. The results stay the same, and the cause is not known yet ([#566](https://github.com/trymarz/porousGasificationFoam/issues/566)). More ideas for speed are being tested; they are under [What comes next](#what-comes-next).

## Work behind the scenes

*15 to 28 December*

Some changes don't alter any result. They make long runs easier to start, to check and to speed up:

- **One file for the server.** PGF and everything it needs fit into a single file that runs on a shared computer without a separate installation ([#442](https://github.com/trymarz/porousGasificationFoam/pull/442), [#453](https://github.com/trymarz/porousGasificationFoam/pull/453)).
- **Checks after a run.** One tool tests whether the spheres and the grid still describe the same bed ([#487](https://github.com/trymarz/porousGasificationFoam/pull/487)). Another finds spots where the gas is hotter than burning can make it ([#501](https://github.com/trymarz/porousGasificationFoam/pull/501)). The first tool had two mistakes of its own ([see below](#the-check-was-wrong-not-the-run)).
- **A clock for every part of the program.** It shows where the time goes, so we know what to speed up ([#513](https://github.com/trymarz/porousGasificationFoam/pull/513)).
- **Steadier automatic tests.** Every change is tested before it goes in. They now rarely depend on outside download servers, whose failures used to stop them ([#461](https://github.com/trymarz/porousGasificationFoam/pull/461)).

### The check was wrong, not the run

*28 December*

After the long run with pieces, a checking tool reported a number that looked very bad: 18.8, where 1 would be perfect. The simulation was fine. The tool had two mistakes, and both are now fixed ([#547](https://github.com/trymarz/porousGasificationFoam/issues/547), [#551](https://github.com/trymarz/porousGasificationFoam/pull/551)).

The program describes the same bed twice. Spheres, called "pieces" here, show how the wood moves, and a grid of small boxes works out how it burns. When wood burns, the pieces shrink and the boxes lose wood. The tool divides one loss by the other. If both lose the same, the answer is 1.

<div class="panels">

![As pieces](img/changelog/2026-12/check-1.svg)
![As small boxes](img/changelog/2026-12/check-2.svg)

*One bed, described twice (a sketch): both should lose the same amount of wood*

</div>

**The first mistake: forgotten wood.** Fresh wood is added all the time, so the bed always looks almost full. To know how much has burned, you must also count the wood that was added. The tool did that for the pieces but not for the boxes, so the boxes seemed to have burned almost nothing. Now it counts the added wood on both sides.

<div class="panels">

![Before: 18.8](img/changelog/2026-12/check-feed-1.svg)
![Now: 1.00](img/changelog/2026-12/check-feed-2.svg)

*Wood used up in the long run, in cm² of piece area: the tool now also counts the wood added to the boxes*

</div>

**The second mistake: a number where it means nothing.** The answer should be 1 only if the pieces shrink as the wood burns. In some cases the wood gets lighter but keeps its size. Then the pieces lose nothing, and 1 is the wrong goal. Now the tool gives no number there and says why.

<div class="panels">

![Wood that shrinks](img/changelog/2026-12/check-when-1.svg)
![Wood that gets lighter](img/changelog/2026-12/check-when-2.svg)
![Half-burnt wood](img/changelog/2026-12/check-when-3.svg)

*When the number makes sense, when it does not, and why volume is the fairer measure*

</div>

Measuring by area makes half-burnt pieces look less burnt than they are, so volume is fairer. By volume, the long run gives 1.06. The extra 6 % most likely comes from the first bed, which was packed a little looser than the wood added later.

## What is still open

As of 29 December; the page for [January 2027](changelog-2027-01.md#what-is-still-open) has the newer list:

- The fix for missing material has been tested for 5 seconds in a very hot run. The fix for extra rounds ran for 3 seconds in a similar case. Longer runs still have to confirm both ([#560](https://github.com/trymarz/porousGasificationFoam/pull/560), [#565](https://github.com/trymarz/porousGasificationFoam/pull/565)).
- The gas that heated wood gives off is assumed, not measured, and much of it reaches the outlet unchanged. Runs with other values are under way ([#463](https://github.com/trymarz/porousGasificationFoam/issues/463#issuecomment-8182404809)).
- Runs with pieces get slower after a resume ([#566](https://github.com/trymarz/porousGasificationFoam/issues/566), [see above](#what-is-still-slow)).
- In some cases, spheres are taken out and put back without end ([#540](https://github.com/trymarz/porousGasificationFoam/issues/540)). This did not happen in the long run.
- A full bed that is pushed sideways slowly loses material ([#541](https://github.com/trymarz/porousGasificationFoam/issues/541)).
- A finished run that is started again by mistake can be hard to continue ([#542](https://github.com/trymarz/porousGasificationFoam/issues/542)).
- If the part that moves the pieces fails right at the start, the run can hang instead of stopping ([#550](https://github.com/trymarz/porousGasificationFoam/issues/550)).
- In the test box, one choice for the amount of methane from the wood stops the run at the start, because of a rounding error ([#559](https://github.com/trymarz/porousGasificationFoam/issues/559)).

If you run your own cases, note that some settings have new names. The program stops and tells you the new name ([#532](https://github.com/trymarz/porousGasificationFoam/pull/532)).

## What comes next

<div class="panels">

![1. Now](img/changelog/2026-12/next-1.svg)
![2. Next, in the simple box](img/changelog/2026-12/next-2.svg)
![3. After that](img/changelog/2026-12/next-3.svg)

*The order of the next steps, without dates*

</div>

**Faster runs come first.** Wood needs about 4,000 simulated seconds to pass through the box once. With pieces that takes almost six days, and the goal is about one day ([#546](https://github.com/trymarz/porousGasificationFoam/issues/546)). Swapping numbers less often was the first step, and taking out almost used-up pieces the second; a long run still has to show how much time they save. These ideas are being tested and are not part of the program yet:

- **Calmer pieces.** They only need to show roughly how the bed sinks, so their bouncing is damped and only their average speed counts ([#555](https://github.com/trymarz/porousGasificationFoam/issues/555)). Together with longer time steps and rarer swaps, this made a 300-second test about four times faster, 14 instead of 59 seconds of computing per simulated second. The fire stayed the same, but the bed refilled 11 to 21 % more slowly ([results](https://github.com/trymarz/porousGasificationFoam/issues/555#issuecomment-8157215205)). Over another 2,000 seconds, the gas stayed as it was in the long run ([results](https://github.com/trymarz/porousGasificationFoam/issues/555#issuecomment-8182405150)).
- **Longer time steps** once the fire is burning. In the box without pieces, steps twice as long made the run about twice as fast.
- **A bed that sinks as fast as it burns.** Early in a run, the pieces sink only about half as fast as they should ([#556](https://github.com/trymarz/porousGasificationFoam/issues/556)). This is about a better result, not speed.

**Then come more tests in the simple box**, with different amounts of gas from the wood and with finer cells ([#463](https://github.com/trymarz/porousGasificationFoam/issues/463)), and a check of the new fire in a long run ([#467](https://github.com/trymarz/porousGasificationFoam/issues/467)).

**A round gasifier is planned** ([#569](https://github.com/trymarz/porousGasificationFoam/issues/569)). Our test gasifiers are flat, like a thin slice of a long trench, but real ones are round. In a round one, the same narrow middle squeezes the bed much more. The idea is to calculate one thin wedge of the round shape, like a slice of cake. This is only a plan so far; nothing has been run.

A full gasifier follows when the list of checks before it is done ([#499](https://github.com/trymarz/porousGasificationFoam/issues/499)). The [roadmap](https://github.com/trymarz/porousGasificationFoam/issues/469) keeps the order.

## All changes

<details>
<summary>All 94 changes, with their issues and commits</summary>

**Guides and website**

- [#385](https://github.com/trymarz/porousGasificationFoam/pull/385) docs: docs round 2, checked against the code and made easier to read. Solves [#378](https://github.com/trymarz/porousGasificationFoam/issues/378). Commit [`acaff7e`](https://github.com/trymarz/porousGasificationFoam/commit/acaff7e9485e0cb34139ac30802b4c122a6b0f32).
- [#388](https://github.com/trymarz/porousGasificationFoam/pull/388) docs: documentation website built from doc/ with MkDocs Material. Solves [#387](https://github.com/trymarz/porousGasificationFoam/issues/387). Related: [#368](https://github.com/trymarz/porousGasificationFoam/issues/368), [#383](https://github.com/trymarz/porousGasificationFoam/issues/383), [#386](https://github.com/trymarz/porousGasificationFoam/issues/386). Commit [`5ce8959`](https://github.com/trymarz/porousGasificationFoam/commit/5ce8959259a45d3c9fd50e8456245cb0e4e20a9e).
- [#389](https://github.com/trymarz/porousGasificationFoam/pull/389) docs: round 3, fresh-install fixes, stale text, structure by kind of doc. Solves [#386](https://github.com/trymarz/porousGasificationFoam/issues/386). Related: [#366](https://github.com/trymarz/porousGasificationFoam/issues/366), [#368](https://github.com/trymarz/porousGasificationFoam/issues/368), [#378](https://github.com/trymarz/porousGasificationFoam/issues/378), [#383](https://github.com/trymarz/porousGasificationFoam/issues/383), [#387](https://github.com/trymarz/porousGasificationFoam/issues/387), [#388](https://github.com/trymarz/porousGasificationFoam/pull/388). Commit [`de8f6f2`](https://github.com/trymarz/porousGasificationFoam/commit/de8f6f2552adf4efc170a5cd1ae18cecc6c8a9a4).
- [#391](https://github.com/trymarz/porousGasificationFoam/pull/391) docs: round 4, site layout and reading. Solves [#390](https://github.com/trymarz/porousGasificationFoam/issues/390). Related: [#392](https://github.com/trymarz/porousGasificationFoam/issues/392). Commit [`520cf97`](https://github.com/trymarz/porousGasificationFoam/commit/520cf97067f7e889d578b2019af3b5c8fe585740).
- [#394](https://github.com/trymarz/porousGasificationFoam/pull/394) docs: round 5, theory.md run-through. Solves [#393](https://github.com/trymarz/porousGasificationFoam/issues/393). Commit [`4ae81e7`](https://github.com/trymarz/porousGasificationFoam/commit/4ae81e785d8fc9a50fe1bef3a82dbb32f0c39c2c).
- [#396](https://github.com/trymarz/porousGasificationFoam/pull/396) docs: round 6, theory.md history in detail boxes. Solves [#395](https://github.com/trymarz/porousGasificationFoam/issues/395). Related: [#53](https://github.com/trymarz/porousGasificationFoam/issues/53), [#92](https://github.com/trymarz/porousGasificationFoam/issues/92), [#98](https://github.com/trymarz/porousGasificationFoam/issues/98), [#105](https://github.com/trymarz/porousGasificationFoam/issues/105), [#114](https://github.com/trymarz/porousGasificationFoam/issues/114), [#132](https://github.com/trymarz/porousGasificationFoam/issues/132), [#200](https://github.com/trymarz/porousGasificationFoam/issues/200), [#201](https://github.com/trymarz/porousGasificationFoam/issues/201), [#204](https://github.com/trymarz/porousGasificationFoam/issues/204), [#209](https://github.com/trymarz/porousGasificationFoam/issues/209), [#212](https://github.com/trymarz/porousGasificationFoam/issues/212), [#225](https://github.com/trymarz/porousGasificationFoam/issues/225), [#226](https://github.com/trymarz/porousGasificationFoam/issues/226), [#305](https://github.com/trymarz/porousGasificationFoam/issues/305), [#313](https://github.com/trymarz/porousGasificationFoam/issues/313), [#330](https://github.com/trymarz/porousGasificationFoam/issues/330). Commit [`eb67556`](https://github.com/trymarz/porousGasificationFoam/commit/eb675565d495c3beaa53b2bbc436e19b4ae42868).
- [#398](https://github.com/trymarz/porousGasificationFoam/pull/398) docs: round 7, boxes for the rest of the theory pages. Solves [#397](https://github.com/trymarz/porousGasificationFoam/issues/397). Related: [#165](https://github.com/trymarz/porousGasificationFoam/pull/165), [#271](https://github.com/trymarz/porousGasificationFoam/issues/271), [#273](https://github.com/trymarz/porousGasificationFoam/pull/273), [#335](https://github.com/trymarz/porousGasificationFoam/pull/335), [#396](https://github.com/trymarz/porousGasificationFoam/pull/396). Commit [`b99a543`](https://github.com/trymarz/porousGasificationFoam/commit/b99a5435037303dbd1a528033a42a0f5f1482d28).
- [#400](https://github.com/trymarz/porousGasificationFoam/pull/400) docs: round 8, boxes for the DEM pages. Solves [#399](https://github.com/trymarz/porousGasificationFoam/issues/399). Related: [#43](https://github.com/trymarz/porousGasificationFoam/pull/43), [#206](https://github.com/trymarz/porousGasificationFoam/issues/206), [#229](https://github.com/trymarz/porousGasificationFoam/issues/229), [#230](https://github.com/trymarz/porousGasificationFoam/issues/230), [#235](https://github.com/trymarz/porousGasificationFoam/pull/235), [#273](https://github.com/trymarz/porousGasificationFoam/pull/273), [#329](https://github.com/trymarz/porousGasificationFoam/pull/329). Commit [`cbc7e2d`](https://github.com/trymarz/porousGasificationFoam/commit/cbc7e2d167d6a21f43b3d9f5a8db839951e22454).
- [#403](https://github.com/trymarz/porousGasificationFoam/pull/403) docs: round 9, pipe/cylinder kf warning and [#383](https://github.com/trymarz/porousGasificationFoam/issues/383) leftovers. Solves [#401](https://github.com/trymarz/porousGasificationFoam/issues/401), [#383](https://github.com/trymarz/porousGasificationFoam/issues/383). Related: [#379](https://github.com/trymarz/porousGasificationFoam/issues/379), [#385](https://github.com/trymarz/porousGasificationFoam/pull/385), [#389](https://github.com/trymarz/porousGasificationFoam/pull/389), [#402](https://github.com/trymarz/porousGasificationFoam/issues/402). Commit [`d06c006`](https://github.com/trymarz/porousGasificationFoam/commit/d06c0065788daed09dbdade3d21cf74b81b0a55b).
- [#404](https://github.com/trymarz/porousGasificationFoam/pull/404) docs: move the site build to Zensical. Solves [#392](https://github.com/trymarz/porousGasificationFoam/issues/392). Commit [`e786bfa`](https://github.com/trymarz/porousGasificationFoam/commit/e786bfaedb6b71a8c0e69c26b36930b9f84f15c8).
- [#406](https://github.com/trymarz/porousGasificationFoam/pull/406) docs: round 10, install pages, phone figures, flipped cells ([#342](https://github.com/trymarz/porousGasificationFoam/issues/342)). Related: [#342](https://github.com/trymarz/porousGasificationFoam/issues/342). Commit [`bf188df`](https://github.com/trymarz/porousGasificationFoam/commit/bf188dfc7e425ea88dcf326bd2aa68f3379f9b16).
- [#408](https://github.com/trymarz/porousGasificationFoam/pull/408) docs: absolute and sensible enthalpy box with two Sankey figures. Commit [`b6c9b93`](https://github.com/trymarz/porousGasificationFoam/commit/b6c9b93273ee2dc367d7f6e3d94876e2ebbc7bb0).
- [#410](https://github.com/trymarz/porousGasificationFoam/pull/410) docs: round 11, solid energy and chemistry readability. Commit [`3d396d4`](https://github.com/trymarz/porousGasificationFoam/commit/3d396d49696e525f02a74d19385c80b31204cfa5).
- [#412](https://github.com/trymarz/porousGasificationFoam/pull/412) docs: explanation page on heatOfReaction. Solves [#413](https://github.com/trymarz/porousGasificationFoam/issues/413). Related: [#411](https://github.com/trymarz/porousGasificationFoam/issues/411). Commit [`70ba643`](https://github.com/trymarz/porousGasificationFoam/commit/70ba64370979485c6dc2ca111502d397f72ac390).
- [#425](https://github.com/trymarz/porousGasificationFoam/pull/425) docs: how-to on choosing a constant heatOfReaction. Solves [#411](https://github.com/trymarz/porousGasificationFoam/issues/411). Related: [#421](https://github.com/trymarz/porousGasificationFoam/pull/421). Commit [`b02f256`](https://github.com/trymarz/porousGasificationFoam/commit/b02f256b8d6e93d8681f0b7868235e53176253a0).
- [#426](https://github.com/trymarz/porousGasificationFoam/pull/426) docs: correct the flipped-cell and bed-collapse descriptions. Related: [#342](https://github.com/trymarz/porousGasificationFoam/issues/342), [#407](https://github.com/trymarz/porousGasificationFoam/issues/407). Commit [`3f40440`](https://github.com/trymarz/porousGasificationFoam/commit/3f40440e8105986bea668f269915f546dad5de36).
- [#428](https://github.com/trymarz/porousGasificationFoam/pull/428) docs(theory): assumptions first, a source pointer per equation, less history. Related: [#427](https://github.com/trymarz/porousGasificationFoam/pull/427). Commit [`982adc0`](https://github.com/trymarz/porousGasificationFoam/commit/982adc03cea91de8e309f61b4237111ce98d8cd8).
- [#430](https://github.com/trymarz/porousGasificationFoam/pull/430) docs: move merge, label, folded-detail and sandbox conventions into the docs. Commit [`52f73ff`](https://github.com/trymarz/porousGasificationFoam/commit/52f73ff2c47135ec05e17ade5963a88cc1e2d1c4).
- [#431](https://github.com/trymarz/porousGasificationFoam/pull/431) docs(contributing): crash explicitly instead of adding floors or clamps. Commit [`24044df`](https://github.com/trymarz/porousGasificationFoam/commit/24044dfb9eb2112a8dabaa3104d82bd12b94d24e).
- [#460](https://github.com/trymarz/porousGasificationFoam/pull/460) docs(AGENTS): keep the agent working rules and the dev loop in the repo. Solves [#458](https://github.com/trymarz/porousGasificationFoam/issues/458). Commit [`6c7a5c3`](https://github.com/trymarz/porousGasificationFoam/commit/6c7a5c3243a5073624c7273bca8cb03539791c25).
- [#522](https://github.com/trymarz/porousGasificationFoam/pull/522) docs: cover recent features and make the docs easier to read. Solves [#521](https://github.com/trymarz/porousGasificationFoam/issues/521). Related: [#491](https://github.com/trymarz/porousGasificationFoam/pull/491), [#502](https://github.com/trymarz/porousGasificationFoam/pull/502), [#504](https://github.com/trymarz/porousGasificationFoam/pull/504), [#510](https://github.com/trymarz/porousGasificationFoam/pull/510). Commit [`3349551`](https://github.com/trymarz/porousGasificationFoam/commit/33495510fa891eae0dda90032422955e83c19afc).
- [#526](https://github.com/trymarz/porousGasificationFoam/pull/526) docs(agents): record commit identity, attribution and account rules. Solves [#525](https://github.com/trymarz/porousGasificationFoam/issues/525). Commit [`c29573f`](https://github.com/trymarz/porousGasificationFoam/commit/c29573fbe4ff9455a45362820d173e494001d6f8).
- [#529](https://github.com/trymarz/porousGasificationFoam/pull/529) docs: split long pages, shorten paragraphs, add figures. Solves [#528](https://github.com/trymarz/porousGasificationFoam/issues/528). Commit [`92d5f07`](https://github.com/trymarz/porousGasificationFoam/commit/92d5f077f485f693ebaefb3d23f308681376380d).
- [#544](https://github.com/trymarz/porousGasificationFoam/pull/544) docs: add a changelog tab with December 2026. Related: [#543](https://github.com/trymarz/porousGasificationFoam/issues/543). Commit [`2019738`](https://github.com/trymarz/porousGasificationFoam/commit/20197383c41a77232937a42f98a0bd7e2b827dd1).
- [#545](https://github.com/trymarz/porousGasificationFoam/pull/545) docs: add the older months to the changelog. Related: [#543](https://github.com/trymarz/porousGasificationFoam/issues/543). Commit [`23b3ece`](https://github.com/trymarz/porousGasificationFoam/commit/23b3ece40dd79382e4cdf14818b05e84c0bcda11).
- [#549](https://github.com/trymarz/porousGasificationFoam/pull/549) docs: bring the changelog up to 28 December. Related: [#543](https://github.com/trymarz/porousGasificationFoam/issues/543). Commit [`5998f8f`](https://github.com/trymarz/porousGasificationFoam/commit/5998f8ff5950cfdc2d2c43846c97e4822c2c4231).
- [#553](https://github.com/trymarz/porousGasificationFoam/pull/553) docs: explain the coupling check fix in the changelog. Related: [#543](https://github.com/trymarz/porousGasificationFoam/issues/543), [#547](https://github.com/trymarz/porousGasificationFoam/issues/547), [#551](https://github.com/trymarz/porousGasificationFoam/pull/551). Commit [`aa8888c`](https://github.com/trymarz/porousGasificationFoam/commit/aa8888c8b1e28ebbecb966e459014e6b5c760456).
- [#561](https://github.com/trymarz/porousGasificationFoam/pull/561) docs: complete the December changelog and update stale DEM pages. Related: [#543](https://github.com/trymarz/porousGasificationFoam/issues/543). Commit [`478576c`](https://github.com/trymarz/porousGasificationFoam/commit/478576ced53836e2783b349ca8e915b7f8f105b2).
- [#563](https://github.com/trymarz/porousGasificationFoam/pull/563) docs: explain the charts of the December changelog, add latest changes. Related: [#543](https://github.com/trymarz/porousGasificationFoam/issues/543). Commit [`6974cfc`](https://github.com/trymarz/porousGasificationFoam/commit/6974cfc6ba6ffa56c9c1e49bfceab8419a98ccf1).
- [#570](https://github.com/trymarz/porousGasificationFoam/pull/570) docs: add the results of 29 December to the changelog. Related: [#463](https://github.com/trymarz/porousGasificationFoam/issues/463), [#543](https://github.com/trymarz/porousGasificationFoam/issues/543), [#555](https://github.com/trymarz/porousGasificationFoam/issues/555), [#563](https://github.com/trymarz/porousGasificationFoam/pull/563), [#567](https://github.com/trymarz/porousGasificationFoam/issues/567), [#569](https://github.com/trymarz/porousGasificationFoam/issues/569). Commit [`cf6fd4e`](https://github.com/trymarz/porousGasificationFoam/commit/cf6fd4eb670021f1dab0d34d3864bd6ab6a3030d).
- [#577](https://github.com/trymarz/porousGasificationFoam/pull/577) docs(changelog): say that the DEM spheres are not pieces of wood. Commit [`fb37971`](https://github.com/trymarz/porousGasificationFoam/commit/fb37971f16ff92515da5c334df3b66b4bc6886ba).

**Bugs in the solver**

- [#415](https://github.com/trymarz/porousGasificationFoam/pull/415) fix: drop rho from the pipe and cylinder gas conductivity. Solves [#379](https://github.com/trymarz/porousGasificationFoam/issues/379). Commit [`a236e62`](https://github.com/trymarz/porousGasificationFoam/commit/a236e62117dc905485531b32eb0c74411ef38e84).
- [#417](https://github.com/trymarz/porousGasificationFoam/pull/417) fix: in-step solid temperature uses the full reaction enthalpy in enthalpy mode. Solves [#409](https://github.com/trymarz/porousGasificationFoam/issues/409). Commit [`4fa51b1`](https://github.com/trymarz/porousGasificationFoam/commit/4fa51b10a996d7e8955b49ab417c3f4d212d18da).
- [#418](https://github.com/trymarz/porousGasificationFoam/pull/418) fix: pipeST and cylinderST field names and diffusivity units. Solves [#416](https://github.com/trymarz/porousGasificationFoam/issues/416). Commit [`06872f1`](https://github.com/trymarz/porousGasificationFoam/commit/06872f1ca69f3d30cf0e340000efa39a4cb307fa).
- [#419](https://github.com/trymarz/porousGasificationFoam/pull/419) fix: make solid Hf optional, needed only in enthalpy mode. Solves [#414](https://github.com/trymarz/porousGasificationFoam/issues/414). Commit [`617fb25`](https://github.com/trymarz/porousGasificationFoam/commit/617fb259aeb6363a2b6ae45b67a3f3275037767c).
- [#420](https://github.com/trymarz/porousGasificationFoam/pull/420) fix: stop with FatalError when PIMPLE transonic is set. Solves [#402](https://github.com/trymarz/porousGasificationFoam/issues/402). Commit [`1dde109`](https://github.com/trymarz/porousGasificationFoam/commit/1dde109a4f9aaca82c236bcdd35c3d788bfafda9).
- [#421](https://github.com/trymarz/porousGasificationFoam/pull/421) fix: remove the unused Treact key from solid chemistry. Solves [#382](https://github.com/trymarz/porousGasificationFoam/issues/382). Commit [`372709f`](https://github.com/trymarz/porousGasificationFoam/commit/372709f83b7e00404c4f957d4d21a238bd27c83c).
- [#424](https://github.com/trymarz/porousGasificationFoam/pull/424) fix: warn that gasChemistryTimeStepControl is ignored. Solves [#367](https://github.com/trymarz/porousGasificationFoam/issues/367). Commit [`c3b3424`](https://github.com/trymarz/porousGasificationFoam/commit/c3b34247d134eb406360728dea413ea2838b895b).
- [#427](https://github.com/trymarz/porousGasificationFoam/pull/427) fix: remove BedCollapse; keep it at tag archive/bed-collapse. Solves [#407](https://github.com/trymarz/porousGasificationFoam/issues/407). Commit [`b8092e2`](https://github.com/trymarz/porousGasificationFoam/commit/b8092e20618420cb055e319676eb96e7dc263e98).
- [#444](https://github.com/trymarz/porousGasificationFoam/pull/444) fix: accept an empty patch that 0/ fields leave out in the start-up check. Solves [#440](https://github.com/trymarz/porousGasificationFoam/issues/440). Related: [#311](https://github.com/trymarz/porousGasificationFoam/issues/311). Commit [`1c67fad`](https://github.com/trymarz/porousGasificationFoam/commit/1c67fad959b5be061b324a6179fd4b12dbab5247).

**Long runs and tools**

- [#422](https://github.com/trymarz/porousGasificationFoam/pull/422) fix: pgf build honours PGF_YADE=1. Solves [#380](https://github.com/trymarz/porousGasificationFoam/issues/380). Commit [`ca85cf9`](https://github.com/trymarz/porousGasificationFoam/commit/ca85cf97d46c4de5b942532409368a7d6227a8d4).
- [#423](https://github.com/trymarz/porousGasificationFoam/pull/423) fix: pgf setup refuses PGF_BUILD for the user layer. Solves [#381](https://github.com/trymarz/porousGasificationFoam/issues/381). Commit [`0aa75f8`](https://github.com/trymarz/porousGasificationFoam/commit/0aa75f8eba419cd5f391b3844ae9bd439131bf24).
- [#432](https://github.com/trymarz/porousGasificationFoam/pull/432) feat(dem): stop and resume a coupled YADE run. Solves [#322](https://github.com/trymarz/porousGasificationFoam/issues/322). Commit [`302c25f`](https://github.com/trymarz/porousGasificationFoam/commit/302c25f0487200693b5799fbc27b789bdc80ae43).
- [#436](https://github.com/trymarz/porousGasificationFoam/pull/436) docs: run cases kept outside the tree; retire the private companion-repo workflow. Solves [#434](https://github.com/trymarz/porousGasificationFoam/issues/434). Commit [`b0fce97`](https://github.com/trymarz/porousGasificationFoam/commit/b0fce97e392a9ce3dc5045ee0dce724c385d6a83).
- [#438](https://github.com/trymarz/porousGasificationFoam/pull/438) ci: run the tooling tests and the regression tools' Python tests. Solves [#437](https://github.com/trymarz/porousGasificationFoam/issues/437). Related: [#422](https://github.com/trymarz/porousGasificationFoam/pull/422). Commit [`a58535e`](https://github.com/trymarz/porousGasificationFoam/commit/a58535ee7a8e39dad099a6a6c8005d20939f0e12).
- [#441](https://github.com/trymarz/porousGasificationFoam/pull/441) fix(pgf): find uv on the caller's PATH in pgf shell and run. Solves [#439](https://github.com/trymarz/porousGasificationFoam/issues/439). Commit [`3e0dbcf`](https://github.com/trymarz/porousGasificationFoam/commit/3e0dbcf292db531c14f3d36c4d5abd305bb002ce).
- [#442](https://github.com/trymarz/porousGasificationFoam/pull/442) feat(pack): record Open MPI, VTK and uv in the image; bake in py_utils. Related: [#433](https://github.com/trymarz/porousGasificationFoam/issues/433), [#439](https://github.com/trymarz/porousGasificationFoam/issues/439). Commit [`fff0231`](https://github.com/trymarz/porousGasificationFoam/commit/fff023130fe3712d1e4f22186f585a715d925696).
- [#447](https://github.com/trymarz/porousGasificationFoam/pull/447) fix(DEM): keep --bind-to core inside the taskset fence with Open MPI 5. Solves [#445](https://github.com/trymarz/porousGasificationFoam/issues/445). Commit [`1da7a81`](https://github.com/trymarz/porousGasificationFoam/commit/1da7a819cc6f91f898237e1bd17fa2bf554afc7f).
- [#448](https://github.com/trymarz/porousGasificationFoam/pull/448) fix(pgf): status and doctor in a packed image with an unbound run root. Solves [#446](https://github.com/trymarz/porousGasificationFoam/issues/446). Commit [`30c4cbf`](https://github.com/trymarz/porousGasificationFoam/commit/30c4cbf1b52be26cf414fc7701fcfd96bbf917d7).
- [#450](https://github.com/trymarz/porousGasificationFoam/pull/450) refactor: lean on foamDictionary, foamlib and hwloc-calc where scripts reimplement them. Solves [#449](https://github.com/trymarz/porousGasificationFoam/issues/449). Commit [`6237077`](https://github.com/trymarz/porousGasificationFoam/commit/62370776619b5a61428e5d97950b6f9aab2187e6).
- [#453](https://github.com/trymarz/porousGasificationFoam/pull/453) fix(pgf): find Open MPI and compare hwloc-calc's stdout in a packed image. Solves [#452](https://github.com/trymarz/porousGasificationFoam/issues/452). Commit [`cace517`](https://github.com/trymarz/porousGasificationFoam/commit/cace517930213ec35fa08282d19cceff0c6d4dbc).
- [#455](https://github.com/trymarz/porousGasificationFoam/pull/455) feat(pgf): one-tab overview of mesh fields and DEM spheres, remote cases in pgf view. Solves [#454](https://github.com/trymarz/porousGasificationFoam/issues/454). Commit [`e661989`](https://github.com/trymarz/porousGasificationFoam/commit/e661989635796d71426c2c9ad37bffbfbf67d423).
- [#461](https://github.com/trymarz/porousGasificationFoam/pull/461) ci: build the OpenFOAM image once and pull it from ghcr.io. Solves [#459](https://github.com/trymarz/porousGasificationFoam/issues/459). Commit [`3574ad4`](https://github.com/trymarz/porousGasificationFoam/commit/3574ad4d126d8fdc71ad1ad9b08207e1820eb43e).
- [#480](https://github.com/trymarz/porousGasificationFoam/pull/480) fix(DEM): name each sphere frame by the solver's write time. Solves [#451](https://github.com/trymarz/porousGasificationFoam/issues/451). Commit [`0afd298`](https://github.com/trymarz/porousGasificationFoam/commit/0afd298033abad45984a90ab6a8236d4fb1c038a).
- [#481](https://github.com/trymarz/porousGasificationFoam/pull/481) feat(dem): split a long coupled run into chunks. Solves [#478](https://github.com/trymarz/porousGasificationFoam/issues/478). Related: [#322](https://github.com/trymarz/porousGasificationFoam/issues/322). Commit [`c102e30`](https://github.com/trymarz/porousGasificationFoam/commit/c102e30c48fa589217fc9656e8824eb9203dfe2e).
- [#489](https://github.com/trymarz/porousGasificationFoam/pull/489) docs(containers): say how to give pgf pack more temporary space. Related: [#433](https://github.com/trymarz/porousGasificationFoam/issues/433). Commit [`f78f8e3`](https://github.com/trymarz/porousGasificationFoam/commit/f78f8e31c9673ea95177271c49985c86097fa82b).
- [#513](https://github.com/trymarz/porousGasificationFoam/pull/513) feat: time PGF stages with addProfiling and add benchmark scripts. Related: [#511](https://github.com/trymarz/porousGasificationFoam/issues/511). Commit [`09b115d`](https://github.com/trymarz/porousGasificationFoam/commit/09b115dc254322618968e8a5273bef70f3870934).
- [#514](https://github.com/trymarz/porousGasificationFoam/pull/514) feat(view): run pgf view with a Kitware ParaView set as PGF_PARAVIEW. Solves [#512](https://github.com/trymarz/porousGasificationFoam/issues/512). Related: [#320](https://github.com/trymarz/porousGasificationFoam/issues/320). Commit [`590385c`](https://github.com/trymarz/porousGasificationFoam/commit/590385c221741c629e02f949ae181de9526a6ea6).
- [#516](https://github.com/trymarz/porousGasificationFoam/pull/516) ci: install pinned uv in the CI image so py_utils tooling tests run. Solves [#515](https://github.com/trymarz/porousGasificationFoam/issues/515). Related: [#497](https://github.com/trymarz/porousGasificationFoam/issues/497). Commit [`4c59fed`](https://github.com/trymarz/porousGasificationFoam/commit/4c59fed393cab1340e8a31a5c407b0d1bbba3ca2).
- [#527](https://github.com/trymarz/porousGasificationFoam/pull/527) perf(DEM): collect laplaceSetValues' pinned cells in linear time. Solves [#519](https://github.com/trymarz/porousGasificationFoam/issues/519). Related: [#511](https://github.com/trymarz/porousGasificationFoam/issues/511), [#513](https://github.com/trymarz/porousGasificationFoam/pull/513). Commit [`9616965`](https://github.com/trymarz/porousGasificationFoam/commit/9616965df357e348beb725f0b52a677237ad4cc0).
- [#530](https://github.com/trymarz/porousGasificationFoam/pull/530) fix(build): refuse pgf build --yade when PgfDemBridge is off its pin. Solves [#518](https://github.com/trymarz/porousGasificationFoam/issues/518). Related: [#511](https://github.com/trymarz/porousGasificationFoam/issues/511). Commit [`e1bfe69`](https://github.com/trymarz/porousGasificationFoam/commit/e1bfe69ca735896ba5b6a522097e811d1077227d).
- [#558](https://github.com/trymarz/porousGasificationFoam/pull/558) feat(DEM): let the DEM exchange run every N solver steps. Solves [#548](https://github.com/trymarz/porousGasificationFoam/issues/548). Related: [#546](https://github.com/trymarz/porousGasificationFoam/issues/546), [#550](https://github.com/trymarz/porousGasificationFoam/issues/550). Commit [`a99a3bc`](https://github.com/trymarz/porousGasificationFoam/commit/a99a3bc1162d02cb0dd122010c5163bca114b059).

**Fire and gas**

- [#457](https://github.com/trymarz/porousGasificationFoam/pull/457) feat(tutorials): reversible gas oxidation and shift as the flame-temperature heat sink. Solves [#456](https://github.com/trymarz/porousGasificationFoam/issues/456). Commit [`58a163f`](https://github.com/trymarz/porousGasificationFoam/commit/58a163f8dacf0e8932be939449cb671c5e721cab).
- [#466](https://github.com/trymarz/porousGasificationFoam/pull/466) feat(tutorials): add rectangleGasifier, a simple 2D downdraft case. Related: [#463](https://github.com/trymarz/porousGasificationFoam/issues/463), [#477](https://github.com/trymarz/porousGasificationFoam/pull/477), [#488](https://github.com/trymarz/porousGasificationFoam/issues/488). Commit [`dff5b9f`](https://github.com/trymarz/porousGasificationFoam/commit/dff5b9fc0f9d1af0641db12ec75db85955b5b460).
- [#471](https://github.com/trymarz/porousGasificationFoam/pull/471) fix: complete the gas chemistry Jacobian with its temperature row. Solves [#470](https://github.com/trymarz/porousGasificationFoam/issues/470). Related: [#464](https://github.com/trymarz/porousGasificationFoam/issues/464), [#472](https://github.com/trymarz/porousGasificationFoam/issues/472). Commit [`6b0c747`](https://github.com/trymarz/porousGasificationFoam/commit/6b0c74788a9fd13906c4ae86c573ad69ad4b3b2f).
- [#476](https://github.com/trymarz/porousGasificationFoam/pull/476) fix: repeat a gas chemistry step that tries an impossible temperature. Solves [#472](https://github.com/trymarz/porousGasificationFoam/issues/472). Related: [#463](https://github.com/trymarz/porousGasificationFoam/issues/463), [#467](https://github.com/trymarz/porousGasificationFoam/issues/467). Commit [`ada93c1`](https://github.com/trymarz/porousGasificationFoam/commit/ada93c12e50a500f552ca18a03410814d01b75e4).
- [#477](https://github.com/trymarz/porousGasificationFoam/pull/477) feat(tutorials): use a gas set fitted to detailed chemistry. Solves [#464](https://github.com/trymarz/porousGasificationFoam/issues/464). Related: [#467](https://github.com/trymarz/porousGasificationFoam/issues/467). Commit [`eae5a4d`](https://github.com/trymarz/porousGasificationFoam/commit/eae5a4dd1f6b780ec770c61638ad22dfb8828c3c).
- [#492](https://github.com/trymarz/porousGasificationFoam/pull/492) fix(solver): refresh porosityRho each PIMPLE outer pass. Solves [#488](https://github.com/trymarz/porousGasificationFoam/issues/488). Related: [#463](https://github.com/trymarz/porousGasificationFoam/issues/463). Commit [`bcf1642`](https://github.com/trymarz/porousGasificationFoam/commit/bcf16420a85360129619517763d54bbc990b6fca).
- [#501](https://github.com/trymarz/porousGasificationFoam/pull/501) feat(tools): flag gas cells hotter than their adiabatic equilibrium. Solves [#500](https://github.com/trymarz/porousGasificationFoam/issues/500). Related: [#488](https://github.com/trymarz/porousGasificationFoam/issues/488), [#499](https://github.com/trymarz/porousGasificationFoam/issues/499). Commit [`6b2e994`](https://github.com/trymarz/porousGasificationFoam/commit/6b2e9940641563f6e767e4c4321cdc282a676674).
- [#504](https://github.com/trymarz/porousGasificationFoam/pull/504) feat(solid): ramp the gas-solid exchange over a band above connected. Solves [#503](https://github.com/trymarz/porousGasificationFoam/issues/503). Related: [#501](https://github.com/trymarz/porousGasificationFoam/pull/501). Commit [`120c2ce`](https://github.com/trymarz/porousGasificationFoam/commit/120c2ceed4fcfcf479770e9ef8cf38722d10712b).
- [#552](https://github.com/trymarz/porousGasificationFoam/pull/552) test(regression): renew serial_m2 and serial_m4 baselines after #492. Related: [#492](https://github.com/trymarz/porousGasificationFoam/pull/492). Commit [`35377e6`](https://github.com/trymarz/porousGasificationFoam/commit/35377e69c11cc7f8739c9ba0f67273ac7f4b317d).
- [#560](https://github.com/trymarz/porousGasificationFoam/pull/560) fix(YEqn): move the gas species again with the final flow of the step. Solves [#524](https://github.com/trymarz/porousGasificationFoam/issues/524). Commit [`e57801e`](https://github.com/trymarz/porousGasificationFoam/commit/e57801eddfec364c20b52019ea760ec48c1df7c4).
- [#565](https://github.com/trymarz/porousGasificationFoam/pull/565) fix(YEqn): use the same reaction rates in every PIMPLE outer pass. Solves [#564](https://github.com/trymarz/porousGasificationFoam/issues/564). Related: [#488](https://github.com/trymarz/porousGasificationFoam/issues/488), [#524](https://github.com/trymarz/porousGasificationFoam/issues/524). Commit [`28ab36c`](https://github.com/trymarz/porousGasificationFoam/commit/28ab36cb79188020adfe0ef02cad07c21db147a1).
- [#568](https://github.com/trymarz/porousGasificationFoam/pull/568) feat(tutorials): add optional wood tar that cracks from heat. Related: [#567](https://github.com/trymarz/porousGasificationFoam/issues/567). Commit [`0ffeca8`](https://github.com/trymarz/porousGasificationFoam/commit/0ffeca8c28770b7bf865565c212aca8bbc033530).

**The moving bed**

- [#429](https://github.com/trymarz/porousGasificationFoam/pull/429) fix(pyrolysis): multiply solid flux limiter scale factors instead of min. Solves [#405](https://github.com/trymarz/porousGasificationFoam/issues/405). Commit [`414d78f`](https://github.com/trymarz/porousGasificationFoam/commit/414d78f1839baea0ff4a75ee7d78c6cd96a43f4e).
- [#468](https://github.com/trymarz/porousGasificationFoam/pull/468) fix(DEM): edit the coupling list through the engine mpy runs. Solves [#462](https://github.com/trymarz/porousGasificationFoam/issues/462). Commit [`13fb4eb`](https://github.com/trymarz/porousGasificationFoam/commit/13fb4ebec9509e88ddeae60dae0a370d6c3c86a8).
- [#479](https://github.com/trymarz/porousGasificationFoam/pull/479) docs(tutorials): say why shrinkingBedDEM spheres level off. Solves [#473](https://github.com/trymarz/porousGasificationFoam/issues/473). Related: [#482](https://github.com/trymarz/porousGasificationFoam/issues/482). Commit [`552d556`](https://github.com/trymarz/porousGasificationFoam/commit/552d55643e43948314b47b151d8102cbb2213923).
- [#485](https://github.com/trymarz/porousGasificationFoam/pull/485) docs(DEM): state the mesh-scaffold contract in theory-DEM. Solves [#483](https://github.com/trymarz/porousGasificationFoam/issues/483). Related: [#482](https://github.com/trymarz/porousGasificationFoam/issues/482). Commit [`2bdefb6`](https://github.com/trymarz/porousGasificationFoam/commit/2bdefb6c4c1e5fb11de16748ee2ac95d0472f857).
- [#486](https://github.com/trymarz/porousGasificationFoam/pull/486) feat(pyrolysis): hold the mesh bed at a level with a feed layer. Solves [#465](https://github.com/trymarz/porousGasificationFoam/issues/465). Related: [#482](https://github.com/trymarz/porousGasificationFoam/issues/482). Commit [`bca1c98`](https://github.com/trymarz/porousGasificationFoam/commit/bca1c98ee9aa8c7fc8bc72cea1a1fffa8168fa59).
- [#487](https://github.com/trymarz/porousGasificationFoam/pull/487) feat(DEM): report the coverage and kinematics contract checks. Solves [#484](https://github.com/trymarz/porousGasificationFoam/issues/484). Related: [#473](https://github.com/trymarz/porousGasificationFoam/issues/473), [#482](https://github.com/trymarz/porousGasificationFoam/issues/482). Commit [`8be4a80`](https://github.com/trymarz/porousGasificationFoam/commit/8be4a80c1c9ab0ae74754b84d723d1371bd488e4).
- [#491](https://github.com/trymarz/porousGasificationFoam/pull/491) feat(dem): refill the sphere bed from a parked pool and remove flagged spheres. Solves [#490](https://github.com/trymarz/porousGasificationFoam/issues/490). Related: [#482](https://github.com/trymarz/porousGasificationFoam/issues/482), [#493](https://github.com/trymarz/porousGasificationFoam/issues/493). Commit [`29725b4`](https://github.com/trymarz/porousGasificationFoam/commit/29725b47de3d40ac8724c4cc30d3e94f406370bc).
- [#495](https://github.com/trymarz/porousGasificationFoam/pull/495) feat(DEM): ask the DEM to remove bodies whose cell stopped being connected. Solves [#493](https://github.com/trymarz/porousGasificationFoam/issues/493). Related: [#491](https://github.com/trymarz/porousGasificationFoam/pull/491). Commit [`c1ea130`](https://github.com/trymarz/porousGasificationFoam/commit/c1ea130851e559bb31318976e228795c0ae8f2e8).
- [#496](https://github.com/trymarz/porousGasificationFoam/pull/496) feat(solid): add columnSolidVelocity, a Us that follows the solid left. Solves [#494](https://github.com/trymarz/porousGasificationFoam/issues/494). Related: [#463](https://github.com/trymarz/porousGasificationFoam/issues/463). Commit [`121014a`](https://github.com/trymarz/porousGasificationFoam/commit/121014a901d7d0598272a4c9d192c0d8a19ba427).
- [#502](https://github.com/trymarz/porousGasificationFoam/pull/502) fix(contract): leave parked bodies out and count refills as feed. Solves [#497](https://github.com/trymarz/porousGasificationFoam/issues/497). Related: [#490](https://github.com/trymarz/porousGasificationFoam/issues/490), [#491](https://github.com/trymarz/porousGasificationFoam/pull/491). Commit [`946247e`](https://github.com/trymarz/porousGasificationFoam/commit/946247e3aea97a6fc4d0f2276c0f6610ab349500).
- [#508](https://github.com/trymarz/porousGasificationFoam/pull/508) fix(solid): let chemistry act before the solid flux limiter. Solves [#505](https://github.com/trymarz/porousGasificationFoam/issues/505). Related: [#506](https://github.com/trymarz/porousGasificationFoam/issues/506). Commit [`db569fe`](https://github.com/trymarz/porousGasificationFoam/commit/db569fe98badf070c9057651513a8722cfcbb2d9).
- [#510](https://github.com/trymarz/porousGasificationFoam/pull/510) feat(solid): limit the solid flux on net budgets with a reported fallback. Solves [#509](https://github.com/trymarz/porousGasificationFoam/issues/509). Related: [#506](https://github.com/trymarz/porousGasificationFoam/issues/506). Commit [`099732b`](https://github.com/trymarz/porousGasificationFoam/commit/099732beeb6affeb9b2c99eceb95f58186086e5b).
- [#517](https://github.com/trymarz/porousGasificationFoam/pull/517) test(solid): check the limiter on 1e-6 scale cells. Related: [#506](https://github.com/trymarz/porousGasificationFoam/issues/506), [#510](https://github.com/trymarz/porousGasificationFoam/pull/510). Commit [`909fd49`](https://github.com/trymarz/porousGasificationFoam/commit/909fd491a416cc40ddaf1e15a9b7b0e6e303df2a).
- [#523](https://github.com/trymarz/porousGasificationFoam/pull/523) feat(solid): cap solid packing by apparent particle volume. Solves [#520](https://github.com/trymarz/porousGasificationFoam/issues/520). Related: [#506](https://github.com/trymarz/porousGasificationFoam/issues/506), [#510](https://github.com/trymarz/porousGasificationFoam/pull/510). Commit [`5597867`](https://github.com/trymarz/porousGasificationFoam/commit/559786768e3522228f23fa70b7b8bbb319082528).
- [#532](https://github.com/trymarz/porousGasificationFoam/pull/532) feat(solid): switchable apparent-volume limit with clear key names. Solves [#531](https://github.com/trymarz/porousGasificationFoam/issues/531). Commit [`0803073`](https://github.com/trymarz/porousGasificationFoam/commit/08030731388973ddb1289339a8b0aa6ae89b69b0).
- [#536](https://github.com/trymarz/porousGasificationFoam/pull/536) fix(dem): park spares apart and keep refilled spheres in the bed plane. Solves [#535](https://github.com/trymarz/porousGasificationFoam/issues/535). Related: [#498](https://github.com/trymarz/porousGasificationFoam/issues/498). Commit [`e77c7be`](https://github.com/trymarz/porousGasificationFoam/commit/e77c7be7ee1a3a111508b8189addffcfe5131e9d).
- [#538](https://github.com/trymarz/porousGasificationFoam/pull/538) fix(solid): stop the mesh feed at the apparent packing cap. Solves [#537](https://github.com/trymarz/porousGasificationFoam/issues/537). Related: [#498](https://github.com/trymarz/porousGasificationFoam/issues/498). Commit [`2b3c3dc`](https://github.com/trymarz/porousGasificationFoam/commit/2b3c3dccae60139b5169935100c80d0aa1e64961).
- [#539](https://github.com/trymarz/porousGasificationFoam/pull/539) feat(tutorials): add rectangleGasifierDEM, the full DEM scaffold. Related: [#482](https://github.com/trymarz/porousGasificationFoam/issues/482), [#498](https://github.com/trymarz/porousGasificationFoam/issues/498), [#540](https://github.com/trymarz/porousGasificationFoam/issues/540). Commit [`5e75772`](https://github.com/trymarz/porousGasificationFoam/commit/5e757720103755a5c5f89d0a437c04cbf1854d90).
- [#551](https://github.com/trymarz/porousGasificationFoam/pull/551) fix(contract): count the mesh feed in the kinematics ratio. Solves [#547](https://github.com/trymarz/porousGasificationFoam/issues/547). Related: [#498](https://github.com/trymarz/porousGasificationFoam/issues/498). Commit [`d04fbd8`](https://github.com/trymarz/porousGasificationFoam/commit/d04fbd8e55a863c755311e815eb4fc8dada11726).
- [#562](https://github.com/trymarz/porousGasificationFoam/pull/562) feat(DEM): let bedFeed park spheres that are almost used up. Solves [#557](https://github.com/trymarz/porousGasificationFoam/issues/557). Commit [`4f29a34`](https://github.com/trymarz/porousGasificationFoam/commit/4f29a3413a5b9498244e7ffb12746333d4c8c812).

</details>

[← Back to the table of contents](README.md)
