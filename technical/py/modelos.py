"""Contratos ICPFINDER 2.0."""

import re
import unicodedata
from datetime import date
from typing import Annotated, Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictInt,
    StringConstraints,
    model_validator,
)

Text = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=2000,
        pattern=r"^[^\x00-\x1f\x7f]+$",
    ),
]
Point = Annotated[StrictInt, Field(ge=0, le=100)]
Count = Annotated[StrictInt, Field(ge=0)]
networks = {
    "Instagram": ("instagram.com", r"/[\w.]{1,30}"),
    "YouTube": ("youtube.com", r"/(?:@[^/]+|(?:channel|user|c)/[^/]+)"),
    "LinkedIn": ("linkedin.com", r"/(?:in|company|school)/[^/]+"),
    "TikTok": ("tiktok.com", r"/@[\w.]+"),
    "Facebook": ("facebook.com", r"/[\w.-]+"),
    "Maps": ("google.com", r"/maps/place/.+"),
}
channels = ["Email", "Website", "Formulário", *networks]
weights = {
    "segmento": 20,
    "oferta": 20,
    "necessidade": 20,
    "momento": 10,
    "atividade": 10,
    "geografia": 10,
    "acesso": 10,
}


def norm(s):
    return " ".join(
        "".join(
            c
            for c in unicodedata.normalize("NFKD", s.casefold())
            if not unicodedata.combining(c)
        ).split()
    )


def clean_url(s, field=""):
    u = urlsplit(s)
    h = (u.hostname or "").encode("idna").decode().lower().removeprefix("www.")
    if (
        u.scheme not in ("https", "http")
        or u.username is not None
        or u.port is not None
        or re.search(r'[\s\\<>"\x60]', s)
        or not re.fullmatch(r"(?:[a-z0-9][a-z0-9-]*\.)+[a-z]{2,63}", h)
        or h.endswith((".local", ".internal", ".localhost"))
    ):
        raise ValueError("URL não pública ou malformada")
    p = u.path.rstrip("/")
    q = urlencode(
        [
            (k, v)
            for k, v in parse_qsl(u.query, keep_blank_values=True)
            if not k.lower().startswith("utm_")
            and k.lower() not in ("gclid", "fbclid", "igsh", "si", "msclkid")
        ]
    )
    if field in networks:
        domain, pattern = networks[field]
        if (
            h not in (domain, "m." + domain)
            or not re.fullmatch(pattern, p)
            or p.lower()
            in (
                "/p",
                "/reel",
                "/reels",
                "/stories",
                "/share",
                "/watch",
                "/explore",
                "/groups",
                "/login",
                "/accounts",
                "/events",
            )
        ):
            raise ValueError("Perfil inválido em " + field)
        h = domain
        if field in ("Instagram", "Facebook", "TikTok"):
            p = p.lower()
        if field == "Facebook" and p == "/profile.php":
            ident = dict(parse_qsl(q)).get("id", "")
            if not ident.isdigit():
                raise ValueError("ID ausente")
            q = "id=" + ident
        elif field != "Maps":
            q = ""
    return urlunsplit(("https" if field in networks else u.scheme, h, p, q, ""))


def domain(s):
    labels = urlsplit(clean_url(s)).hostname.split(".")
    return ".".join(
        labels[-3:]
        if len(labels[-1]) == 2
        and labels[-2] in ("com", "co", "net", "org", "gov", "edu", "ac")
        else labels[-2:]
    )


class Base(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Evidence(Base):
    url: Text
    editor: Text
    tipo: Literal["primária", "independente", "apoio"]
    data: date
    fatos: dict[Text, Text] = Field(min_length=1)

    @model_validator(mode="after")
    def valid(self):
        self.url = clean_url(self.url)
        if self.data > date.today():
            raise ValueError("Fonte futura")
        return self


class Query(Base):
    consulta: Text
    regiao: Text
    fonte: Text
    minutos: float = Field(gt=0)
    candidatos: Count
    rejeicoes: dict[Text, Count] = {}
    data: date

    @model_validator(mode="after")
    def valid(self):
        if self.data > date.today() or sum(self.rejeicoes.values()) > self.candidatos:
            raise ValueError("Consulta inconsistente")
        return self


class Campaign(Base):
    versao: Literal["2.0"]
    pais: Text
    regiao: Text
    unidade: Text
    objetivo: Text
    nicho: Text
    analise: Text
    requisitos: list[Text] = Field(min_length=1)
    vetos: list[Text]
    pesos: dict[Text, Point] = weights
    validade: StrictInt = Field(default=90, ge=1, le=365)
    consultas: dict[Text, Query] = Field(min_length=1)
    exclusoes: list[Text] = []
    correcoes: list[Text] = []
    meta: StrictInt = Field(gt=0)

    @model_validator(mode="after")
    def valid(self):
        if set(self.pesos) != set(weights) or sum(self.pesos.values()) != 100:
            raise ValueError("Pesos inválidos")
        if len(set(self.requisitos + self.vetos)) != len(self.requisitos + self.vetos):
            raise ValueError("Critérios repetidos")
        return self


class Prospect(Base):
    ID: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,80}$")]
    consulta: Text
    dados: dict[Text, Text]
    fontes: list[Evidence] = Field(min_length=2)
    NaoContatar: StrictBool
    Validado: StrictBool
    conflito: StrictBool
    criterios: dict[Text, StrictBool]
    notas: dict[Text, Point]
    motivo: Text
    hipotese: Text
    gancho: Text
    base_gancho: Text
    qualidade: Annotated[
        list[Annotated[StrictInt, Field(ge=0, le=2)]], Field(min_length=5, max_length=5)
    ]
    filial_distinta: Text | None = None


