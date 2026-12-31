<p align="center">
  <img src="assets/ICPFINDER.png" alt="ICPFINDER" width="480">
</p>

# ICPFINDER

**An OpenAI Codex skill for finding, verifying, and prioritizing prospects.** Describe your ideal customer profile (ICP), target market, and offer. ICPFINDER searches public sources and delivers an Excel workbook and a decision brief in US English.

## Why use it?

A list of names leaves three questions open. Who fits your offer? What evidence supports that choice? What could you mention in a first conversation?

ICPFINDER links each fact to its source, separates observations from sales hypotheses, and suggests a conversation starter. Local campaign history helps flag duplicates and honor do-not-contact requests.

## Who it's for

| Team | How to use ICPFINDER |
| --- | --- |
| Marketing and growth | Compare regions and identify promising audience segments. |
| Sales, SDRs, and BDRs | Prioritize accounts, verify business contact channels, and personalize outreach. |
| Agencies and consultants | Research prospects for each client's niche and offer. |
| Partnerships and influencer marketing | Find creators, experts, and organizations aligned with your brand. |
| Founders and expansion teams | Explore new markets and test assumptions about potential customers. |

## Get started

Clone the repository into your Codex skills directory. Install the dependencies in the Python 3.10+ environment that Codex will use.

```sh
git clone https://github.com/poderemita/ICPFINDER.git "$HOME/.agents/skills/icpfinder"
python -m pip install "pydantic>=2.10,<3" "openpyxl>=3.1,<4"
```

Open your campaign project in a new Codex conversation and try this prompt.

> Use $icpfinder to find 10 yoga studios in Brazil that might be a good fit for a partnership. Compare regions, prioritize studios that recently hosted retreats, and cite public evidence for each recommendation.

## What you get

- **Excel workbook** with eight worksheets covering priorities, contact channels, personalization, evidence, and regional performance.
- **Decision brief** with key findings, limitations, and recommended prospects.
- **Google Sheets** when requested and connected.

Research can use local languages. Reports use US English and preserve original names, handles, addresses, and links. Scores help prioritize research and cannot establish purchase intent or guarantee email delivery. Results depend on source and tool availability. The skill requires explicit permission before sending messages.

[Workflow](SKILL.md) · [Qualification criteria](references/qualification.md) · [Local setup and export](technical/export.md) · [Quality checks](references/audit.md)

## Optional prospect lookup

The TEMPLATEMAILS lookup script reads ICPFINDER from `~/.codex/skills/icpfinder/`. If you use that integration, choose this location for ICPFINDER instead of the standalone ICPFINDER path. Keep only one installation of each skill. For any other location, pass the verified prospect details manually.

## Technical reference

| Component | Details |
| --- | --- |
| Skill version | 2.0 |
| Codex entry point | [Instructions](SKILL.md) |
| Supporting material | [Task guides](references/) |
| Runtime and integrations | Python 3.10+, Pydantic, and openpyxl support structured records and Excel output. Web research needs source access. Google Sheets requires a connected account. |

**Installation check.** Open a new Codex session and invoke `$icpfinder`. The installed folder should contain `SKILL.md` directly. Keep its supporting directories together and store project files separately.

**Verification.** Start with a small region. Trace each accepted prospect to its source and check duplicates before export.

## Updates and support

Review the [change history](https://github.com/poderemita/ICPFINDER/commits/main/) for fixes and enhancements. Record the commit ID when reproducing a result. To update, replace the complete skill folder from a single revision and repeat the verification step.

For help, [open an issue](https://github.com/poderemita/ICPFINDER/issues) with the version, operating system, steps to reproduce, and expected and actual results. Remove credentials and private project data.
