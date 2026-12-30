"""Local sync plan. The authorized connector writes and verifies changes."""

import json
import sys
from pathlib import Path

from openpyxl import load_workbook


def reconcile(local, remote):
    header = remote[0] if remote else local[0]
    if len(set(header)) != len(header) or not set(local[0]) <= set(header):
        raise ValueError("Incompatible headers. Use a dedicated worksheet.")
    ids = {}
    for i, row in enumerate(remote[1:], 2):
        if not any(row):
            continue
        d = dict(zip(header, row))
        key = str(d.get("ID") or "").strip().casefold()
        if not key or key in ids:
            raise ValueError("Missing or duplicate ID in the destination")
        ids[key] = (i, d)
    result = {"header": header, "new": [], "conflicts": [], "confirmed": []}
    seen = set()
    for row in local[1:]:
        d = dict(zip(local[0], row))
        k = str(d["ID"] or "").strip().casefold()
        if not k or k in seen:
            raise ValueError("Invalid local ID")
        seen.add(k)
        if k not in ids:
            result["new"].append([d.get(f) for f in header])
        else:
            n, old = ids[k]
            changes = [
                f
                for f, v in d.items()
                if old.get(f) != v and not (v is None and old.get(f) == "")
            ]
            if changes:
                result["conflicts"].append(
                    {"ID": d["ID"], "row_number": n, "fields": changes}
                )
            else:
                result["confirmed"].append(d["ID"])
    return result


if __name__ == "__main__":
    wb = load_workbook(sys.argv[1], read_only=True)
    try:
        remote = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8-sig"))
        result = reconcile(list(wb["Prospects"].values), remote)
        Path(sys.argv[3]).write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8"
        )
    finally:
        wb.close()
