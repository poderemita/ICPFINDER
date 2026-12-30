import json
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "py"))
from exportar import run
from modelos import Campaign, Evidence, Prospect, clean_url, weights

today = date.today().isoformat()


def candidate(i=1):
    d = {
        "Nome": f"Escola {i}",
        "Região": "Recife",
        "Nicho": "Educação",
        "Experiência": "Oficinas desde 2020",
        "Website": f"https://escola{i}.test",
        "Email": f"oi@escola{i}.test",
        "Instagram": f"https://instagram.com/escola{i}",
    }
    return {
        "ID": f"ORG-{i}",
        "consulta": "q1",
        "dados": d,
        "NaoContatar": False,
        "Validado": True,
        "conflito": False,
        "criterios": {"oficinas": True, "encerrada": False},
        "notas": {k: 90 for k in weights},
        "motivo": "Oficinas ativas",
        "hipotese": "Pode precisar de materiais",
        "gancho": "Oficinas desde 2020",
        "base_gancho": "Experiência",
        "qualidade": [2] * 5,
        "fontes": [
            {
                "url": d["Website"],
                "editor": d["Nome"],
                "tipo": "primária",
                "data": today,
                "fatos": d.copy(),
            },
            {
                "url": f"https://diretorio.test/{i}",
                "editor": "Associação",
                "tipo": "independente",
                "data": today,
                "fatos": {"Nome": d["Nome"], "Região": d["Região"]},
            },
        ],
    }


def campaign(*rows):
    return {
        "versao": "2.0",
        "pais": "Brasil",
        "regiao": "Recife",
        "unidade": "empresa",
        "nicho": "Educação",
        "meta": 10,
        "objetivo": "Parcerias com escolas",
        "analise": "Amostra fictícia de Recife.",
        "requisitos": ["oficinas"],
        "vetos": ["encerrada"],
        "consultas": {
            "q1": {
                "consulta": "escolas Recife",
                "regiao": "Recife",
                "fonte": "Diretório",
                "minutos": 5,
                "candidatos": len(rows),
                "data": today,
            }
        },
        "registros": list(rows),
    }


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.tech = self.root / "technical"
        self.tech.mkdir()

    def stage(self, data, name="lote"):
        self.f = self.tech / (name + ".json")
        self.f.write_text(json.dumps(data), encoding="utf8")
        self.token = run(self.f)
        return json.loads(
            self.f.with_suffix(".auditoria.json").read_text(encoding="utf8")
        )["contagens"]

    def pub(self):
        return Path(run(self.f, self.token))

    def test_schema(self):
        for k, m in [
            ("campaign", Campaign),
            ("prospect", Prospect),
            ("evidence", Evidence),
        ]:
            self.assertEqual(
                json.loads(
                    (
                        Path(__file__).parents[1] / "schemas" / (k + ".schema.json")
                    ).read_text(encoding="utf8")
                ),
                m.model_json_schema(),
            )

    def test_null_isolated(self):
        self.assertEqual(
            self.stage(campaign(dict(candidate(), fontes=None), candidate(), None)),
            {"QUALIFIED": 1, "REVIEW": 2},
        )

    def test_refusal_first(self):
        self.assertEqual(
            self.stage(campaign(candidate(), dict(candidate(), NaoContatar=True))),
            {"SUPPRESSED": 2},
        )
        self.pub()
        self.assertEqual(self.stage(campaign(candidate()), "new"), {"SUPPRESSED": 1})

    def test_sources(self):
        items = []
        for i in range(8):
            p = candidate(i)
            e = p["fontes"][1]
            if i == 0:
                e["url"] = "https://blog.escola0.test"
            if i == 1:
                e["editor"] = "Escola 1"
            if i == 2:
                e["data"] = "2001-01-01"
            if i == 3:
                e["fatos"]["Nome"] = "Outra"
            if i == 4:
                p["dados"]["Instagram"] = "https://fake.test/person"
            if i == 5:
                p["dados"]["Extra"] = "Sem fonte"
            if i == 6:
                p["fontes"] = []
            if i == 7:
                e["data"] = (date.today() + timedelta(days=1)).isoformat()
            items.append(p)
        self.assertEqual(self.stage(campaign(*items)), {"REVIEW": 8})

    def test_tracking(self):
        p = candidate(2)
        for d in (p["dados"], p["fontes"][0]["fatos"]):
            d["Website"] = "http://www.escola1.test/?utm_source=aa#x"
        self.assertEqual(
            self.stage(campaign(candidate(), p)), {"QUALIFIED": 1, "REVIEW": 1}
        )

    def test_branches(self):
        p = candidate(2)
        for d in (p["dados"], p["fontes"][0]["fatos"]):
            d.update(Website="https://escola1.test", Endereço="Rua B")
        p["filial_distinta"] = "Endereço e responsável confirmados"
        self.assertEqual(
            self.stage(dict(campaign(candidate(), p), unidade="filial")),
            {"QUALIFIED": 2},
        )

    def test_profile(self):
        for k, s in [
            ("Instagram", "https://instagram.com/reel"),
            ("YouTube", "https://youtube.com/watch?v=1"),
            ("Website", "http://localhost"),
            ("Facebook", "https://facebook.com/profile.php"),
            ("Instagram", "https://fake.test/maria"),
        ]:
            with self.assertRaises(ValueError):
                clean_url(s, k)
        self.assertEqual(
            clean_url("https://youtube.com/channel/ABC?si=x", "YouTube"),
            "https://youtube.com/channel/ABC",
        )

    def test_recheck(self):
        self.stage(campaign(candidate()))
        self.f.write_text(json.dumps(campaign(candidate(2))), encoding="utf8")
        with self.assertRaises(ValueError):
            self.pub()
        self.assertFalse((self.root / "output").exists())

    def test_xlsx(self):
        p = candidate()
        p["gancho"] = "=2+2"
        self.stage(campaign(p))
        path = self.pub()
        w = load_workbook(path / "prospects.xlsx")
        self.assertEqual(len(w.sheetnames), 8)
        self.assertEqual(w["Personalização"]["E2"].data_type, "s")
        self.assertEqual(w["Prospects"]["C2"].value, "A")
        w.close()
        with self.assertRaises(FileExistsError):
            self.pub()
        self.assertEqual(self.stage(campaign(candidate()), "second"), {"DUPLICATE": 1})
        self.assertIn("escola1.test", (self.tech / "second.plano.json").read_text())

    def test_elimination(self):
        self.assertEqual(
            self.stage(
                campaign(
                    dict(candidate(), criterios={"oficinas": True, "encerrada": True})
                )
            ),
            {"REJECTED": 1},
        )

    def test_resume(self):
        import storage

        calls = []

        def fail(*args):
            calls.append(1)
            if len(calls) == 53:
                raise RuntimeError()
            return original(*args)

        original = storage.evaluate
        data = campaign(*(candidate(i) for i in range(65)))
        with patch.object(storage, "evaluate", fail), self.assertRaises(RuntimeError):
            self.stage(data)
        with patch.object(storage, "evaluate", wraps=original) as spy:
            self.assertEqual(self.stage(data), {"QUALIFIED": 65})
            self.assertEqual(spy.call_count, 15)

    def test_integrity(self):
        self.stage(campaign(candidate()))
        with (
            patch("relatorio.verify", side_effect=ValueError("falha")),
            self.assertRaises(ValueError),
        ):
            self.pub()
        self.assertFalse((self.root / "output/lote").exists())
        self.pub()