def qualify(p, c):
    d = p.dados
    if (
        not {"Nome", "Região", "Nicho", "Experiência", p.base_gancho} <= d.keys()
        or not set(channels) & d.keys()
    ):
        raise ValueError("Dados ou canal ausentes")
    reserved = {
        "ID",
        "Classe",
        "Fit",
        "Identidade",
        "Contato",
        "Oportunidade",
        "Gancho",
        "Hipótese",
        "Motivo",
        "Qualidade",
        "Consulta",
        "Verificado em",
        "Fonte",
        "NaoContatar",
    }
    if set(map(norm, d)) & set(map(norm, reserved)) or len(set(map(norm, d))) != len(d):
        raise ValueError("Coluna reservada ou duplicada")
    if p.consulta not in c.consultas or set(p.notas) != set(weights):
        raise ValueError("Consulta ou notas inválidas")
    if not p.Validado or p.conflito:
        raise ValueError("Revisão factual pendente")
    if set(p.criterios) != set(c.requisitos + c.vetos):
        raise ValueError("Critérios incompletos")
    if not all(p.criterios[k] for k in c.requisitos) or any(
        p.criterios[k] for k in c.vetos
    ):
        return None
    contacts = set(channels) & d.keys()
    for f in contacts:
        if f == "Email":
            if (
                not re.fullmatch(r"[\w.+%-]+@(?:[a-zA-Z0-9-]+\.)+[A-Za-z]{2,63}", d[f])
                or ".." in d[f]
                or d[f].startswith(".")
                or ".@" in d[f]
            ):
                raise ValueError("E-mail inválido")
            d[f] = d[f].lower()
        else:
            d[f] = clean_url(d[f], f)
    covered = set()
    for e in p.fontes:
        if (date.today() - e.data).days > c.validade:
            raise ValueError("Revalidar fonte vencida")
        for k, v in e.fatos.items():
            if k in channels:
                v = v.lower() if k == "Email" else clean_url(v, k)
            if d.get(k) != v:
                raise ValueError("Evidência divergente em " + k)
            covered.add(k)
    if set(d) != covered:
        raise ValueError("Campo sem evidência")
    primary = [e for e in p.fontes if e.tipo == "primária" and "Nome" in e.fatos]
    others = [e for e in p.fontes if e.tipo == "independente" and "Nome" in e.fatos]
    if not any(
        domain(a.url) != domain(b.url) and norm(a.editor) != norm(b.editor)
        for a in primary
        for b in others
    ):
        raise ValueError("Identidade sem corroboração independente")
    if not contacts <= set().union(
        *(e.fatos.keys() for e in p.fontes if e.tipo == "primária")
    ):
        raise ValueError("Canal sem fonte primária")
    fit = round(sum(p.notas[k] * v for k, v in c.pesos.items()) / 100, 2)
    opportunity = round((p.notas["necessidade"] + p.notas["momento"]) / 2, 2)
    identity = 100 if any("Região" in e.fatos for e in others) else 80
    contact = 100 if any(contacts & e.fatos.keys() for e in others) else 75
    grade = (
        "A"
        if fit >= 80 and opportunity >= 60 and sum(p.qualidade) >= 8 and identity == 100
        else "B"
        if fit >= 60
        else "C"
    )
    return {
        "ID": p.ID,
        "Classe": grade,
        "Fit": fit,
        "Identidade": identity,
        "Contato": contact,
        "Oportunidade": opportunity,
        **d,
        "Motivo": p.motivo,
        "Hipótese": p.hipotese,
        "Gancho": p.gancho,
        "Qualidade": sum(p.qualidade),
        "Consulta": p.consulta,
        "Verificado em": min(e.data for e in p.fontes).isoformat(),
    }
