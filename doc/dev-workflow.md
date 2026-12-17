# Development workflow

This page shows the day-to-day loop of working on PGF: one worktree per task, cases run outside the checkout, an image for the server, and a run watched from home. Each step links to the page that owns its details.

## One clone, one worktree per task

Keep one bare clone and give every task its own *worktree*, a checkout of its own branch next to the others. Builds, the `pgf` settings file and the editor index are per worktree, so tasks never step on each other.

```bash
mkdir porousGasificationFoam && cd porousGasificationFoam
git clone --bare https://github.com/trymarz/porousGasificationFoam.git .bare
echo "gitdir: ./.bare" > .git
git config remote.origin.fetch "+refs/heads/*:refs/remotes/origin/*"
git fetch origin && git worktree add main main
git -C main config core.hooksPath utilities/githooks
```

A task starts from its issue: create the branch in the issue's **Development** panel, so it is called `NNN-slug` ([Contributing → Issue tracking](../CONTRIBUTING.md#issue-tracking)), then add a worktree for it next to `main`:

```bash
git -C main fetch origin && git -C main worktree add ../NNN-slug NNN-slug
```

Run `git` from inside a worktree (`git -C main …`), not on `.bare`: a git with `safe.bareRepository=explicit` refuses a bare repository. Never clone with `--recursive` ([Install the DEM coupling](install-dem.md)). Remove a worktree once its PR is merged (`git worktree remove ../NNN-slug`).

## Build and test in the worktree

`pgf` works on the checkout it runs from, so call the worktree's own `./pgf` (or link it with `./pgf setup --link-only --force`; [The pgf tool](pgf.md)). Builds land in the shared build store and are reused across worktrees with the same sources ([The build system](build.md)).

```bash
./pgf build            # or --yade for the DEM variant
./pgf test fast        # before every push; CI runs it too
./pgf test dem         # before merging anything that touches DEM; CI cannot run it
```

Tiers and how to read a failure: [Regression testing](regression-testing.md).

## Cases outside the checkout

Run copies, not the tutorials in the tree. `pgf copy` puts a case in `$PGF_CASE_ROOT/<branch>/`, and test runs go to `$PGF_RUN_ROOT` ([The pgf tool → Runs](pgf.md#runs)). A case kept in another repository runs the same way ([Your own case](case-guide.md)).

On a workstation that several people or sessions share, agree on a budget of MPI ranks for the whole machine and keep long runs for a server.

## Long runs on a shared server

1. **Pack an image** of the commit you want to run, on a machine with PGF: `pgf pack` ([Run on a server → Building an image](containers.md#building-an-image)).
2. **Check it** before copying: `apptainer run IMAGE doctor`, then a short case with it ([Run on a server → Running on a server](containers.md#running-on-a-server)).
3. **Copy it** to the server with the case, and start the run on fenced, idle cores, detached from your login ([Run on a server → Running on a shared server](containers.md#running-on-a-shared-server)).
4. **Watch it from home** with `pgf view user@server:/path/to/case`: the case is copied with `rsync`, and running the same command again fetches only new time steps ([View results in ParaView → A case on a remote server](paraview.md#a-case-on-a-remote-server)).
5. **Keep the results** on the server's storage and copy home what you need.

## From branch to main

Commit on the task's branch, push it and open a draft PR ([Contributing → PR titles](../CONTRIBUTING.md#pr-titles)). When CI is green and the PR is reviewed, it is squash-merged ([Contributing → Merge strategy](../CONTRIBUTING.md#merge-strategy)), which closes the issue.

[← Back to the table of contents](README.md)
