# Keep of a solver log: the start, every `every`-th time step, all steps whose
# hottest gas is above `hot` K, warnings, and the last `tail` lines.
BEGIN { if (!every) every = 10000; if (!hot) hot = 2000; if (!tail) tail = 400 }

/^Time = / { step++; time = $3 }
/^ *T gas min\/max/ && $NF > hot {
    print "HOT GAS at " time " s: " $NF " K"; fflush()
}
step == 0 || step % every == 0 { print; kept = NR }
tolower($0) ~ /warning|bounding|clamp/ && kept != NR {
    print time " s: " $0; kept = NR
}
{ last[NR % tail] = $0 }

END {
    print "---- last lines of the solver log ----"
    for (i = NR > tail ? NR - tail + 1 : 1; i <= NR; i++) print last[i % tail]
}
