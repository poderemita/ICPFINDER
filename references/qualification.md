# Identity, evidence, and scoring

Define the unit, requirements, disqualifiers, and desirable signals for the offer. Each requirement needs observable evidence. Document the rubric before sampling and justify each score by ID in technical/criteria.md. Flag conflicts for review when essential evidence is missing. Unknown does not mean absent.

## Verify identity

1. Compare spellings, professional names, brands, addresses, cities, domains, accounts, and reciprocal links. Never merge people solely because they share a name. Map companies, branches, professionals, and channels in technical/identities.json as needed. Preserve imported IDs. For new IDs, prefix a UUID with ORG-, LOC-, PER-, or CHN-. Never use row numbers as permanent IDs.
2. Open at least one primary source and one independent source for each identity. Verify authorship. A person's own social profiles, subdomains, syndicated articles, and copies of a press release do not establish independence. Use unattributed directories only for discovery. Domain and publisher checks are heuristics, especially on shared platforms and country-specific domains.
3. Record the final URL, publisher, access date, and normalized value for each fact. Confirm the name, location, ownership, and each contact channel. Only accept publicly listed business emails. Never infer addresses or promise deliverability. Check forms without submitting. Use canonical profile links instead of posts, videos, or redirects. Preserve case-sensitive IDs. Use expanded public Google Maps place URLs.
4. Check opt-outs, similar names, and shared domains. Review collisions. Use branch_evidence only when an address, manager, or relationship confirms a distinct branch. Document that decision. Include IDs and all known channels in exclusions. Hold uncertain cases. Record corrections in technical/changes.md with the existing ID, field, previous and new values, date, and sources. Update a separate consolidated copy without counting corrections as new prospects.

## Score prospects

Use 0, 25, 50, 75, or 100 for absent, weak, partial, strong, or direct evidence of fit. Explain intermediate scores. Missing optional data does not prove need. Default weights for segment, offer, need, timing, activity, geography, and access are 20/20/20/10/10/10/10. Adjust before each batch and keep the sum at 100. Restrictions and disqualifiers take precedence.

- Fit is the weighted average. Opportunity averages need and timing.
- Identity scores 80 for a corroborated name and 100 when the region is also corroborated. Contact scores 75 for primary channels and 100 when at least one has independent corroboration. These are coverage indicators, not probabilities.
- Tier A requires Fit ≥80, Opportunity ≥60, Identity 100, and hook quality ≥8. Tier B requires Fit ≥60 outside A. Other eligible prospects are Tier C.

## Personalize outreach

Distinguish reported experience from the earliest observed activity. Do not extrapolate career length. Add relevant professional fields such as Specialty, Project, Event, Products, Role, and Community. Cite every extra field.

Separate evidence, scoring rationale, business hypothesis, and conversation starter. Ground the hook in a specific verified field (hook_field). Rate specificity, verifiability, timeliness, relevance, and natural phrasing in that order from 0 to 2. Revise any zero-rated dimension. An unsuccessful search for a store cannot establish that none exists. Never attribute an inference to the prospect.
