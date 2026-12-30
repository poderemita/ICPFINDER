import hashlib
import json
import sqlite3
from datetime import date

from modelos import Prospect, channels, clean_url, networks, norm, qualify
from openpyxl import load_workbook
from pydantic import ValidationError


def sha(data):
    return hashlib.sha256(data).hexdigest()


def connect(tech):
    folder = tech / "database"
    folder.mkdir(exist_ok=True)
    db = sqlite3.connect(folder / "icpfinder.sqlite3")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS batches(lot TEXT PRIMARY KEY,digest TEXT,day TEXT,stage TEXT,config TEXT);
    CREATE TABLE IF NOT EXISTS events(lot TEXT,n INTEGER,state TEXT,reason TEXT,payload TEXT,PRIMARY KEY(lot,n));
    CREATE TABLE IF NOT EXISTS ids(k TEXT,lot TEXT,owner TEXT,PRIMARY KEY(k,lot,owner));
    CREATE TABLE IF NOT EXISTS exclusions(k TEXT PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS imports(path TEXT PRIMARY KEY,digest TEXT);
    CREATE TABLE IF NOT EXISTS queries(lot TEXT,q TEXT,source TEXT,region TEXT,total INTEGER,approved INTEGER,minutes REAL,day TEXT,term TEXT,PRIMARY KEY(lot,q));
    CREATE TABLE IF NOT EXISTS cache(url TEXT PRIMARY KEY,checked TEXT,editor TEXT);
    """)
    return db


def key(s):
    s = str(s).strip()
    if "://" in s:
        from urllib.parse import urlsplit

        s = clean_url(s)
        for field, (domain, _) in networks.items():
            if urlsplit(s).hostname in (domain, "m." + domain):
                try:
                    s = clean_url(s, field)
                except ValueError:
                    pass
                break
        return "url:" + s.split("://", 1)[1]
    return ("email:" if "@" in s else "id:") + s.casefold()


def identities(r):
    keys = set()
    for f in ["ID", *channels]:
        if r.get(f):
            try:
                keys.add(key(r[f]))
            except (ValueError, UnicodeError):
                pass
    if r.get("Nome") and r.get("Região"):
        keys.add("name:" + norm(str(r["Nome"])) + "|" + norm(str(r["Região"])))
    return keys


def index(db, lot, r):
    db.executemany(
        "INSERT OR IGNORE INTO ids VALUES(?,?,?)",
        [(k, lot, r["ID"]) for k in identities(r)],
    )


def history(db, root):
    for f in root.rglob("prospects.xlsx"):
        name = str(f.relative_to(root))
        digest = sha(f.read_bytes())
        old = db.execute("SELECT digest FROM imports WHERE path=?", (name,)).fetchone()
        if old and old[0] == digest:
            continue
        wb = load_workbook(f, read_only=True)
        try:
            rows = wb["Prospects"].values
            header = next(rows)
            if "ID" not in header:
                raise ValueError("Histórico sem ID")
            for row in rows:
                r = dict(zip(header, row))
                if r.get("ID"):
                    index(db, "legacy:" + name, r)
                    if str(r.get("NaoContatar")).casefold() in ("true", "sim", "1"):
                        db.executemany(
                            "INSERT OR IGNORE INTO exclusions VALUES(?)",
                            [(k,) for k in identities(r)],
                        )
                elif any(row):
                    raise ValueError("Registro histórico sem ID")
            db.execute("INSERT OR REPLACE INTO imports VALUES(?,?)", (name, digest))
        finally:
            wb.close()


def suppress(db, c, rows):
    denied = {key(v) for v in c.exclusoes}
    for raw in rows:
        if isinstance(raw, dict) and raw.get("NaoContatar") is True:
            d = raw.get("dados")
            denied.update(
                identities({**(d if isinstance(d, dict) else {}), "ID": raw.get("ID")})
            )
    db.executemany("INSERT OR IGNORE INTO exclusions VALUES(?)", [(k,) for k in denied])


def evaluate(db, lot, c, raw):
    try:
        p = Prospect.model_validate(raw)
        keys = identities({**p.dados, "ID": p.ID})
        if p.NaoContatar or any(
            db.execute("SELECT 1 FROM exclusions WHERE k=?", (k,)).fetchone()
            for k in keys
        ):
            return "SUPPRESSED", "Restrição de contato", {}
        r = qualify(p, c)
        if r is None:
            return "REJECTED", "Critério eliminatório", {}
        hits = {
            k
            for k in keys
            if db.execute("SELECT 1 FROM ids WHERE k=?", (k,)).fetchone()
        }
        if hits:
            if key(p.ID) in hits:
                return "DUPLICATE", "ID existente", {}
            shared = {key(r[k]) for k in ("Website", "Formulário", "Email") if k in r}
            if not (
                c.unidade.lower() == "filial"
                and p.filial_distinta
                and "Endereço" in r
                and hits <= shared
            ):
                return "REVIEW", "Possível duplicata ou contato compartilhado", {}
        index(db, lot, r)
        return (
            "QUALIFIED",
            "",
            {
                "row": r,
                "sources": [e.model_dump(mode="json") for e in p.fontes],
                "scores": p.notas,
                "checks": p.criterios,
                "hook": p.base_gancho,
                "branch": p.filial_distinta,
            },
        )
    except ValidationError as exc:
        return (
            "REVIEW",
            ", ".join(str(e["loc"]) + " " + e["type"] for e in exc.errors()[:4]),
            {},
        )
    except (ValueError, UnicodeError) as exc:
        return "REVIEW", str(exc)[:200], {}


def checkpoint(db, lot, digest, c, rows):
    today = date.today().isoformat()
    old = db.execute(
        "SELECT digest,day,stage FROM batches WHERE lot=?", (lot,)
    ).fetchone()
    if old and old[2] == "EXPORTED":
        raise ValueError("Lote já exportado")
    if not old or old[:2] != (digest, today):
        db.execute("DELETE FROM events WHERE lot=?", (lot,))
        db.execute("DELETE FROM queries WHERE lot=?", (lot,))
        db.execute("DELETE FROM ids WHERE lot=?", (lot,))
        db.execute(
            "INSERT OR REPLACE INTO batches VALUES(?,?,?,?,?)",
            (lot, digest, today, "RUNNING", c.model_dump_json()),
        )
        db.commit()
    done = db.execute("SELECT COUNT(*) FROM events WHERE lot=?", (lot,)).fetchone()[0]
    for i, raw in enumerate(rows[done:], done):
        state, reason, payload = evaluate(db, lot, c, raw)
        db.execute(
            "INSERT INTO events VALUES(?,?,?,?,?)",
            (lot, i, state, reason, json.dumps(payload, ensure_ascii=False)),
        )
        if (i + 1) % 50 == 0:
            db.commit()
    db.commit()
    return [
        (n, state, reason, json.loads(payload))
        for n, state, reason, payload in db.execute(
            "SELECT n,state,reason,payload FROM events WHERE lot=? ORDER BY n", (lot,)
        )
    ]
