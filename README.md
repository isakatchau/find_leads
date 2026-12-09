# find_leads: AI-assisted local lead prospecting

A small pipeline that finds local small businesses that are likely to need a website, scores them, and uses Claude to write a short sales diagnosis and a personalized first message for each one. The output is a CSV that a person reviews and sorts before doing any outreach.

I built it for my own consulting work, to prospect small businesses in one neighborhood of São Paulo (Ipiranga). The prompts and the outreach messages are in Portuguese because the target market is Brazilian; the code is in Python.

## How it works

```
Foursquare Places API ──> filter + score ──> top N leads ──> Claude diagnosis (JSON) ──> validation ──> CSV
```

1. **Collect.** `src/scraper.py` searches the Foursquare Places API around a center point (2 km radius) for the business categories in the ICP (stone workshops, aesthetic dentistry, beauty salons, auto repair, vets, gyms, schools, etc.). It de-duplicates places across categories and retries once on HTTP 429.
2. **Score.** `src/modelos.py` gives each lead a 0–100 score: no website scores higher than an existing one, and each category has a priority based on the estimated ticket of a website project. Only free API fields are requested, so reputation signals (rating, review count) are optional in the formula.
3. **Diagnose.** For the top N leads only, `src/diagnostico.py` sends the lead's data to Claude (Haiku, through the Claude Agent SDK, with no tools enabled) with the system prompt in `prompts/diagnostico.md`. The model returns: main problem, sales angle, recommended tone, recommended channel (WhatsApp, email or Instagram DM), a personalized message, and a confidence level.
4. **Validate.** The response is parsed as JSON and validated with Pydantic: the channel and confidence must be one of the allowed values and the text fields have length limits. If the JSON is invalid or the schema fails, that lead is kept in the CSV with an error note instead of crashing the run.
5. **Write.** `src/csv_writer.py` writes a timestamped CSV with the lead data and the diagnosis side by side.

## Design choices

- **The model never decides alone.** The output is a list for a person to review, not an automated sender. Low-confidence leads come back with no message and a note explaining why (for example, "the problem here is not a missing website").
- **Specific or silent.** The prompt bans generic AI phrasing, requires every message to use at least one concrete fact about the business, caps message length by channel, and tells the model to return no message when there is not enough information.
- **Cost control.** Scraping and scoring run for everything; the LLM runs only on the top N leads after sorting. `--so-scraper` skips the LLM entirely to test collection without spending tokens.
- **Structured output.** Few-shot examples in the prompt plus a Pydantic schema, so the CSV columns are always the same.

## Example output

[`examples/sample_output.csv`](examples/sample_output.csv) shows the CSV format. **It is a synthetic example**: names, phones and addresses are made up, so no real business data is published here. Real runs write to `data/`, which is git-ignored.

## Run it

Requirements: Python 3.11+, a Claude OAuth token (`claude setup-token`) and a Foursquare Places API key.

```bash
cp .env.example .env          # fill CLAUDE_CODE_OAUTH_TOKEN and FOURSQUARE_API_KEY
python -m venv .venv
source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -e .
python rodar.py --max-leads 20
```

| Flag | What it does |
|---|---|
| `--max-leads N` | How many leads (after sorting by score) go to the diagnosis and the CSV. Default 20. |
| `--so-scraper` | Skip the AI diagnosis; CSV with collected data only. |
| `--output-dir DIR` | Output folder. Default `data`. |

## Project layout

```
rodar.py               CLI: collect -> score -> diagnose -> write
src/scraper.py         Foursquare Places search, de-duplication, scoring
src/modelos.py         Pydantic models, ICP categories, score formula
src/diagnostico.py     Claude call, JSON parsing and validation
src/csv_writer.py      CSV output
prompts/diagnostico.md System prompt with rules and few-shot examples
```

## Limitations and next steps

- No persistence between runs; de-duplicating against past runs is manual.
- Rating and review count are premium fields in the Foursquare API, so the current score relies mostly on website status and category.
- Next steps I would add: retries with backoff on the LLM call, a small eval set of leads with expected channel and confidence, and pushing approved leads straight into a CRM instead of a CSV.
