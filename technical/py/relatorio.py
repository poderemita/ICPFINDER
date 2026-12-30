import math
import re
from collections import Counter

from modelos import channels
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
                and k in channels[1:] + ["Fonte"]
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
                if k == "Classe" and v == "A"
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
            raise ValueError("Abas divergentes")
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
                        raise ValueError(f"{name} {cell.coordinate} divergente")
                    if (
                        i
                        and v
                        and k in channels[1:] + ["Fonte"]
                        and (not cell.hyperlink or cell.hyperlink.target != v)
                    ):
                        raise ValueError("Link divergente")
    finally:
        wb.close()


def report(folder, c, events):
    accepted = sorted(
        [p for _, s, _, p in events if s == "QUALIFIED"],
        key=lambda p: (p["row"]["Classe"], -p["row"]["Fit"]),
    )
    rows = [p["row"] for p in accepted]
    counts = Counter(s for _, s, _, _ in events)
    total = sum(q.candidatos for q in c.consultas.values())
    minutes = sum(q.minutos for q in c.consultas.values())
    metrics = {
        "Candidatos encontrados": total,
        "Registros submetidos": len(events),
        "Aprovados": len(rows),
        "Meta": c.meta,
        "Aproveitamento (%)": round(100 * len(rows) / max(total, 1), 2),
        "Minutos por aprovado": round(minutes / len(rows), 2)
        if rows
        else "Sem aprovados",
        "Última consulta": max(q.data for q in c.consultas.values()).isoformat(),
        **{k: counts[k] for k in ["SUPPRESSED", "DUPLICATE", "REJECTED", "REVIEW"]},
        **{"Classe " + k: sum(r["Classe"] == k for r in rows) for k in "ABC"},
        **{"Com " + k: sum(k in r for r in rows) for k in channels},
    }
    geo = []
    for code, q in c.consultas.items():
        n = sum(r["Consulta"] == code for r in rows)
        if n + sum(q.rejeicoes.values()) > q.candidatos:
            raise ValueError("Denominador inconsistente")
        geo.append(
            {
                "Consulta": code,
                "Região": q.regiao,
                "Origem": q.fonte,
                "Amostra": q.candidatos,
                "Aprovados": n,
                "Taxa (%)": round(100 * n / max(1, q.candidatos), 2),
                "Aprovados/h": round(60 * n / q.minutos, 2),
                "Data": q.data.isoformat(),
            }
        )
    evidence = [
        {
            "ID": p["row"]["ID"],
            "Campo": k,
            "Valor": p["row"][k],
            "Fonte": e["url"],
            "Editor": e["editor"],
            "Tipo": e["tipo"],
            "Data": e["data"],
        }
        for p in accepted
        for e in p["sources"]
        for k in e["fatos"]
    ]
    fields = list(
        dict.fromkeys(
            [
                "ID",
                "Nome",
                "Classe",
                "Região",
                "Nicho",
                "Fit",
                "Identidade",
                "Contato",
                "Oportunidade",
                *channels,
            ]
            + [k for r in rows for k in r]
        )
    )
    reasons = Counter(reason for _, s, reason, _ in events if s != "QUALIFIED")
    for q in c.consultas.values():
        reasons.update(q.rejeicoes)
    plans = {
        "Dashboard": (
            ["Indicador", "Valor"],
            [{"Indicador": k, "Valor": v} for k, v in metrics.items()],
        ),
        "Prospects": (fields, rows),
        "Prioridade A": (
            ["ID", "Nome", "Fit", "Motivo", "Gancho"],
            [r for r in rows if r["Classe"] == "A"],
        ),
        "Personalização": (
            ["ID", "Nome", "Experiência", "Hipótese", "Gancho", "Base", "Qualidade"],
            [dict(p["row"], Base=p["hook"]) for p in accepted],
        ),
        "Canais": (["ID", "Nome", *channels], rows),
        "Evidências": (
            ["ID", "Campo", "Valor", "Fonte", "Editor", "Tipo", "Data"],
            evidence,
        ),
        "Geografia": (list(geo[0]), geo),
        "Qualidade": (
            ["Motivo", "Quantidade"],
            [{"Motivo": k, "Quantidade": v} for k, v in reasons.items()],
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
        "# " + md(c.objetivo),
        f"{len(rows)} novos validados de {total} candidatos. Meta de {c.meta}.",
        md(c.analise),
        "## Rendimento por consulta",
    ]
    for g in sorted(geo, key=lambda g: -g["Aprovados/h"]):
        lines.append(
            md(
                f"{g['Região']} · {g['Origem']} · {g['Aprovados']}/{g['Amostra']} · {g['Aprovados/h']} por hora"
            )
        )
    lines += [
        "## Prioridades",
        "Os índices são rubricas de triagem. Consulte a aba Evidências pelo ID para conferir os fatos.",
    ]
    for r in rows:
        lines += [
            "### " + md(f"{r['Classe']} · {r['Nome']} ({r['ID']})"),
            md(r["Motivo"]),
            md(r["Experiência"]),
            "Hipótese comercial — " + md(r["Hipótese"]),
            "Gancho — " + md(r["Gancho"]),
        ]
    (folder / "decisao.md").write_text("\n\n".join(lines), encoding="utf8")
    return geo
