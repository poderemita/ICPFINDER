# Prospect research and geographic targeting

## Plan the search

Use the local plan for starting queries, prior results, and cached URLs. Compare terms only across similar goals, dates, languages, and counting units. Start with local spellings and synonyms. Stay within fixed boundaries. For nationwide coverage, distribute samples across regions and disclose gaps. When enriching a list, start with known URLs and IDs.

For geographic prioritization, look for dated measures of market density, demand, infrastructure, and events. Examples include schools and enrollment for education, gyms and competitions for fitness, and trade groups and companies for B2B markets. Record the source, year, value, denominator, coverage, and limitations in technical/geography.md. Use consistent units. For example, compare establishments per 100,000 residents and scale values to 0–100 using the regional minimum and maximum. Reverse negative indicators. Drop constants and explicitly redistribute weights. Never treat missing values as zero. Use qualitative comparisons if data is incompatible. Starting weights can be 40 for concentration, 35 for demand, and 25 for infrastructure. Explain adjustments and supply indicators in the planning brief.

Test promising areas and a control area using comparable queries and sample sizes. Compare unique eligible prospects per candidate and per hour. Keep exploring alternatives when samples are small. Report uncertainty and explain how findings changed the initial hypothesis. Sample approval rates do not establish purchase intent.

## Search channels

- Google Search — site:instagram.com "niche" "city" -inurl:reel -inurl:stories
- YouTube — site:youtube.com/@ "specialty" "region"
- Official websites — "name" "city" ("contact" OR "partnerships") -site:instagram.com
- Google Maps — check categories by neighborhood, address, recent activity, and website. Distinguish headquarters, branches, and service areas.
- Use associations, conferences, interviews, local news, and professional directories to corroborate claims.

Combine available sources. If blocked, use other legitimate public sources and respect access controls. Identify the services actually used. Generic web results do not establish that Google Search or Maps was consulted directly. A blocked page does not prove inactivity.

## Track progress

Log query ID, exact term, region, source, date, observed duration, candidate count, and initial rejection reasons in technical/queries.csv. Escape spreadsheet formulas. Attribute each candidate to the first discovery query. Track repeat discoveries separately. Apply exclusions before enrichment. Save working JSON incrementally. Record the last cursor, next action, and state per ID in technical/progress.json. Use discovered, identified, enriched, verified, or pending. Never save session cookies or tokens.

Stop at the target or after two varied rounds produce no new approvals. Distinguish exhausted searches from outages. Retry transient errors once after the source's requested delay. Then switch sources, record the gap, and continue. Report shortfalls without lowering standards.
