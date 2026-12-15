# First Customer Finder

[![Offline tests on main](https://github.com/Kappaemme-git/codex-first-customer-finder-skill/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/Kappaemme-git/codex-first-customer-finder-skill/actions/workflows/test.yml) · [Commit history](https://github.com/Kappaemme-git/codex-first-customer-finder-skill/commits/main/) · [MIT license](LICENSE)

A [Codex skill](first-customer-finder/SKILL.md) for founders looking for their first customers. Share a product URL, repository or short description. Codex looks for people who have publicly described a problem your product could solve. Each match includes the source, its publication date when available, what to verify and a draft you can edit. **You decide whether to reach out. The skill never sends messages.**

[Try the offline demo](#run-the-fictional-demo) · [Install the skill](#install-or-update) · [Read a sample report](examples/report.md) · [Contribute](#contributing)

## Recent development

**December 15, 2026 · Available on [`main`](https://github.com/Kappaemme-git/codex-first-customer-finder-skill/tree/main)**

- [Interactive report redesign](https://github.com/Kappaemme-git/codex-first-customer-finder-skill/commit/59c82ba0732cb38574ab5177b9a6e53a3aa7eb5a) — Jump between prospects with a searchable index. Expand research notes, inspect the evidence and print the visible profiles with their interview guides. The illustrated report works offline on desktop and mobile.
- [Shortlist comparisons and local reviews](https://github.com/Kappaemme-git/codex-first-customer-finder-skill/commit/850a85789256e6b87b099dde801139f44548afee) — Filter by score, stage and verified contact route. Compare saved searches, tag promising matches, set review dates and group recorded replies by source type.
- [Publication dates and automated checks](https://github.com/Kappaemme-git/codex-first-customer-finder-skill/commit/192c5c35f2e250aa29d5f596121e5932a16bb8ea) — A 30-day search excludes older and undated signals. GitHub Actions also installs the packaged skill and checks that it reproduces the example report.

These changes build on the [September 19 workflow update](https://github.com/Kappaemme-git/codex-first-customer-finder-skill/commit/d3f6964bd989745ac183edbd545c588a68451146), which added product history, feedback and exports in Markdown and CSV. See [how community feedback shaped the outreach drafts](#community-input).

## Inside the interactive report

[![Interactive demo with a searchable prospect list and a source-backed profile](examples/interactive-report.png)](#run-the-fictional-demo)

```text
Use $first-customer-finder to find up to 5 independent gyms that asked
about automating failed payment reminders in the last 30 days.
My product schedules reminders for gym owners. Include only matches
with a verified public contact route. Show the sources and flag any
billing integrations I should check before offering a demo.
```

The [fictional demo](examples/demo.json) shows why three plausible matches become one when you ask for a recent request and a verified public contact route.

| Signal | Age on the report date | Decision |
| --- | ---: | --- |
| Northside asks for a reminder tool | 2 days | Include and check billing compatibility |
| Harbor describes a weekly spreadsheet workaround | 42 days | Outside the requested window |
| Pulse describes manual follow-ups | Unknown | Cannot establish when the problem occurred |

An inspected source establishes what someone said. Purchase intent and permission to contact them still need separate consideration.

## What you can do

| Ask Codex | What happens |
| --- | --- |
| “Find five teams switching from X. Require a verified route and a score of at least 75.” | Check switching intent and migration constraints, then apply both filters before taking the top five. |
| “Show the newest requests first, with at most two per website.” | Rank by publication date and cap the number of matches per source hostname. |
| “Find local studios in Milan and prepare interview questions.” | Verify locations separately from demand and tailor questions to each workflow. |
| “Give me an interactive report.” | Search cards, filter by stage or route, expand the evidence and copy a draft offline. |
| “Compare this shortlist with last week's.” | See additions, absences and changes to score, stage, source, signal date or contact route. |
| “Tag P2 as pilot and review it on January 15, 2027.” | Save a local review date and tag. Ask for due reviews whenever you need them. |
| “Which sources have prospects who replied?” | Group user-recorded outcomes by primary source type. |

## Install or update

**To try all features in this README**, install from a GitHub checkout with Node.js. The installer preserves a previous installation in a sibling `skill-backups` folder.

```bash
git clone https://github.com/Kappaemme-git/codex-first-customer-finder-skill.git
cd codex-first-customer-finder-skill
node scripts/install.js
```

**For the latest npm release**, run the following command.

```bash
npx --yes codex-first-customer-finder-skill@latest
```

Both installers use `$CODEX_HOME/skills/first-customer-finder` or `~/.codex/skills/first-customer-finder`. Restart Codex after an update. The npm command installs the published release, which can lag behind the changes on `main`.

Custom directory:

```bash
npx --yes codex-first-customer-finder-skill@latest --skills-dir /path/to/skills
```

**Requirements:** Node.js for the installer, Python 3.9+ for the local helpers, and a Codex environment with web search or browser access for live research. No third-party Python dependencies, data-broker subscription, or skill-specific API key is required. Codex usage and external platform access remain subject to your own account and tools.

## Try it

Start with a product:

```text
Use $first-customer-finder to find 5 potential customers for [PRODUCT URL].
```

Then refine the results:

```text
P1 and P3 fit. Focus on owner-led small businesses, avoid enterprise teams, and find 5 more.
```

Record a real outcome:

```text
I contacted P1. Remember that and exclude it from the next search.
```

Ranks such as P1 belong to the report you are discussing. The saved history uses stable IDs, so ranks cannot silently point to a different prospect in another report.

Other useful requests:

```text
Use $first-customer-finder in design-partners mode for [PRODUCT URL].
```

```text
Use $first-customer-finder to find developers publicly asking for an alternative to [TOOL], for my product [URL].
```

```text
Refresh the existing shortlist, recheck the sources, and include the HTML report.
```

## How a search works

1. **Understand the product.** Identify the outcome, buyer, use case, geography, alternatives, and disqualifiers. Ask a concise question only when a material ambiguity remains.
2. **Read the current project history.** Apply explicit preferences and avoid excluded candidates. A different product gets a separate history.
3. **Research public signals.** Discover and open original sources: requests for tools, manual workarounds, unresolved pain, switching intent, and relevant business events.
4. **Qualify and challenge.** Attribute the evidence correctly, check for resolved problems or poor fit, calculate the score, and consolidate duplicate entities.
5. **Make the next step concrete.** Identify the relevant function, verify a suitable official/public route when possible, and draft a short message with an actionable CTA.
6. **Deliver and refine.** Save a Markdown report, CSV, and local history. On request, use your feedback for the next search or refresh.

Search may use accessible public X posts, GitHub issues, forums, product reviews, company pages, and search engines. It does not promise access to every platform, bypass login walls, or qualify candidates from snippets alone. Blocked sources are reported as coverage gaps.

## What you receive

| Output | Purpose |
| --- | --- |
| `report.md` | Native Codex report with ranked candidates, source links/dates, roles, contact routes, drafts, and cautions |
| `prospects.csv` | Spreadsheet-safe snapshot of the included shortlist and its next steps |
| `report.html` (optional) | Standalone interactive report with search, filters, evidence and draft copying |
| `shortlist.json` (with history) | Compact comparison file with stable IDs, scores, stages, dates and link fingerprints |
| `state.json` | Product-scoped history, explicit preferences, tags, review dates, feedback and outcomes |
| `analysis.json` | The run's structured evidence, retained in the workspace unless using an ephemeral workflow |

Example workspace layout:

```text
outputs/first-customer-finder/my-product/
├── state.json
├── run-01/
│   ├── analysis.json
│   ├── shortlist.json
│   ├── report.md
│   └── prospects.csv
└── run-02/
    ├── analysis.json
    ├── shortlist.json
    ├── report.md
    └── prospects.csv
```

History is kept in the chosen workspace, not uploaded, synced, or stored inside the installed skill. Ask for a run without saved history to omit it. Existing report files remain independent snapshots. Keep the research folder out of version control; remove that exact product folder yourself when you no longer want the stored data.

CSV edits are not automatically imported. Tell Codex which outcomes to record.

## Feedback and repeat searches

- **Keep / maybe / reject:** save your assessment and reason for a specific prospect.
- **Prefer / avoid:** save explicit general criteria. Rejecting one company does not automatically reject its entire industry.
- **Find more:** exclude all previously seen entities, as well as rejected or already-contacted records.
- **Refresh:** revisit eligible existing prospects and inspect their current evidence. Preserve feedback and contact status.
- **Contact outcomes:** `new`, `contacted`, `replied`, `not_interested`, or `customer`; entered only from your report, never inferred from a generated draft.

Ask for a review queue by date, tag, status or feedback. The [history commands](first-customer-finder/references/feedback-and-history.md#local-review-and-segmentation) also summarize current outcomes by source. Review dates are local records. The skill starts no background monitoring or automatic follow-up.

Compare two saved runs directly with `python3 first-customer-finder/scripts/shortlist_snapshot.py OLD/shortlist.json NEW/shortlist.json`. Changes describe the selected rows. A prospect can disappear because of a filter. The comparison cannot detect edits to text at the same link. Keep these files private and recheck sources before acting.

## Qualification

| Dimension | Weight |
| --- | ---: |
| Pain strength | 25% |
| Product fit | 25% |
| Timing | 20% |
| Public reachability | 15% |
| Evidence quality | 15% |

Each dimension runs from 0 to 5. The helper calculates the weighted total. Scores are research priorities, **not conversion probabilities**. Numerical scores cannot override missing, contradictory, or misattributed evidence.

Every primary prospect needs an inspected original source. Unknown signal dates cap timing at 2/5; no suitable verified contact route caps reachability at 1/5. The report distinguishes publication date from the date the source was checked.

## Time-limited searches

Ask for “the last N days” to apply `--within-days N`. A 30-day window includes the report date and 29 preceding calendar dates. The generator uses the publication date of the signal, even if Codex checked the page today. It excludes older and undated records before checking history. Excluded records do not become newly seen.

Without a window, the report still shows signal age. Undated evidence can qualify under the timing cap. The Markdown and HTML summaries count exclusions from the submitted records. The CSV contains the included rows, their `signal_age_days` (blank if unknown), and the date each verified contact route was checked.

## Modes

- `quick`: up to 5 prospects
- `standard`: up to 10, default
- `deep`: up to 20 plus repeated-pattern analysis
- `design-partners`: feedback-oriented early adopters
- `b2b`: companies, business triggers, and buyer functions
- `community`: explicit requests and public discussion signals
- `switching`: active replacement requests and migration barriers
- `local`: location checks and separate evidence of demand
- `interviews`: tailored discovery questions based on the prospect's actual workflow

Requested counts are limits, not quotas. The skill should return fewer candidates when evidence is weak.

## Privacy and limits

- Public, intentionally shared professional/business information only.
- No private email discovery, phone enrichment, data brokers, sensitive-trait targeting, or private-group access.
- No messages, form submissions, follows, comments, or CRM changes from a prospect-search request.
- A found route is not permission to advertise; platform/community rules still matter.
- A local preference profile is not autonomous learning or proof of demand.
- The scripts validate structure and consistency; they cannot prove a public statement true or replace judgment about outreach suitability.

## Run the fictional demo

The demo uses Python 3.9+ and fictional data. You can try it without installing the skill, signing in to Codex or using an API key.

```bash
git clone https://github.com/Kappaemme-git/codex-first-customer-finder-skill.git
cd codex-first-customer-finder-skill
python3 examples/run_demo.py
```

If you already have a checkout, `npm run demo` does the same thing. Each run creates a fresh folder under `outputs/` and prints two local HTML links.

1. Open **`all/report.html`** and select Northside Movement. Expand **Interview guide** to see how the public request translates into questions about failed renewals.
2. Open **All routes** and choose **Missing**. Only Pulse Coaching remains. Its original rank stays P3, so your feedback still identifies the right studio.
3. Open **`recent/report.html`** and expand **Research notes**. The report explains why only Northside met the 30-day and verified-route criteria. The comparison shows two absences because of the filters.

Both files work offline. You can copy a draft or use **Print / Save PDF** to include the evidence and interview questions for the visible prospects.

To try a repeat search manually, use fresh paths and run the following commands. See the [selection and comparison options](first-customer-finder/references/report-artifact.md#selection-and-comparisons) for all filters.

```bash
python3 first-customer-finder/scripts/generate_report.py examples/demo.json outputs/demo/run-01/report.md --csv outputs/demo/run-01/prospects.csv --html outputs/demo/run-01/report.html --state outputs/demo/state.json --within-days 30
python3 first-customer-finder/scripts/generate_report.py examples/demo.json outputs/demo/run-02/report.md --state outputs/demo/state.json --within-days 30 --new-only
```

The first report contains Northside only. The second contains zero prospects because Northside is already in history. For the [full three-prospect preview](examples/report.md), omit the window on the first run with fresh history. The generator refuses to overwrite existing files. Demo history is isolated from real research.

## Contributing

Run the offline suite with Node.js 22+ and Python 3.9+. No dependency installation is needed.

```bash
npm test
npm pack --dry-run
```

- For research or scoring changes, add a fictional case that shows which candidates should qualify and why. Include the expected result and the smallest input that reproduces a bug.
- For changes to Markdown output, regenerate the [preview](examples/report.md) from [demo.json](examples/demo.json) with fresh history and no date filter. The tests compare the preview with the generator output.
- Keep real prospect data, private feedback and research exports out of commits, issues and pull requests. Use synthetic URLs on `example.com`.

The [December 15 test run](https://github.com/Kappaemme-git/codex-first-customer-finder-skill/actions/runs/49526223808) passed **50 offline tests** on Python 3.9 and 3.14 with Node.js 22. The [workflow](https://github.com/Kappaemme-git/codex-first-customer-finder-skill/blob/main/.github/workflows/test.yml) runs on pushes to `main` and pull requests. It covers [report generation and history](tests/test_workflow.py), [selection, comparisons and review queues](tests/test_features.py) and [installation and upgrades](tests/install.test.js). Live prospect quality still requires reviewing the original sources.

[Report a bug or suggest a feature](https://github.com/Kappaemme-git/codex-first-customer-finder-skill/issues/new). A useful report includes the prompt or command, what you expected and what you saw.

## Community input

[Issue #2](https://github.com/Kappaemme-git/codex-first-customer-finder-skill/issues/2) pointed out that a generic opener left founders unsure where to contact someone or what to ask. [PR #3](https://github.com/Kappaemme-git/codex-first-customer-finder-skill/pull/3) proposed clearer guidance and [PR #5](https://github.com/Kappaemme-git/codex-first-customer-finder-skill/pull/5) was merged on December 15.

The [sample report](examples/report.md) shows both outcomes. Northside has a public discussion and a specific offer, “Should I send a two-minute walkthrough?” Pulse has no verified route, so the next step is to check for an official business channel.

## License

[MIT](LICENSE)
