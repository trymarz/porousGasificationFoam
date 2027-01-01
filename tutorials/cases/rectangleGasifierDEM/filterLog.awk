# Keep of a coupled run's log (the full one is several kB per step): the start,
# every `every`-th time step, all [bedFeed], demState, warning and abort lines,
# the newest "solid feed:" line with its time after every `feed` steps and at the
# end, so that its run total is complete there, and the last `tail` lines, marked
# "| " so that checkGas.py does not read them twice.
BEGIN { if (!every) every = 20000; if (!feed) feed = 200; if (!tail) tail = 400 }

function keepFeed() { if (fed) { print fedTime; print fed; fflush(); fed = "" } }

/^Time = / { if (step && step % feed == 0) keepFeed(); step++; time = $0 }
/^solid feed:/ { fed = $0; fedTime = time }
step == 0 || step % every == 0 { print; kept = NR; if (/^solid feed:/) fed = "" }
kept != NR && (/^\[bedFeed\]|demState:|bedFeed:|rectangleGasifierDEM/ \
    || tolower($0) ~ /warning|fatal|exception|traceback|abort/) { print; fflush() }
{ last[NR % tail] = $0 }

END {
    keepFeed()
    print "---- last lines of the log ----"
    for (i = NR > tail ? NR - tail + 1 : 1; i <= NR; i++) print "| " last[i % tail]
}
