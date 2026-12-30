"""Use python -B export_batch.py technical/batch.json [--publish HASH]."""

import argparse
import json
import re
import tempfile
from collections import Counter
from contextlib import closing
from datetime import date
from pathlib import Path
from types import SimpleNamespace

from models import Campaign
from reporting import md, report
from storage import checkpoint, connect, history, sha, suppress


def write(path, value):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(value, encoding="utf8")
    tmp.replace(path)


def learning(db, tech):
    lines = [
        "# Search performance history",
        "Use comparable samples. Historical yield does not measure purchase intent.",
    ]
    for source, region, n, a, t in db.execute(
        "SELECT source,region,sum(total),sum(approved),sum(minutes) FROM queries GROUP BY source,region ORDER BY sum(approved)*1.0/sum(minutes) DESC"
    ):
        lines.append(
            md(
                f"{source} · {region} · {a}/{n} · {60 * a / t:.2f} approved per hour · "
                + ("small sample" if n < 30 else "retest with a control group")
            )
        )
    for lot, config in db.execute(
        "SELECT lot,config FROM batches WHERE stage='EXPORTED'"
    ):
        for correction in json.loads(config).get("corrections", []):
            lines.append(md(lot + " — " + correction))
    write(tech / "performance.md", "\n\n".join(lines))


def plan(db, c, tech, lot):
    prior = list(
        db.execute(
            "SELECT source,region,term,sum(total),sum(approved),sum(minutes),max(day) FROM queries GROUP BY source,region,term ORDER BY sum(approved)*1.0/sum(minutes) DESC"
        )
    )
    terms = [
        {
            "source": s,
            "region": r,
            "term": q,
            "sample_size": n,
            "approved": a,
            "per_hour": round(60 * a / t, 2),
            "checked_on": d,
        }
        for s, r, q, n, a, t, d in prior
        if (date.today() - date.fromisoformat(d)).days <= c.max_age_days
    ]
    cache = [
        u
        for u, d in db.execute("SELECT url,checked FROM cache")
        if (date.today() - date.fromisoformat(d)).days <= c.max_age_days
    ]
    seeds = [
        f'{prefix} "{c.niche}" "{c.region}" "{c.country}"'.strip()
        for prefix in (
            "",
            "site:instagram.com",
            "site:youtube.com/@",
            "site:linkedin.com/in",
        )
    ]
    pilot = []
    for region, values in getattr(c, "indicators", {}).items():
        if not values.get("sources") or not values.get("checked_on"):
            raise ValueError("Missing indicator source or date")
        if date.fromisoformat(values["checked_on"]) > date.today():
            raise ValueError("Indicator date is in the future")
        pts = values["scores"]
        if (
            set(pts) != set(c.geo_weights)
            or sum(c.geo_weights.values()) != 100
            or not all(
                type(x) == int and 0 <= x <= 100
                for x in [*pts.values(), *c.geo_weights.values()]
            )
        ):
            raise ValueError("Invalid geographic scoring criteria")
        pilot.append(
            {
                "region": region,
                "index": sum(pts[k] * v for k, v in c.geo_weights.items()) / 100,
                "sources": values["sources"],
                "checked_on": values["checked_on"],
            }
        )
    pilot.sort(key=lambda r: -r["index"])
    write(
        tech / (lot + ".plan.json"),
        json.dumps(
            {"queries": seeds, "history": terms, "cache": cache, "pilot": pilot},
            ensure_ascii=False,
            indent=2,
        ),
    )


def prepare(path):
    path = path.resolve()
    if path.parent.name != "technical":
        raise ValueError("Use technical/briefing.json")
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    for k in ("country", "region", "niche"):
        if not isinstance(data.get(k), str) or not data[k].strip():
            raise ValueError(k)
    with closing(connect(path.parent)) as db:
        history(db, path.parent.parent / "output")
        db.commit()
        plan(db, SimpleNamespace(**data), path.parent, path.stem)
    return path.with_suffix(".plan.json")


