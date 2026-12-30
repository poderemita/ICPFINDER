"""Compara resultados com amostra rotulada independentemente."""

import json
import sys
from pathlib import Path


def evaluate(audit, labels):
    lines = {r["linha"]: r for r in audit["linhas"]}
    counts = {
        "acertos": 0,
        "aceitos": 0,
        "elegiveis": 0,
        "corretos": 0,
        "identidades": 0,
        "violacoes": 0,
    }
    for key, label in labels.items():
        r = lines[int(key)]
        accepted = r["estado"] == "QUALIFIED"
        if type(label["elegivel"]) != bool or type(label["excluido"]) != bool:
            raise ValueError("Rótulo inválido")
        expected = label["elegivel"] and not label["excluido"]
        counts["acertos"] += accepted == expected
        counts["elegiveis"] += expected
        if accepted:
            if type(label["identidade"]) != bool:
                raise ValueError("Confirme a identidade")
            counts["aceitos"] += 1
            counts["corretos"] += expected
            counts["identidades"] += label["identidade"]
            counts["violacoes"] += label["excluido"]

    def rate(n, d):
        return round(n / d, 4) if d else None

    return dict(
        counts,
        amostra=len(labels),
        precisao=rate(counts["corretos"], counts["aceitos"]),
        cobertura=rate(counts["corretos"], counts["elegiveis"]),
        identidade=rate(counts["identidades"], counts["aceitos"]),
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
