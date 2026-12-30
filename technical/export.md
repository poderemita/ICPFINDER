# Campaign operations

Use Python 3.10+ with Pydantic 2.10+ (2.x) and openpyxl 3.1+. Run commands from the campaign folder. Replace <skill> with the installed skill path. See schemas/ for the JSON contracts generated from py/models.py. Preserve historical workbooks. Reverify legacy data without field-level evidence. Existing Portuguese Excel identity and opt-out headers are recognized on import. Prepare new inputs using the English keys below, including when resuming an older JSON workflow. Preserve original identifiers and existing exclusions. Never overwrite historical files.

## Plan

Create technical/briefing.json with country, region, and niche. For geographic scoring, include geo_weights and indicators. Synthetic example:

    {"country":"Brazil","region":"Nationwide","niche":"Education","geo_weights":{"demand":100},"indicators":{"Recife":{"checked_on":"2026-01-01","sources":["https://data.test"],"scores":{"demand":70}}}}

Run python -B "<skill>/technical/py/export_batch.py" technical/briefing.json --plan. Read briefing.plan.json. Use relevant past terms, sources, and sample sizes to prioritize searches. Cached URLs indicate recent checks, not continuing factual accuracy. The script recursively indexes prospects.xlsx files with a Prospects worksheet and ID header. Reconcile other files, aliases, and opt-outs before research. Resolve unreadable history before claiming no duplicates.

## Prepare a batch

Save technical/L.json with a unique name using letters, digits, hyphens, or underscores. Keep one active batch per campaign. Set verified only after checking facts. Replace all fictional values, sources, and dates below with observations. Use UTF-8 and single-line strings of up to 2,000 characters. Write all narrative values and custom field labels in US English before running the exporter.

    {
      "version":"2.0","country":"Brazil","region":"Recife","unit":"company",
      "objective":"School partnerships","niche":"Education","target":1,
      "analysis":"Regional comparison, sources, dates, samples, limitations, and recommendation.",
      "requirements":["workshops"],"disqualifiers":["closed"],"max_age_days":90,
      "exclusions":[],"corrections":[],
      "queries":{"q1":{"query":"schools Recife","region":"Recife","source":"Association","minutes":5,"candidates":1,"rejections":{},"checked_on":"2026-01-01"}},
      "records":[{
        "ID":"ORG-001","query":"q1","do_not_contact":false,"verified":true,"conflict":false,
        "criteria":{"workshops":true,"closed":false},
        "details":{"Name":"Example School","Region":"Recife","Niche":"Education","Experience":"Hosting workshops since 2020","Website":"https://school.test"},
        "sources":[
          {"type":"primary","editor":"Example School","checked_on":"2026-01-01","url":"https://school.test/team","facts":{"Name":"Example School","Region":"Recife","Niche":"Education","Experience":"Hosting workshops since 2020","Website":"https://school.test"}},
          {"type":"independent","editor":"Association","checked_on":"2026-01-01","url":"https://association.test/profile","facts":{"Name":"Example School","Region":"Recife"}}
        ],
        "scores":{"segment":100,"offer":75,"need":50,"timing":75,"activity":100,"geography":100,"access":75},
        "reason":"Hosts workshops","hypothesis":"May need supplies",
        "hook":"The school started hosting workshops in 2020.","hook_field":"Experience","quality":[2,2,1,2,2]
      }]
    }

Each field in details needs a matching value in facts. Include Name, Region, Niche, Experience, and at least one channel among Email, Website, Contact Form, Instagram, YouTube, LinkedIn, TikTok, Facebook, and Maps. Omit uncertain optional fields. Record score rationales in technical/criteria.md. Use exclusions for IDs, email addresses, or URLs. Setting do_not_contact to true persists an opt-out even during review. Use it only for confirmed restrictions. Never remove one automatically. Use corrections for short approved lessons. Set max_age_days from 1 to 365.

## Review and publish

1. Run python -B "<skill>/technical/py/export_batch.py" technical/L.json. Save the review hash. Check L.audit.json and record unresolved issues in technical/pending.md. Correct and repeat as needed. The hash identifies the reviewed inputs without authenticating facts.
2. After review, run python -B "<skill>/technical/py/export_batch.py" technical/L.json --publish HASH with the latest hash. Run these commands yourself. The script writes and reopens the workbook in temporary storage. After verification it publishes prospects.xlsx, decision.md, and manifest.json under output/L/. Prospects is the primary worksheet. Derived tabs are snapshots.
3. If interrupted, rerun the same command. SQLite checkpoints occur every 50 records. Changes in inputs, history, exclusions, or date invalidate review. Never edit the database manually or run concurrent writers. If already published, verify the manifest before retrying. Never overwrite batches. Keep technical/database/icpfinder.sqlite3, raw data, and internal records private.