class TestPlanning(unittest.TestCase):
    def test_pilot(self):
        from exportar import prepare

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "technical" / "briefing.json"
            path.parent.mkdir()
            data = {
                "pais": "BR",
                "regiao": "Nacional",
                "nicho": "ensino",
                "pesos_geo": {"demanda": 100},
                "indicadores": {
                    r: {
                        "data": today,
                        "fontes": ["https://fonte.test"],
                        "notas": {"demanda": n},
                    }
                    for r, n in [("A", 10), ("B", 95)]
                },
            }
            path.write_text(json.dumps(data))
            self.assertEqual(
                json.loads(prepare(path).read_text(encoding="utf8"))["piloto"][0][
                    "regiao"
                ],
                "B",
            )

    def test_labels(self):
        from avaliar import evaluate

        audit = {
            "linhas": [
                {"linha": 1, "estado": "QUALIFIED"},
                {"linha": 2, "estado": "REVIEW"},
            ]
        }
        labels = {
            "1": {"elegivel": True, "excluido": False, "identidade": True},
            "2": {"elegivel": True, "excluido": False},
        }
        result = evaluate(audit, labels)
        self.assertEqual((result["precisao"], result["cobertura"]), (1, 0.5))


class Additional(unittest.TestCase):
    def test_legacy(self):
        from openpyxl import Workbook

        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / "output" / "old" / "nested"
            path.mkdir(parents=True)
            wb = Workbook()
            wb.active.title = "Prospects"
            wb.active.append(["ID", "Instagram", "NaoContatar"])
            wb.active.append(
                ["old", "https://www.instagram.com/ESCOLA1/?utm_medium=a", True]
            )
            wb.save(path / "prospects.xlsx")
            f = Path(t) / "technical" / "new.json"
            f.parent.mkdir()
            f.write_text(json.dumps(campaign(candidate())))
            run(f)
            self.assertEqual(
                json.loads(f.with_suffix(".auditoria.json").read_text(encoding="utf8"))[
                    "contagens"
                ],
                {"SUPPRESSED": 1},
            )

    def test_sheets(self):
        from sheets import reconcile

        current = [["ID", "Nome"], ["1", "A"], ["2", "B"]]
        remote = [["Nome", "ID", "Notas"], ["A", "1", "preservar"]]
        self.assertEqual(reconcile(current, remote)["novos"], [["B", "2", None]])
        remote.append(["C", "2"])
        self.assertEqual(reconcile(current, remote)["conflitos"][0]["campos"], ["Nome"])
        remote[2][0] = "B"
        self.assertEqual(reconcile(current, remote)["confirmados"], ["1", "2"])
        with self.assertRaises(ValueError):
            reconcile(current, remote + [["A", "1"]])

    def test_example(self):
        doc = (Path(__file__).parents[1] / "exportacao.md").read_text(encoding="utf8")
        data = json.loads(doc[doc.index("    {\n") : doc.index("\n\nCada campo")])
        c = Campaign.model_validate({k: v for k, v in data.items() if k != "registros"})
        p = Prospect.model_validate(data["registros"][0])
        from modelos import qualify

        for e in p.fontes:
            e.data = date.today()
        self.assertEqual(qualify(p, c)["ID"], "ORG-001")


if __name__ == "__main__":
    unittest.main()
