"""Use python -B exportar.py technical/lote.json [--publicar HASH]."""

import argparse
import json
import re
import tempfile
from collections import Counter
from contextlib import closing
from datetime import date
from pathlib import Path
from types import SimpleNamespace

from modelos import Campaign
from relatorio import md, report
from storage import checkpoint, connect, history, sha, suppress


def write(path, value):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(value, encoding="utf8")
    tmp.replace(path)


def learning(db, tech):
    lines = [
        "# Histórico de rendimento",
        "Use amostras comparáveis. Rendimento histórico não equivale a intenção de compra.",
    ]
    for source, region, n, a, t in db.execute(
        "SELECT source,region,sum(total),sum(approved),sum(minutes) FROM queries GROUP BY source,region ORDER BY sum(approved)*1.0/sum(minutes) DESC"
    ):
        lines.append(
            md(
                f"{source} · {region} · {a}/{n} · {60 * a / t:.2f} aprovados/h · "
                + ("amostra pequena" if n < 30 else "retestar com controle")
            )
        )
    for lot, config in db.execute(
        "SELECT lot,config FROM batches WHERE stage='EXPORTED'"
    ):
        for correction in json.loads(config)["correcoes"]:
            lines.append(md(lot + " — " + correction))
    write(tech / "rendimento.md", "\n\n".join(lines))


def plan(db, c, tech, lot):
    prior = list(
        db.execute(
            "SELECT source,region,term,sum(total),sum(approved),sum(minutes),max(day) FROM queries GROUP BY source,region,term ORDER BY sum(approved)*1.0/sum(minutes) DESC"
        )
    )
    terms = [
        {
            "origem": s,
            "regiao": r,
            "termo": q,
            "amostra": n,
            "aprovados": a,
            "por_hora": round(60 * a / t, 2),
            "data": d,
        }
        for s, r, q, n, a, t, d in prior
        if (date.today() - date.fromisoformat(d)).days <= c.validade
    ]
    cache = [
        u
        for u, d in db.execute("SELECT url,checked FROM cache")
        if (date.today() - date.fromisoformat(d)).days <= c.validade
    ]
    seeds = [
        f'{prefix} "{c.nicho}" "{c.regiao}" "{c.pais}"'.strip()
        for prefix in (
            "",
            "site:instagram.com",
            "site:youtube.com/@",
            "site:linkedin.com/in",
        )
    ]
    pilot = []
    for region, values in getattr(c, "indicadores", {}).items():
        if not values.get("fontes") or not values.get("data"):
            raise ValueError("Indicador sem fonte ou data")
        if date.fromisoformat(values["data"]) > date.today():
            raise ValueError("Indicador futuro")
        pts = values["notas"]
        if (
            set(pts) != set(c.pesos_geo)
            or sum(c.pesos_geo.values()) != 100
            or not all(
                type(x) == int and 0 <= x <= 100
                for x in [*pts.values(), *c.pesos_geo.values()]
            )
        ):
            raise ValueError("Rubrica geográfica inconsistente")
        pilot.append(
            {
                "regiao": region,
                "indice": sum(pts[k] * v for k, v in c.pesos_geo.items()) / 100,
                "fontes": values["fontes"],
                "data": values["data"],
            }
        )
    pilot.sort(key=lambda r: -r["indice"])
    write(
        tech / (lot + ".plano.json"),
        json.dumps(
            {"consultas": seeds, "historico": terms, "cache": cache, "piloto": pilot},
            ensure_ascii=False,
            indent=2,
        ),
    )


def prepare(path):
    path = path.resolve()
    if path.parent.name != "technical":
        raise ValueError("Use technical/briefing.json")
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    for k in ("pais", "regiao", "nicho"):
        if not isinstance(data.get(k), str) or not data[k].strip():
            raise ValueError(k)
    with closing(connect(path.parent)) as db:
        history(db, path.parent.parent / "output")
        db.commit()
        plan(db, SimpleNamespace(**data), path.parent, path.stem)
    return path.with_suffix(".plano.json")


