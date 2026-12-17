# Serve the site locally (index.html fetches its JSON, so file:// won't work)
run port="8000":
    @echo "flightbook → http://localhost:{{port}}/"
    @(sleep 1 && open "http://localhost:{{port}}/") &
    python3 -m http.server {{port}}

# Append a leg. Quote anything with a space:
#   just add RKSI ZKPY "HJet HA420" 0:40:29 "North out of Incheon across the DMZ"
# Extra flags go on the end: --via RJTQ,RJAZ  --date 2026-12-17  --force
add frm to aircraft minutes note *flags:
    @python3 scripts/flightbook.py add {{quote(frm)}} {{quote(to)}} {{quote(aircraft)}} {{quote(minutes)}} {{quote(note)}} {{flags}}

# Validate the log: chain, seq, dates, identifiers, csv in step. --fix regenerates.
check *flags:
    @python3 scripts/flightbook.py check {{flags}}

# Rebuild airports.json from OurAirports for every identifier the log uses
airports:
    @python3 scripts/flightbook.py airports
