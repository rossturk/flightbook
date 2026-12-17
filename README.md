# flightbook

A hop-by-hop flight log from Microsoft Flight Simulator 2024 — one continuous
chain of legs, each departure airport the previous leg's arrival, from
**Frenchville, Maine (KFVE)** westward across North America, down to Key West,
back up the eastern seaboard, across the North Atlantic by Labrador, Greenland
and Iceland, over Scandinavia and the length of Siberia, down through Japan and
on to **Incheon (RKSI)**.

107 legs and counting. The data is the dataset; the notes are the point.

## Files

| File | What it is |
| --- | --- |
| `legs.json` | The full log, ordered by `seq`. Canonical. |
| `legs.csv` | The same rows, flattened for spreadsheets. `via` is space-separated. |
| `airports.json` | Coordinates for every identifier the log uses, keyed by that identifier. Enough to plot the route without a network call. |
| `index.html` | The browsing view, published via GitHub Pages: a day-by-day journal beside a zoomable map of the route, with replay, a flying calendar, milestones, superlatives and a border-by-border strip. Filters, units and the selected leg live in the URL (`?q=fjord&unit=km#leg-750`). Loads d3 from jsDelivr; everything else is local. Press `?` on the page for keyboard shortcuts. |
| `world.json` | Basemap: `world-atlas@2.0.2` `countries-50m`, decoded to GeoJSON, rounded to 2 dp, Antarctica dropped, each country tagged with its ISO alpha-2 code (`properties.cc`) so visited countries can be shaded. |
| `justfile` | `just run` serves the folder locally and opens the page (the page fetches its JSON, so `file://` won't work). See below for the rest. |
| `scripts/flightbook.py` | The log tool behind `just add`, `just check` and `just airports`. Stdlib only. |

## Adding a leg

```
just add RKSI ZKPY "HJet HA420" 0:40:29 "North out of Incheon across the DMZ…"
```

Takes `FROM TO AIRCRAFT TIME NOTE`, then optionally `--via A,B`, `--date
YYYY-MM-DD` (default today) and `--force`. The time can be plain minutes or
`h:mm:ss` copied straight off the sim logbook; `-` means the sim never recorded
it. It picks the next `seq` in steps of 10, resolves any unfamiliar identifier
against OurAirports, and regenerates `legs.csv` and `airports.json`.

It refuses to write if the leg doesn't start where the log left off, or if that
hop is already in the log — the second is the double-logging bug, where the same
flight gets entered once from the app and once by hand. `--force` overrides
both. It also complains about an improbable block speed, which in practice means
a mistyped time or the wrong airport.

```
just check      # chain, seq, dates, identifiers, csv in step
just check --fix  # regenerate the derived files first
just airports   # rebuild airports.json from OurAirports
```

`check` exits non-zero on any problem, so it works as a pre-commit hook.

## Schema

Each leg:

| Field | Type | Notes |
| --- | --- | --- |
| `id` | string | Stable record id. |
| `seq` | integer | Sort order. Sparse on purpose — gaps leave room to insert legs that turn up later. |
| `date` | string | `YYYY-MM-DD`, the day it was flown. |
| `aircraft` | string | Type as flown. |
| `from` | string | Departure. ICAO where one exists, otherwise the local or FAA identifier. |
| `via` | string[] | Intermediate landings and touch-and-gos, in order. Usually empty. |
| `to` | string | Arrival. |
| `minutes` | integer \| null | Block time from the sim logbook. `null` where the sim never recorded the flight. |
| `note` | string | What happened. |

### Identifiers

Mostly ICAO (`KFVE`, `BGBW`, `RKSI`). Where a field has no ICAO code the local
one is used instead — US FAA identifiers (`Y63`, `8S1`, `O46`, `2O7`, `P20`,
`W29`), Canadian outport strips (`CCK4`, `CCH4`, `CLH3`), and a handful that
exist only inside the simulator (`6JUYH`, `5WA8`, `HOSPO` — the Hokkaido
Spaceport at Taiki). Resolve against
[OurAirports](https://github.com/davidmegginson/ourairports-data) first and
treat the rest as sim-local.

### Gaps

The sim's logbook drops sessions with intermediate landings, and occasionally
drops a flight outright. Legs reconstructed from memory rather than the logbook
say so in `note`, and carry `minutes: null`. The chain itself is unbroken:
every leg departs where the previous one arrived.

## Provenance

Flown in MSFS 2024. Logged leg by leg from the in-sim logbook, in conversation
with Claude, which resolved the identifiers and wrote the notes.