def run(path, token=None):
    path = path.resolve()
    tech = path.parent
    lot = path.stem
    if tech.name != "technical" or not re.fullmatch("[A-Za-z0-9_-]+", lot):
        raise ValueError("Use technical/batch-N.json")
    raw = path.read_bytes()
    data = json.loads(raw.decode("utf-8-sig"))
    rows = data.pop("records")
    if not isinstance(rows, list):
        raise TypeError("records must be a list")
    c = Campaign.model_validate(data)
    root = tech.parent / "output"
    dest = root / lot
    with closing(connect(tech)) as db:
        if dest.exists():
            saved = db.execute(
                "SELECT digest,stage FROM batches WHERE lot=?", (lot,)
            ).fetchone()
            if saved and saved[1] == "READY" and (dest / "manifest.json").exists():
                manifest = json.loads(
                    (dest / "manifest.json").read_text(encoding="utf8")
                )
                if manifest["digest"] == saved[0] and all(
                    sha((dest / f).read_bytes()) == manifest[f]
                    for f in ["prospects.xlsx", "decision.md"]
                ):
                    db.execute(
                        "UPDATE batches SET stage='EXPORTED' WHERE lot=?", (lot,)
                    )
                    db.commit()
                    learning(db, tech)
                    return "Publication recovered"
            raise FileExistsError(dest)
        other = db.execute(
            "SELECT lot FROM batches WHERE stage!='EXPORTED' AND lot!=?", (lot,)
        ).fetchone()
        if other:
            raise ValueError("Resume this batch first: " + other[0])
        history(db, root)
        suppress(db, c, rows)
        db.commit()
        if lot != "briefing":
            plan(db, c, tech, lot)
        state = [
            list(db.execute("SELECT * FROM imports ORDER BY path")),
            list(db.execute("SELECT k FROM exclusions ORDER BY k")),
        ]
        digest = sha(raw + str(state).encode() + date.today().isoformat().encode())
        events = checkpoint(db, lot, digest, c, rows)
        counts = Counter(s for n, s, r, p in events)
        audit = {
            "digest": digest,
            "counts": counts,
            "rows": [
                {"row_number": i + 1, "status": s, "reason": r, "result": p}
                for i, s, r, p in events
            ],
        }
        write(
            tech / (lot + ".audit.json"),
            json.dumps(audit, ensure_ascii=False, indent=2),
        )
        if not token:
            return digest
        if token != digest:
            raise ValueError("Review is out of date")
        if sum(
            q.candidates - sum(q.rejections.values()) for q in c.queries.values()
        ) != len(rows):
            raise ValueError(
                "Reconcile candidates, initial exclusions, and submitted records"
            )
        assigned = Counter(
            r["query"]
            for r in rows
            if isinstance(r, dict)
            and isinstance(r.get("query"), str)
            and r["query"] in c.queries
        )
        if any(
            assigned[k] > q.candidates - sum(q.rejections.values())
            for k, q in c.queries.items()
        ):
            raise ValueError("Records exceed the query total")
        with tempfile.TemporaryDirectory(dir=tech) as work:
            folder = Path(work) / lot
            folder.mkdir()
            geo = report(folder, c, events)
            manifest = {
                f: sha((folder / f).read_bytes())
                for f in ["prospects.xlsx", "decision.md"]
            }
            write(folder / "manifest.json", json.dumps(dict(manifest, digest=digest)))
            for g in geo:
                k = g["Query"]
                q = c.queries[k]
                db.execute(
                    "INSERT OR REPLACE INTO queries VALUES(?,?,?,?,?,?,?,?,?)",
                    (
                        lot,
                        k,
                        q.source,
                        q.region,
                        q.candidates,
                        g["Approved"],
                        q.minutes,
                        q.checked_on.isoformat(),
                        q.query,
                    ),
                )
            for _, _, _, p in events:
                for e in p.get("sources", []):
                    db.execute(
                        "INSERT OR REPLACE INTO cache VALUES(?,?,?)",
                        (e["url"], e["checked_on"], e["editor"]),
                    )
            db.execute("UPDATE batches SET stage='READY' WHERE lot=?", (lot,))
            db.commit()
            root.mkdir(exist_ok=True)
            folder.rename(dest)
            db.execute("UPDATE batches SET stage='EXPORTED' WHERE lot=?", (lot,))
            db.commit()
            learning(db, tech)
        return str(dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--publish")
    mode.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    print(prepare(args.batch) if args.plan else run(args.batch, args.publish))
