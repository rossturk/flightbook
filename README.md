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
| `index.html` | A plain table view, published via GitHub Pages. |
| `HANDOFF.md` | What to know before building anything on this — identifier traps, logbook quirks, and what was learned building the map. Read it first. |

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
