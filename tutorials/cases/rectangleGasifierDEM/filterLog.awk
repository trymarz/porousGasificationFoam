# Keep of a coupled run's log (the full one is several kB per step): the start,
# every `every`-th time step, all [bedFeed], demState, warning and abort lines,
# a "solid feed:" line with its time every `feed` steps, and the last `tail`
# lines, marked "| " so that checkGas.py does not read them twice.
BEGIN { if (!every) every = 20000; if (!feed) feed = 200; if (!tail) tail = 400 }

/^Time = / { step++; time = $0; due = due || step % feed == 0 }
step == 0 || step % every == 0 { print; kept = NR; if (/^solid feed:/) due = 0 }
kept != NR && due && /^solid feed:/ { print time; print; fflush(); due = 0; kept = NR }
kept != NR && (/^\[bedFeed\]|demState:|bedFeed:|rectangleGasifierDEM/ \
    || tolower($0) ~ /warning|fatal|exception|traceback|abort/) { print; fflush() }
{ last[NR % tail] = $0 }

END {
    print "---- last lines of the log ----"
    for (i = NR > tail ? NR - tail + 1 : 1; i <= NR; i++) print "| " last[i % tail]
}
