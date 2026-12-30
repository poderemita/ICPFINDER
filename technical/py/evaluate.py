"""Compare results against an independently labeled sample."""

import json
import sys
from pathlib import Path


def evaluate(audit, labels):
    lines = {r["row_number"]: r for r in audit["rows"]}
    counts = {
        "correct_decisions": 0,
        "accepted": 0,
        "eligible_total": 0,
        "true_positives": 0,
        "correct_identities": 0,
        "violations": 0,
    }
    for key, label in labels.items():
        r = lines[int(key)]
        accepted = r["status"] == "QUALIFIED"
        if type(label["eligible"]) != bool or type(label["excluded"]) != bool:
            raise ValueError("Invalid label")
        expected = label["eligible"] and not label["excluded"]
        counts["correct_decisions"] += accepted == expected
        counts["eligible_total"] += expected
        if accepted:
            if type(label["identity"]) != bool:
                raise ValueError("Confirm the identity")
            counts["accepted"] += 1
            counts["true_positives"] += expected
            counts["correct_identities"] += label["identity"]
            counts["violations"] += label["excluded"]

    def rate(n, d):
        return round(n / d, 4) if d else None

    return dict(
        counts,
        sample_size=len(labels),
        precision=rate(counts["true_positives"], counts["accepted"]),
        recall=rate(counts["true_positives"], counts["eligible_total"]),
        identity=rate(counts["correct_identities"], counts["accepted"]),
    )


if __name__ == "__main__":
    print(
        json.dumps(
            evaluate(
                *(
                    json.loads(Path(p).read_text(encoding="utf-8-sig"))
                    for p in sys.argv[1:]
                )
            ),
            indent=2,
        )
    )
