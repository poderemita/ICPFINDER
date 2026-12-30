import json
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "py"))
from export_batch import run
from models import Campaign, Evidence, Prospect, clean_url, weights

today = date.today().isoformat()


def candidate(i=1):
    d = {
        "Name": f"School {i}",
        "Region": "Recife",
        "Niche": "Education",
        "Experience": "Hosting workshops since 2020",
        "Website": f"https://school{i}.test",
        "Email": f"hello@school{i}.test",
        "Instagram": f"https://instagram.com/school{i}",
    }
    return {
        "ID": f"ORG-{i}",
        "query": "q1",
        "details": d,
        "do_not_contact": False,
        "verified": True,
        "conflict": False,
        "criteria": {"workshops": True, "closed": False},
        "scores": {k: 90 for k in weights},
        "reason": "Ongoing workshops",
        "hypothesis": "May need supplies",
        "hook": "Hosting workshops since 2020",
        "hook_field": "Experience",
        "quality": [2] * 5,
        "sources": [
            {
                "url": d["Website"],
                "editor": d["Name"],
                "type": "primary",
                "checked_on": today,
                "facts": d.copy(),
            },
            {
                "url": f"https://directory.test/{i}",
                "editor": "Association",
                "type": "independent",
                "checked_on": today,
                "facts": {"Name": d["Name"], "Region": d["Region"]},
            },
        ],
    }


