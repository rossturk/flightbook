# Handoff

Notes for whoever picks this up next — most likely a Claude Code session asked
to build a map from `legs.json`. Everything here was learned the expensive way
over about two months of logging; none of it is obvious from the data alone.

## What this repo is

A flight log, not an app. `legs.json` is the canonical record; `legs.csv` and
`index.html` are derived views. `airports.json` carries coordinates for every
identifier the log actually uses, so nothing here needs a network call to be
plotted.

The log grows by one or two legs at a sitting. New legs append with a `seq`
above the current maximum, in steps of 10 — the gaps exist so a flight that
surfaces later can be slotted into its real position without renumbering.

**The chain is the invariant.** Every leg departs where the previous one
arrived. If an edit breaks that, the edit is wrong, not the data. Check it:

```python
import json
legs = json.load(open('legs.json'))
breaks = [(legs[i]['to'], legs[i+1]['from'])
          for i in range(len(legs)-1) if legs[i]['to'] != legs[i+1]['from']]
assert not breaks, breaks
```

## Identifier traps

These cost real time to find. The log uses whatever identifier MSFS 2024 shows,
which is not always what [OurAirports](https://github.com/davidmegginson/ourairports-data)
indexes.

- **Resolve against four columns, not one.** Build the lookup table keyed on
  `gps_code`, `ident`, `local_code` *and* `icao_code`. Plenty of fields appear
  under one spelling in the sim and another in the data.
- **Some real fields are filed under an internal id** with every code column
  blank, so they never make it into a table built from the code columns. Three
  in this log, already resolved in `airports.json` via its `source` field:
  `6JUYH` → `US-1484` (Coyote Flats, CA, 9,988 ft, marked *closed*),
  `HOSPO` → `JP-0052` (Hokkaido Spaceport at Taiki),
  `CYCV` → `CA-0538` (Pretty Estates Resort, Harrison Mills BC).
  Expect more as the route goes on. There is no pattern to spot them by —
  they turn up as lookup misses.
- **Do not filter by `type` without checking.** Narsarsuaq (`BGBW`) — the
  Greenland landfall, the single most important airfield on the route — is
  filed as a **heliport**. A filter that drops heliports, seaplane bases and
  balloonports silently deletes it.
- **Uzbek fields were recoded `UT…` → `UZ…`** and live under `gps_code`.
  Relevant if the route goes back through Central Asia.
- Sim-only strips exist with no real-world counterpart at all. If a lookup
  misses and no internal-id record matches, that is what it is — hand-add it
  and note the source.

## Logbook traps

The in-sim logbook is the source for `minutes`, and it lies by omission:

- **It drops sessions with intermediate landings.** A Fanracer run touching six
  island strips shows up as nothing at all. Those legs carry `via` and
  `minutes: null` and were reconstructed from the flight itself.
- **It occasionally drops a flight outright**, with no pattern. Several legs say
  so in `note`.
- **Off-airport endings read as `[XXXX] Vicinity`** rather than an arrival. Not
  a landing at that field; usually not worth a node.
- **Double-logging is the recurring bug.** When a leg gets entered twice — once
  from the app, once from a conversation — the second lands at a `seq` just
  below the first and the chain renders the same hop twice with a phantom gap
  between. Before appending, check whether the leg is already there.

## If you are rebuilding the map

There was a d3 map of this route. It is not in this repo — it lived in a Claude
artifact and is being retired — but these were its conclusions, and they still
hold:

- **Projection.** The route now spans about 300° of longitude, Maine to Korea
  the long way round. Conics (`geoAlbers`) fail outright; azimuthal equidistant
  works for a North Atlantic view and then clips once you pass the Urals. What
  survived: `d3.geoNaturalEarth1().rotate([-20, 0])`, with `fitExtent` to a
  hand-built `MultiPoint` of the route's extreme corners rather than a tuned
  scale. Centring at 20°E puts the seam in the Pacific near 160°W, through the
  Aleutians and nothing else that matters.
- **Draw legs as geodesics.** `geoPath` on a `{type: "LineString"}` resamples
  adaptively and curves correctly; straight `<line>` elements between projected
  endpoints are wrong by hundreds of miles on the ocean crossings. Feed it
  `[from, ...via, to]` so multi-stop legs bend through their stops.
- **Counter-scale marks on zoom, and do it with `.style()`.** Dividing radii and
  font sizes by `transform.k` keeps dots and labels legible. A stylesheet
  `font-size` beats an SVG presentation attribute, so
  `selection.attr("font-size", …)` silently does nothing and labels grow to
  36 px at full zoom. `.style("font-size", …)` is the fix. This one wasted an
  afternoon.
- **Basemap.** `world-atlas@2.0.2` `countries-110m.json`, topojson decoded to
  geojson, rounded to 2 dp, Antarctica dropped. That is small enough to inline
  and detailed enough at this scale.
- Labels hidden below about 3× zoom, a graticule underneath, and hover on a
  fat transparent copy of each leg path rather than the drawn line itself.

## Conventions

- Notes are prose, not metadata. One or two sentences on what the leg was like —
  terrain, water, why that field. They are the point of the dataset; a row that
  is only identifiers and a time is worth less than no row.
- Distances in nautical miles, written out in the notes rather than stored.
- Aircraft names as the sim gives them: `HJet HA420`, `Citation CJ4`,
  `Citation Longitude`, `Delmonte Fanracer`, `JMB Vertigo`, `Edgley Optica`,
  `Diamond DA62`.
- Dates are the day flown, local to the pilot (America/New_York), not sim time.

## Rebuilding `airports.json`

```bash
curl -sSL -o airports.csv \
  https://raw.githubusercontent.com/davidmegginson/ourairports-data/main/airports.csv
```

Then resolve each identifier used in `legs.json` against `ident`, `gps_code`,
`local_code` and `icao_code`, and hand-map the misses as described above. Note
that `davidmegginson.github.io` is often unreachable from sandboxed
environments; the `raw.githubusercontent.com` URL above is the one that works.