def run(path, token=None):
    path = path.resolve()
    tech = path.parent
    lot = path.stem
    if tech.name != "technical" or not re.fullmatch("[A-Za-z0-9_-]+", lot):
        raise ValueError("Use technical/lote-N.json")
    raw = path.read_bytes()
    data = json.loads(raw.decode("utf-8-sig"))
    rows = data.pop("registros")
    if not isinstance(rows, list):
        raise TypeError("registros deve ser lista")
    c = Campaign.model_validate(data)
    root = tech.parent / "output"
    dest = root / lot
    with closing(connect(tech)) as db:
        if dest.exists():
            saved = db.execute(
                "SELECT digest,stage FROM batches WHERE lot=?", (lot,)
            ).fetchone()
            if saved and saved[1] == "READY" and (dest / "controle.json").exists():
                manifest = json.loads(
                    (dest / "controle.json").read_text(encoding="utf8")
                )
                if manifest["digest"] == saved[0] and all(
                    sha((dest / f).read_bytes()) == manifest[f]
                    for f in ["prospects.xlsx", "decisao.md"]
                ):
                    db.execute(
                        "UPDATE batches SET stage='EXPORTED' WHERE lot=?", (lot,)
                    )
                    db.commit()
                    learning(db, tech)
                    return "Publicação recuperada"
            raise FileExistsError(dest)
        other = db.execute(
            "SELECT lot FROM batches WHERE stage!='EXPORTED' AND lot!=?", (lot,)
        ).fetchone()
        if other:
            raise ValueError("Retome primeiro o lote " + other[0])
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
            "contagens": counts,
            "linhas": [
                {"linha": i + 1, "estado": s, "motivo": r, "resultado": p}
                for i, s, r, p in events
            ],
        }
        write(
            tech / (lot + ".auditoria.json"),
            json.dumps(audit, ensure_ascii=False, indent=2),
        )
        if not token:
            return digest
        if token != digest:
            raise ValueError("Revisão desatualizada")
        if sum(
            q.candidatos - sum(q.rejeicoes.values()) for q in c.consultas.values()
        ) != len(rows):
            raise ValueError("Concilie candidatos, descartes prévios e registros")
        assigned = Counter(
            r["consulta"]
            for r in rows
            if isinstance(r, dict)
            and isinstance(r.get("consulta"), str)
            and r["consulta"] in c.consultas
        )
        if any(
            assigned[k] > q.candidatos - sum(q.rejeicoes.values())
            for k, q in c.consultas.items()
        ):
            raise ValueError("Registros excedem o total da consulta")
        with tempfile.TemporaryDirectory(dir=tech) as work:
            folder = Path(work) / lot
            folder.mkdir()
            geo = report(folder, c, events)
            manifest = {
                f: sha((folder / f).read_bytes())
                for f in ["prospects.xlsx", "decisao.md"]
            }
            write(folder / "controle.json", json.dumps(dict(manifest, digest=digest)))
            for g in geo:
                k = g["Consulta"]
                q = c.consultas[k]
                db.execute(
                    "INSERT OR REPLACE INTO queries VALUES(?,?,?,?,?,?,?,?,?)",
                    (
                        lot,
                        k,
                        q.fonte,
                        q.regiao,
                        q.candidatos,
                        g["Aprovados"],
                        q.minutos,
                        q.data.isoformat(),
                        q.consulta,
                    ),
                )
            for _, _, _, p in events:
                for e in p.get("sources", []):
                    db.execute(
                        "INSERT OR REPLACE INTO cache VALUES(?,?,?)",
                        (e["url"], e["data"], e["editor"]),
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
    parser.add_argument("lote", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--publicar")
    mode.add_argument("--planejar", action="store_true")
    args = parser.parse_args()
    print(prepare(args.lote) if args.planejar else run(args.lote, args.publicar))
