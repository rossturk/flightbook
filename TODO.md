# TODO

Ideas for the flightbook, roughly from "do it on a quiet evening" to "a project
in itself". None of them are promises.

## The log itself

- [ ] **Add-a-leg script.** `just add RJFR RKSI "HJet HA420" 72 "note…"`. It would
      pick the next `seq` in steps of 10, refuse a `from` that doesn't match the
      last `to`, refuse a leg that's already there (the double-logging bug),
      resolve any new identifier against OurAirports, and regenerate `legs.csv`.
- [ ] **`just check`.** Run the chain test, check that every identifier resolves in
      `airports.json`, flag `seq` collisions and dates that go backwards, and
      warn when two adjacent legs are the same hop.
- [ ] **Pre-commit hook** that runs `just check`, so a broken chain never gets
      pushed.
- [ ] **Bring back the airports.json rebuild** (from the deleted handoff) as
      `just airports`, with the internal-id misses kept in a small hand-mapped
      table instead of in someone's head.
- [ ] **Optional fields worth recording going forward:** departure and arrival
      time (local), weather at either end, runway used, cruise altitude, a
      landing rating. They'd be blank for old legs, which is fine.
- [ ] **Screenshots.** One image per leg in `shots/leg-1040.jpg`, shown in the
      detail card and as a strip along the top of each day.

## The map

- [ ] **Terrain.** A subtle hillshade so the Rockies, the Greenland ice cap
      and the Japanese Alps show up. Raster tiles are the easy way; a
      precomputed shaded-relief PNG behind the SVG avoids a network call.
- [ ] **Day and night.** Draw the terminator for the date of the selected leg,
      or animate it during replay (once sim time is recorded per leg).
- [ ] **Globe mode.** An orthographic toggle you can spin, which shows the
      great-circle routes over the pole the way they really bend.
- [ ] **Per-aircraft styling.** A dashed line for the Fanracer island-hoppers,
      a thicker one for the jets, so the type reads without colour.
- [ ] **Clustered dots** when zoomed out, so the dense knot in the western US
      and the Iceland run open up into individual fields as you zoom in.
- [ ] **Better seam.** If the route crosses the Pacific to close the loop, move
      the projection's centre so Alaska and the Bering Strait don't split.

## Telling the story

- [ ] **Chapters.** Name the stretches ("The Gulf coast", "Across the
      Atlantic by the northern route", "The length of Siberia", "A month in
      Japan"), each with a short intro, a zoom extent and its own page anchor.
- [ ] **Story mode.** A full-screen, scroll-driven version: one leg per screen,
      the map flying between them and the note set large. Good for showing
      someone who has never seen it.
- [ ] **"On this day."** When you open the page, surface the leg flown on
      today's date in an earlier month, or a year ago once there's a year.
- [ ] **Postcards.** A downloadable image per leg: map inset, route, date,
      aircraft, the note in serif. Made in a canvas, no server needed.
- [ ] **Season recap.** A generated end-of-year page: distance, days, the
      longest day, favourite aircraft, the most photogenic stretch.

## Numbers that would be fun

- [ ] **Water vs land.** Split each leg's distance into over-water and
      over-land using the basemap. A line like "N nm of open ocean" would be a good stat.
- [ ] **Latitude chart.** How far north the route went over time. The Arctic
      stretch from Murmansk to Salekhard would stand out.
- [ ] **Time zones crossed.** One count per leg, plus a running total.
- [ ] **Equator-and-back meter.** Once the route passes 21,600 nm, keep a
      second ring going.
- [ ] **Pace.** Distance per flying day as a rolling average: the "getting
      faster in the jets" curve against the slow island-hopping weeks.
- [ ] **Where next.** Given the current position, list the plausible next
      fields within a day's range of each aircraft in the hangar.

## Sim integration

- [ ] **Read the MSFS logbook directly** instead of copying times by hand,
      and reconcile it against `legs.json` so dropped sessions and double
      entries show up as a diff.
- [ ] **Track logs.** Record the actual flown path via SimConnect and draw
      that instead of the great circle, so detours, holds and the second
      try into Bildudalur become visible.
- [ ] **Altitude profiles** from those track logs: a small climb, cruise and
      descent graph in each detail card.
- [ ] **Live mode.** While a leg is in progress, show the aircraft's position on
      the page and the distance remaining.

## Sharing

- [ ] **A proper social preview image** generated from the current route, so a
      shared link shows the map.
- [ ] **Embeddable widget.** A single `<iframe>` showing the latest leg and
      the running total, for a blog or a profile page.
- [ ] **RSS/Atom feed** of legs (`feed.xml`), so people can follow along.
- [ ] **Printable logbook.** A print stylesheet that lays the journal out like
      a paper pilot's logbook, one day per row.
- [ ] **GPX/KML export** of the whole route or a single leg, to open in Google
      Earth.

## Housekeeping

- [ ] Vendor d3 (or only the pieces used) so the page has no network
      dependency at all.
- [ ] Split `index.html` into `app.js` and `style.css` once it grows again.
- [ ] Load `world.json` lazily, after the journal is up, so the text paints
      first on slow connections.
- [ ] A small Playwright smoke test: page loads, 107 cards render, the map
      draws, replay reaches the end.
