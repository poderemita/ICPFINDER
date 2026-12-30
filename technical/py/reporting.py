import math
import re
from collections import Counter

from models import channels
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


def md(s):
    return re.sub(r"([\\\[\]()<>*_#|!])", r"\\\1", str(s))


def sheet(wb, name, fields, rows):
    ws = wb.create_sheet(name)
    ws.freeze_panes = "B2"
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = "1535DE" if name != "Dashboard" else "009A87"
    widths = [
        max(
            17,
            min(
                52, max([len(f) + 3] + [len(str(r.get(f, ""))) + 3 for r in rows[:100]])
            ),
        )
        for f in fields
    ]
    for j, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    for i, r in enumerate([dict(zip(fields, fields)), *rows], 1):
        lines = 1
        for j, k in enumerate(fields, 1):
            v = r.get(k, "")
            if v == "":
                continue
            c = ws.cell(i, j, v)
            if isinstance(v, str):
                c.data_type = "s"
            link = (
                i > 1
                and k in channels[1:] + ["Source"]
                and isinstance(v, str)
                and v.startswith(("https://", "http://"))
            )
            if link:
                c.hyperlink = v
            c.font = Font(
                name="Calibri",
                size=11,
                bold=i == 1 or j == 1,
                color="FFFFFF" if i == 1 else "123BDE" if link else "102446",
            )
            c.fill = PatternFill(
                "solid",
                fgColor="102446"
                if i == 1
                else "DBF7F1"
                if k == "Tier" and v == "A"
                else "EFF4FF"
                if i % 2 == 0
                else "FFFFFF",
            )
            c.alignment = Alignment(vertical="center", wrap_text=True)
            lines = max(lines, math.ceil(len(str(v)) / (widths[j - 1] * 0.82)))
        ws.row_dimensions[i].height = min(405, 18 * lines + 14)
    ws.auto_filter.ref = ws.dimensions


def verify(path, plans):
    wb = load_workbook(path)
    try:
        if wb.sheetnames != list(plans):
            raise ValueError("Worksheet mismatch")
        for name, (fields, rows) in plans.items():
            ws = wb[name]
            if (
                ws.max_row != 1 + len(rows)
                or not ws.auto_filter.ref
                or ws.freeze_panes != "B2"
            ):
                raise ValueError(name)
            for i, cells in enumerate(ws.rows):
                for k, cell in zip(fields, cells):
                    v = rows[i - 1].get(k) if i else k
                    if cell.data_type == "f" or cell.value != v:
                        raise ValueError(f"{name} {cell.coordinate} mismatch")
                    if (
                        i
                        and v
                        and k in channels[1:] + ["Source"]
                        and (not cell.hyperlink or cell.hyperlink.target != v)
                    ):
                        raise ValueError("Hyperlink mismatch")
    finally:
        wb.close()


def report(folder, c, events):
    accepted = sorted(
        [p for _, s, _, p in events if s == "QUALIFIED"],
        key=lambda p: (p["row"]["Tier"], -p["row"]["Fit"]),
    )
    rows = [p["row"] for p in accepted]
    counts = Counter(s for _, s, _, _ in events)
    total = sum(q.candidates for q in c.queries.values())
    minutes = sum(q.minutes for q in c.queries.values())
    metrics = {
        "Candidates found": total,
        "Records submitted": len(events),
        "Approved": len(rows),
        "Target": c.target,
        "Approval rate (%)": round(100 * len(rows) / max(total, 1), 2),
        "Minutes per approved prospect": round(minutes / len(rows), 2)
        if rows
        else "No approved prospects",
        "Most recent search": max(q.checked_on for q in c.queries.values()).isoformat(),
        **{k: counts[k] for k in ["SUPPRESSED", "DUPLICATE", "REJECTED", "REVIEW"]},
        **{"Tier " + k: sum(r["Tier"] == k for r in rows) for k in "ABC"},
        **{"With " + k: sum(k in r for r in rows) for k in channels},
    }
    geo = []
    for code, q in c.queries.items():
        n = sum(r["Query"] == code for r in rows)
        if n + sum(q.rejections.values()) > q.candidates:
            raise ValueError("Inconsistent sample size")
        geo.append(
            {
                "Query": code,
                "Region": q.region,
                "Search source": q.source,
                "Sample": q.candidates,
                "Approved": n,
                "Approval rate (%)": round(100 * n / max(1, q.candidates), 2),
                "Approved per hour": round(60 * n / q.minutes, 2),
                "Date": q.checked_on.isoformat(),
            }
        )
    evidence = [
        {
            "ID": p["row"]["ID"],
            "Field": k,
            "Value": p["row"][k],
            "Source": e["url"],
            "Editor": e["editor"],
            "Type": e["type"],
            "Date": e["checked_on"],
        }
        for p in accepted
        for e in p["sources"]
        for k in e["facts"]
    ]
    fields = list(
        dict.fromkeys(
            [
                "ID",
                "Name",
                "Tier",
                "Region",
                "Niche",
                "Fit",
                "Identity",
                "Contact",
                "Opportunity",
                *channels,
            ]
            + [k for r in rows for k in r]
        )
    )
    reasons = Counter(reason for _, s, reason, _ in events if s != "QUALIFIED")
    for q in c.queries.values():
        reasons.update(q.rejections)
    plans = {
        "Dashboard": (
            ["Metric", "Value"],
            [{"Metric": k, "Value": v} for k, v in metrics.items()],
        ),
        "Prospects": (fields, rows),
        "Priority A": (
            ["ID", "Name", "Fit", "Reason", "Hook"],
            [r for r in rows if r["Tier"] == "A"],
        ),
        "Personalization": (
            ["ID", "Name", "Experience", "Hypothesis", "Hook", "Base", "Quality"],
            [dict(p["row"], Base=p["hook"]) for p in accepted],
        ),
        "Channels": (["ID", "Name", *channels], rows),
        "Evidence": (
            ["ID", "Field", "Value", "Source", "Editor", "Type", "Date"],
            evidence,
        ),
        "Geography": (list(geo[0]), geo),
        "Quality": (
            ["Reason", "Count"],
            [{"Reason": k, "Count": v} for k, v in reasons.items()],
        ),
    }
    wb = Workbook()
    wb.remove(wb.active)
    for name, (fields, items) in plans.items():
        sheet(wb, name, fields, items)
    path = folder / "prospects.xlsx"
    wb.save(path)
    verify(path, plans)
    lines = [
        "# " + md(c.objective),
        f"{len(rows)} new prospects verified out of {total} candidates. Target: {c.target}.",
        md(c.analysis),
        "## Results by search query",
    ]
    for g in sorted(geo, key=lambda g: -g["Approved per hour"]):
        lines.append(
            md(
                f"{g['Region']} · {g['Search source']} · {g['Approved']}/{g['Sample']} · {g['Approved per hour']} per hour"
            )
        )
    lines += [
        "## Priorities",
        "Scores help prioritize prospects. Look up each ID on the Evidence tab to verify the facts.",
    ]
    for r in rows:
        lines += [
            "### " + md(f"{r['Tier']} · {r['Name']} ({r['ID']})"),
            md(r["Reason"]),
            md(r["Experience"]),
            "Business hypothesis — " + md(r["Hypothesis"]),
            "Hook — " + md(r["Hook"]),
        ]
    (folder / "decision.md").write_text("\n\n".join(lines), encoding="utf8")
    return geo