def campaign(*rows):
    return {
        "version": "2.0",
        "country": "Brazil",
        "region": "Recife",
        "unit": "company",
        "niche": "Education",
        "target": 10,
        "objective": "School partnerships",
        "analysis": "Synthetic sample from Recife.",
        "requirements": ["workshops"],
        "disqualifiers": ["closed"],
        "queries": {
            "q1": {
                "query": "schools Recife",
                "region": "Recife",
                "source": "Directory",
                "minutes": 5,
                "candidates": len(rows),
                "checked_on": today,
            }
        },
        "records": list(rows),
    }


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.tech = self.root / "technical"
        self.tech.mkdir()

    def stage(self, data, name="batch"):
        self.f = self.tech / (name + ".json")
        self.f.write_text(json.dumps(data), encoding="utf8")
        self.token = run(self.f)
        return json.loads(self.f.with_suffix(".audit.json").read_text(encoding="utf8"))[
            "counts"
        ]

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
            self.stage(campaign(dict(candidate(), sources=None), candidate(), None)),
            {"QUALIFIED": 1, "REVIEW": 2},
        )

    def test_refusal_first(self):
        self.assertEqual(
            self.stage(campaign(candidate(), dict(candidate(), do_not_contact=True))),
            {"SUPPRESSED": 2},
        )
        self.pub()
        self.assertEqual(self.stage(campaign(candidate()), "new"), {"SUPPRESSED": 1})

    def test_sources(self):
        items = []
        for i in range(8):
            p = candidate(i)
            e = p["sources"][1]
            if i == 0:
                e["url"] = "https://blog.school0.test"
            if i == 1:
                e["editor"] = "School 1"
            if i == 2:
                e["checked_on"] = "2001-01-01"
            if i == 3:
                e["facts"]["Name"] = "Other"
            if i == 4:
                p["details"]["Instagram"] = "https://fake.test/person"
            if i == 5:
                p["details"]["Extra"] = "No source"
            if i == 6:
                p["sources"] = []
            if i == 7:
                e["checked_on"] = (date.today() + timedelta(days=1)).isoformat()
            items.append(p)
        self.assertEqual(self.stage(campaign(*items)), {"REVIEW": 8})

    def test_tracking(self):
        p = candidate(2)
        for d in (p["details"], p["sources"][0]["facts"]):
            d["Website"] = "http://www.school1.test/?utm_source=aa#x"
        self.assertEqual(
            self.stage(campaign(candidate(), p)), {"QUALIFIED": 1, "REVIEW": 1}
        )

    def test_branches(self):
        p = candidate(2)
        for d in (p["details"], p["sources"][0]["facts"]):
            d.update(Website="https://school1.test", Address="Street B")
        p["branch_evidence"] = "Address and manager verified"
        self.assertEqual(
            self.stage(dict(campaign(candidate(), p), unit="branch")),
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
        p["hook"] = "=2+2"
        self.stage(campaign(p))
        path = self.pub()
        w = load_workbook(path / "prospects.xlsx")
        self.assertEqual(len(w.sheetnames), 8)
        self.assertEqual(w["Personalization"]["E2"].data_type, "s")
        self.assertEqual(w["Prospects"]["C2"].value, "A")
        w.close()
        with self.assertRaises(FileExistsError):
            self.pub()
        self.assertEqual(self.stage(campaign(candidate()), "second"), {"DUPLICATE": 1})
        self.assertIn("school1.test", (self.tech / "second.plan.json").read_text())

    def test_us_english_deliverables(self):
        p = candidate()
        p["details"]["Name"] = "São Paulo Studio"
        for source in p["sources"]:
            source["facts"]["Name"] = p["details"]["Name"]
        self.stage(campaign(p, dict(candidate(2), conflict=True)))
        path = self.pub()
        self.assertEqual(
            {f.name for f in path.iterdir()},
            {"prospects.xlsx", "decision.md", "manifest.json"},
        )
        wb = load_workbook(path / "prospects.xlsx")
        try:
            self.assertEqual(
                wb.sheetnames,
                [
                    "Dashboard",
                    "Prospects",
                    "Priority A",
                    "Personalization",
                    "Channels",
                    "Evidence",
                    "Geography",
                    "Quality",
                ],
            )
            self.assertEqual(wb["Prospects"]["B2"].value, "São Paulo Studio")
            self.assertEqual(wb["Quality"]["A2"].value, "Fact check pending")
            self.assertIn("Verified on", list(next(wb["Prospects"].values)))
        finally:
            wb.close()
        brief = (path / "decision.md").read_text(encoding="utf8")
        for term in [
            "Results by search query",
            "Priorities",
            "Business hypothesis",
            "São Paulo Studio",
        ]:
            self.assertIn(term, brief)
        self.assertIn(
            "Search performance history",
            (self.tech / "performance.md").read_text(encoding="utf8"),
        )
        self.assertTrue((self.tech / "batch.audit.json").is_file())

    def test_elimination(self):
        self.assertEqual(
            self.stage(
                campaign(
                    dict(candidate(), criteria={"workshops": True, "closed": True})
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
            patch("reporting.verify", side_effect=ValueError("failure")),
            self.assertRaises(ValueError),
        ):
            self.pub()
        self.assertFalse((self.root / "output/batch").exists())
        self.pub()


class TestPlanning(unittest.TestCase):
    def test_pilot(self):
        from export_batch import prepare

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "technical" / "briefing.json"
            path.parent.mkdir()
            data = {
                "country": "BR",
                "region": "Nationwide",
                "niche": "education",
                "geo_weights": {"demand": 100},
                "indicators": {
                    r: {
                        "checked_on": today,
                        "sources": ["https://source.test"],
                        "scores": {"demand": n},
                    }
                    for r, n in [("A", 10), ("B", 95)]
                },
            }
            path.write_text(json.dumps(data))
            self.assertEqual(
                json.loads(prepare(path).read_text(encoding="utf8"))["pilot"][0][
                    "region"
                ],
                "B",
            )

    def test_labels(self):
        from evaluate import evaluate

        audit = {
            "rows": [
                {"row_number": 1, "status": "QUALIFIED"},
                {"row_number": 2, "status": "REVIEW"},
            ]
        }
        labels = {
            "1": {"eligible": True, "excluded": False, "identity": True},
            "2": {"eligible": True, "excluded": False},
        }
        result = evaluate(audit, labels)
        self.assertEqual((result["precision"], result["recall"]), (1, 0.5))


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
                ["old", "https://www.instagram.com/SCHOOL1/?utm_medium=a", True]
            )
            wb.save(path / "prospects.xlsx")
            f = Path(t) / "technical" / "new.json"
            f.parent.mkdir()
            f.write_text(json.dumps(campaign(candidate())))
            run(f)
            self.assertEqual(
                json.loads(f.with_suffix(".audit.json").read_text(encoding="utf8"))[
                    "counts"
                ],
                {"SUPPRESSED": 1},
            )

    def test_sheets(self):
        from sheets import reconcile

        current = [["ID", "Name"], ["1", "A"], ["2", "B"]]
        remote = [["Name", "ID", "Notes"], ["A", "1", "preserve"]]
        self.assertEqual(reconcile(current, remote)["new"], [["B", "2", None]])
        remote.append(["C", "2"])
        self.assertEqual(reconcile(current, remote)["conflicts"][0]["fields"], ["Name"])
        remote[2][0] = "B"
        self.assertEqual(reconcile(current, remote)["confirmed"], ["1", "2"])
        with self.assertRaises(ValueError):
            reconcile(current, remote + [["A", "1"]])

    def test_example(self):
        doc = (Path(__file__).parents[1] / "export.md").read_text(encoding="utf8")
        data = json.loads(doc[doc.index("    {\n") : doc.index("\n\nEach field")])
        c = Campaign.model_validate({k: v for k, v in data.items() if k != "records"})
        p = Prospect.model_validate(data["records"][0])
        from models import qualify

        for e in p.sources:
            e.checked_on = date.today()
        self.assertEqual(qualify(p, c)["ID"], "ORG-001")


if __name__ == "__main__":
    unittest.main()
