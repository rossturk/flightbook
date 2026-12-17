#!/usr/bin/env python3
"""flightbook — add legs to the log and check that it still holds together.

    just add RKSI ZKPY "HJet HA420" 0:40:29 "North out of Incheon…"
    just check
    just airports

legs.json is canonical. legs.csv and airports.json are regenerated from it,
so never edit those by hand.
"""

import argparse
import csv
import datetime as dt
import json
import math
import os
import pathlib
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEGS = ROOT / "legs.json"
PORTS = ROOT / "airports.json"
CSV = ROOT / "legs.csv"
CACHE = ROOT / ".cache" / "airports.csv"

OURAIRPORTS = ("https://raw.githubusercontent.com/davidmegginson/"
               "ourairports-data/main/airports.csv")

# Fields MSFS exposes under an identifier OurAirports does not index: every
# code column on the real record is blank, so it only exists under an internal
# id. Keyed by the identifier the sim shows. Add to this as misses turn up —
# there is no way to spot them other than a failed lookup.
ALIASES = {
    "6JUYH": "US-1484",   # Coyote Flats, CA — 9,988 ft, filed as closed
    "HOSPO": "JP-0052",   # Hokkaido Spaceport, Taiki
    "CYCV": "CA-0538",    # Pretty Estates Resort, Harrison Mills BC
}

# The hangar. Guards against "HJet" / "Honda Jet" / "HA420" drifting in.
AIRCRAFT = [
    "HJet HA420", "Citation CJ4", "Citation Longitude", "Delmonte Fanracer",
    "JMB Vertigo", "Edgley Optica", "Diamond DA62",
]

SEQ_STEP = 10


# ---------------------------------------------------------------- utilities

def die(msg, *more):
    print(f"error: {msg}", file=sys.stderr)
    for line in more:
        print(f"       {line}", file=sys.stderr)
    sys.exit(1)


def load():
    legs = json.loads(LEGS.read_text())
    ports = json.loads(PORTS.read_text())
    return legs, ports


def nm(a, b, ports):
    """Great-circle distance in nautical miles."""
    la1, lo1, la2, lo2 = map(math.radians, (ports[a]["lat"], ports[a]["lon"],
                                            ports[b]["lat"], ports[b]["lon"]))
    h = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 2 * 3440.065 * math.asin(math.sqrt(h))


def parse_minutes(raw):
    """Accept 72, '72', '0:40:29', '00:40:29', or '-' / '' for null.

    The sim logbook shows durations as h:mm:ss; rounds to the nearest minute.
    """
    if raw is None or str(raw).strip() in ("", "-", "null", "none"):
        return None
    s = str(raw).strip()
    if ":" in s:
        parts = [int(p) for p in s.split(":")]
        while len(parts) < 3:
            parts.append(0)
        h, m, sec = parts[:3]
        return round(h * 60 + m + sec / 60)
    return int(s)


def write_all(legs, ports):
    """legs.json one object per line (readable diffs), then the derived files."""
    LEGS.write_text("[\n" + ",\n".join(
        json.dumps(l, ensure_ascii=False) for l in legs) + "\n]\n")
    PORTS.write_text(json.dumps({k: ports[k] for k in sorted(ports)},
                                indent=0, ensure_ascii=False) + "\n")
    with CSV.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["seq", "date", "aircraft", "from", "via", "to", "minutes", "note"])
        for l in legs:
            w.writerow([l["seq"], l["date"], l["aircraft"], l["from"],
                        " ".join(l["via"]), l["to"],
                        "" if l["minutes"] is None else l["minutes"], l["note"]])


# ------------------------------------------------------------- OurAirports

