"""ICPFINDER 2.0 data contracts."""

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
channels = ["Email", "Website", "Contact Form", *networks]
weights = {
    "segment": 20,
    "offer": 20,
    "need": 20,
    "timing": 10,
    "activity": 10,
    "geography": 10,
    "access": 10,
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
        raise ValueError("Invalid or nonpublic URL")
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
            raise ValueError("Invalid profile for " + field)
        h = domain
        if field in ("Instagram", "Facebook", "TikTok"):
            p = p.lower()
        if field == "Facebook" and p == "/profile.php":
            ident = dict(parse_qsl(q)).get("id", "")
            if not ident.isdigit():
                raise ValueError("Missing ID")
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
    type: Literal["primary", "independent", "supporting"]
    checked_on: date
    facts: dict[Text, Text] = Field(min_length=1)

    @model_validator(mode="after")
    def valid(self):
        self.url = clean_url(self.url)
        if self.checked_on > date.today():
            raise ValueError("Source date is in the future")
        return self


class Query(Base):
    query: Text
    region: Text
    source: Text
    minutes: float = Field(gt=0)
    candidates: Count
    rejections: dict[Text, Count] = {}
    checked_on: date

    @model_validator(mode="after")
    def valid(self):
        if (
            self.checked_on > date.today()
            or sum(self.rejections.values()) > self.candidates
        ):
            raise ValueError("Inconsistent query totals or date")
        return self


class Campaign(Base):
    version: Literal["2.0"]
    country: Text
    region: Text
    unit: Text
    objective: Text
    niche: Text
    analysis: Text
    requirements: list[Text] = Field(min_length=1)
    disqualifiers: list[Text]
    weights: dict[Text, Point] = Field(default_factory=lambda: weights.copy())
    max_age_days: StrictInt = Field(default=90, ge=1, le=365)
    queries: dict[Text, Query] = Field(min_length=1)
    exclusions: list[Text] = []
    corrections: list[Text] = []
    target: StrictInt = Field(gt=0)

    @model_validator(mode="after")
    def valid(self):
        if set(self.weights) != set(weights) or sum(self.weights.values()) != 100:
            raise ValueError("Invalid weights")
        if len(set(self.requirements + self.disqualifiers)) != len(
            self.requirements + self.disqualifiers
        ):
            raise ValueError("Duplicate criteria")
        return self


class Prospect(Base):
    ID: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,80}$")]
    query: Text
    details: dict[Text, Text]
    sources: list[Evidence] = Field(min_length=2)
    do_not_contact: StrictBool
    verified: StrictBool
    conflict: StrictBool
    criteria: dict[Text, StrictBool]
    scores: dict[Text, Point]
    reason: Text
    hypothesis: Text
    hook: Text
    hook_field: Text
    quality: Annotated[
        list[Annotated[StrictInt, Field(ge=0, le=2)]], Field(min_length=5, max_length=5)
    ]
    branch_evidence: Text | None = None


def qualify(p, c):
    d = p.details
    if (
        not {"Name", "Region", "Niche", "Experience", p.hook_field} <= d.keys()
        or not set(channels) & d.keys()
    ):
        raise ValueError("Missing details or contact channel")
    reserved = {
        "ID",
        "Tier",
        "Fit",
        "Identity",
        "Contact",
        "Opportunity",
        "Hook",
        "Hypothesis",
        "Reason",
        "Quality",
        "Query",
        "Verified on",
        "Source",
        "do_not_contact",
    }
    if set(map(norm, d)) & set(map(norm, reserved)) or len(set(map(norm, d))) != len(d):
        raise ValueError("Reserved or duplicate column")
    if p.query not in c.queries or set(p.scores) != set(weights):
        raise ValueError("Invalid query or scores")
    if not p.verified or p.conflict:
        raise ValueError("Fact check pending")
    if set(p.criteria) != set(c.requirements + c.disqualifiers):
        raise ValueError("Incomplete criteria")
    if not all(p.criteria[k] for k in c.requirements) or any(
        p.criteria[k] for k in c.disqualifiers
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
                raise ValueError("Invalid email address")
            d[f] = d[f].lower()
        else:
            d[f] = clean_url(d[f], f)
    covered = set()
    for e in p.sources:
        if (date.today() - e.checked_on).days > c.max_age_days:
            raise ValueError("Recheck an outdated source")
        for k, v in e.facts.items():
            if k in channels:
                v = v.lower() if k == "Email" else clean_url(v, k)
            if d.get(k) != v:
                raise ValueError("Conflicting evidence for " + k)
            covered.add(k)
    if set(d) != covered:
        raise ValueError("Missing field evidence")
    primary = [e for e in p.sources if e.type == "primary" and "Name" in e.facts]
    others = [e for e in p.sources if e.type == "independent" and "Name" in e.facts]
    if not any(
        domain(a.url) != domain(b.url) and norm(a.editor) != norm(b.editor)
        for a in primary
        for b in others
    ):
        raise ValueError("Identity lacks independent corroboration")
    if not contacts <= set().union(
        *(e.facts.keys() for e in p.sources if e.type == "primary")
    ):
        raise ValueError("Channel lacks a primary source")
    fit = round(sum(p.scores[k] * v for k, v in c.weights.items()) / 100, 2)
    opportunity = round((p.scores["need"] + p.scores["timing"]) / 2, 2)
    identity = 100 if any("Region" in e.facts for e in others) else 80
    contact = 100 if any(contacts & e.facts.keys() for e in others) else 75
    grade = (
        "A"
        if fit >= 80 and opportunity >= 60 and sum(p.quality) >= 8 and identity == 100
        else "B"
        if fit >= 60
        else "C"
    )
    return {
        "ID": p.ID,
        "Tier": grade,
        "Fit": fit,
        "Identity": identity,
        "Contact": contact,
        "Opportunity": opportunity,
        **d,
        "Reason": p.reason,
        "Hypothesis": p.hypothesis,
        "Hook": p.hook,
        "Quality": sum(p.quality),
        "Query": p.query,
        "Verified on": min(e.checked_on for e in p.sources).isoformat(),
    }