def ourairports_rows():
    """The OurAirports table, cached under .cache/ (gitignored)."""
    if not CACHE.exists():
        CACHE.parent.mkdir(exist_ok=True)
        print(f"fetching {OURAIRPORTS} …", file=sys.stderr)
        try:
            with urllib.request.urlopen(OURAIRPORTS, timeout=120) as r:
                CACHE.write_bytes(r.read())
        except Exception as e:                                  # noqa: BLE001
            if CACHE.exists():
                CACHE.unlink()
            die(f"could not fetch OurAirports ({e})",
                "download it by hand to .cache/airports.csv and try again")
    with CACHE.open(newline="", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def resolve(idents):
    """Look identifiers up in OurAirports. Returns (found, missing)."""
    want = set(idents)
    targets = {ALIASES[i]: i for i in want if i in ALIASES}
    found = {}
    for r in ourairports_rows():
        hit = None
        if r["ident"] in targets:
            hit = targets[r["ident"]]
        else:
            for col in ("ident", "gps_code", "local_code", "icao_code"):
                # Four columns, not one: the sim and the data disagree often.
                if r[col] and r[col] in want and r[col] not in ALIASES:
                    hit = r[col]
                    break
        if hit and hit not in found:
            found[hit] = {
                "ident": hit,
                "name": r["name"],
                "lat": round(float(r["latitude_deg"]), 4),
                "lon": round(float(r["longitude_deg"]), 4),
                "municipality": r["municipality"],
                "country": r["iso_country"],
                "type": r["type"],
                "source": ("ourairports:" + r["ident"]) if hit in ALIASES else "ourairports",
            }
    return found, sorted(want - set(found))


# -------------------------------------------------------------------- check

def problems(legs, ports):
    out = []
    for i in range(len(legs) - 1):
        if legs[i]["to"] != legs[i + 1]["from"]:
            out.append(f"chain break: {legs[i]['id']} ends {legs[i]['to']}, "
                       f"{legs[i+1]['id']} starts {legs[i+1]['from']}")

    seqs = [l["seq"] for l in legs]
    if seqs != sorted(seqs):
        out.append("seq is not ascending")
    dupes = {s for s in seqs if seqs.count(s) > 1}
    if dupes:
        out.append(f"duplicate seq: {sorted(dupes)}")

    ids = [l["id"] for l in legs]
    if len(set(ids)) != len(ids):
        out.append("duplicate leg ids")

    used = set()
    for l in legs:
        used |= {l["from"], l["to"], *l["via"]}
    unknown = sorted(used - set(ports))
    if unknown:
        out.append(f"not in airports.json: {unknown} — run `just airports`")

    dates = [l["date"] for l in legs]
    for i in range(len(dates) - 1):
        if dates[i] > dates[i + 1]:
            out.append(f"date goes backwards at {legs[i+1]['id']} "
                       f"({dates[i]} then {dates[i+1]})")

    # The double-logging bug: the same hop entered twice, once from the app and
    # once from a conversation, renders as a repeat with a phantom gap.
    for i in range(len(legs) - 1):
        if (legs[i]["from"], legs[i]["to"]) == (legs[i + 1]["from"], legs[i + 1]["to"]):
            out.append(f"same hop twice in a row: {legs[i]['id']} and {legs[i+1]['id']}")

    if CSV.exists():
        rows = list(csv.DictReader(CSV.open(newline="")))
        if len(rows) != len(legs) or any(
                int(r["seq"]) != l["seq"] for r, l in zip(rows, legs)):
            out.append("legs.csv is out of step with legs.json — run `just check --fix`")
    return out


def cmd_check(args):
    legs, ports = load()
    if args.fix:
        write_all(legs, ports)
        print("regenerated legs.csv and airports.json")
    found = problems(legs, ports)
    if found:
        for p in found:
            print(f"✗ {p}")
        sys.exit(1)
    used = set()
    for l in legs:
        used |= {l["from"], l["to"], *l["via"]}
    total = sum(nm(l["from"], l["to"], ports) for l in legs if l["from"] in ports)
    print(f"✓ {len(legs)} legs, chain unbroken, {len(used)} airfields, "
          f"{len({ports[i]['country'] for i in used})} countries")
    print(f"  {legs[0]['from']} → {legs[-1]['to']}, "
          f"{total:,.0f} nm of great circle, "
          f"{sum(l['minutes'] or 0 for l in legs)/60:.1f} logged hours")


# ---------------------------------------------------------------------- add

def cmd_add(args):
    legs, ports = load()
    last = legs[-1]
    frm, to = args.frm.upper(), args.to.upper()
    via = [v.strip().upper() for v in args.via.split(",") if v.strip()] if args.via else []

    if args.aircraft not in AIRCRAFT:
        near = [a for a in AIRCRAFT if args.aircraft.lower() in a.lower()]
        die(f"unknown aircraft {args.aircraft!r}",
            f"did you mean {near[0]!r}?" if near else "known: " + ", ".join(AIRCRAFT),
            "add it to AIRCRAFT in scripts/flightbook.py if it is new")

    # Duplicates are checked before the chain, because the usual way a leg gets
    # logged twice also breaks the chain — and "already logged" is the useful
    # message, not "the log is somewhere else".
    for l in legs:
        if (l["from"], l["to"]) == (frm, to) and not args.force:
            die(f"{frm} → {to} is already logged as {l['id']} ({l['date']})",
                "this is the double-logging bug: the leg was probably entered",
                "from the app already. pass --force if you really flew it twice")

    if frm != last["to"] and not args.force:
        die(f"chain break: the log is at {last['to']}, this leg starts at {frm}",
            f"last leg was {last['id']}: {last['from']} → {last['to']} on {last['date']}",
            "pass --force if the gap is real and you will fix it by hand")

    seq = last["seq"] + SEQ_STEP
    leg = {
        "id": f"leg-{seq}",
        "seq": seq,
        "date": args.date or dt.date.today().isoformat(),
        "aircraft": args.aircraft,
        "from": frm,
        "via": via,
        "to": to,
        "minutes": parse_minutes(args.minutes),
        "note": args.note,
    }

    unknown = [i for i in (frm, to, *via) if i not in ports]
    if unknown:
        print(f"resolving {', '.join(unknown)} …", file=sys.stderr)
        found, missing = resolve(unknown)
        if missing:
            die(f"could not resolve {', '.join(missing)}",
                "if OurAirports files it under an internal id, add it to ALIASES",
                "in scripts/flightbook.py; if it is sim-only, add it to",
                "airports.json by hand with \"source\": \"sim\"")
        ports.update(found)
        for i in unknown:
            p = ports[i]
            print(f"  {i}  {p['name']} ({p['country']})"
                  + (f"  via {p['source']}" if ":" in p["source"] else ""))

    legs.append(leg)
    write_all(legs, ports)

    found = problems(legs, ports)
    if found:
        for p in found:
            print(f"✗ {p}", file=sys.stderr)
        die("the log is inconsistent after that — fix it before committing")

    hops = [frm, *via, to]
    dist = sum(nm(a, b, ports) for a, b in zip(hops, hops[1:]))
    mins = leg["minutes"]
    kt = dist / (mins / 60) if mins else None
    print(f"✓ {leg['id']}  {' → '.join(hops)}  {dist:,.0f} nm"
          + (f"  {mins} min" if mins else "  (no time)")
          + (f"  ·  {kt:,.0f} kt block" if kt else ""))
    print(f"  {len(legs)} legs. Position {to} — {ports[to]['name']}")
    # A block speed outside this range usually means a mistyped time or the
    # wrong airport, not a remarkable flight.
    if kt and not 40 <= kt <= 500:
        print(f"  ! {kt:,.0f} kt block is improbable — check the time and the "
              f"identifiers", file=sys.stderr)


# ----------------------------------------------------------------- airports

def cmd_airports(args):
    """Rebuild airports.json from scratch for every identifier the log uses."""
    legs, old = load()
    used = set()
    for l in legs:
        used |= {l["from"], l["to"], *l["via"]}
    found, missing = resolve(used)
    for i in missing:                       # keep hand-added, sim-only fields
        if i in old:
            found[i] = old[i]
            print(f"keeping hand-added {i} ({old[i]['name']})")
        else:
            die(f"could not resolve {i} and it is not in airports.json already")
    write_all(legs, found)
    print(f"✓ airports.json rebuilt: {len(found)} fields")


# --------------------------------------------------------------------- main

def main():
    p = argparse.ArgumentParser(prog="flightbook", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add", help="append a leg")
    a.add_argument("frm", metavar="FROM")
    a.add_argument("to", metavar="TO")
    a.add_argument("aircraft")
    a.add_argument("minutes", help="72, or 0:40:29 straight off the logbook, or - for none")
    a.add_argument("note")
    a.add_argument("--via", help="comma-separated intermediate landings")
    a.add_argument("--date", help="YYYY-MM-DD (default today)")
    a.add_argument("--force", action="store_true", help="override the chain and duplicate checks")
    a.set_defaults(fn=cmd_add)

    c = sub.add_parser("check", help="validate the log")
    c.add_argument("--fix", action="store_true", help="regenerate legs.csv and airports.json first")
    c.set_defaults(fn=cmd_check)

    r = sub.add_parser("airports", help="rebuild airports.json from OurAirports")
    r.set_defaults(fn=cmd_airports)

    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
