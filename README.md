<div align="center">

<img src="docs/banner.png" width="820"/>

**The easiest way for any lawyer to save and remember the citations they've used.**

Visit the live site: [wolfgangrush.github.io](https://wolfgangrush.github.io)

![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-green.svg)
![Local-first](https://img.shields.io/badge/local--first-yes-blue.svg)
![Built for lawyers](https://img.shields.io/badge/built%20for-lawyers-1f6feb.svg)
![Lawtech](https://img.shields.io/badge/lawtech-open%20source-purple.svg)

</div>


# Legal Citation Manager

Local-first 24/7 system for receiving court judgment PDFs through Telegram, extracting citation metadata with AI, storing it in SQLite, searching/editing through a Flask dashboard, and exporting the library to Google Docs.

## Quick Start

```bash
cd ~/sccparser
./install_sccparser.sh
source ~/.zshrc
sccparser on
```

The system will now run 24/7. Send PDFs to your Telegram bot anytime from court!

## What It Does

- Receives text-based PDF judgments through a Telegram bot.
- Extracts text with `pdfplumber`.
- Parses metadata with Ollama locally by default.
- Supports `AI_PROVIDER=gemini` for Gemini API parsing.
- Supports `AI_PROVIDER=local_http` for a custom local parser endpoint.
- Supports `AI_PROVIDER=codex_cli` if the Codex CLI is configured on the Mac.
- Detects multiple citation formats:
  - **DigiLegal/SCC**: `# HEADNOTE #` format with acts referred, cases referred
  - **Law Finder**: `IMPORTANT` blocks with lettered subsections (A, B, C, D)
  - **High Court Orders**: Raw orders with `CORAM:`, `DATE:`, neutral citations
  - **Supreme Court Orders**: `2026 INSC 244` neutral citation format
  - **SCC Reporter**: `(2024) 10 SCC 456` or `2024 SCC OnLine SC 1234`
  - **Manupatra**: `Manu/SC/2024/123`, `Manu/DE/2024/456` (Delhi HC), `Manu/PH/2024/456` (Punjab & Haryana HC)
  - **Indian Kanoon**: `2024:SC:567`, `2024:BOM-NAG:123-DB` with URLs
- Detects near-duplicates using citation name, filename, court, year, judgment date, and case number.
- Stores structured records in local SQLite (unencrypted; retains up to 100,000 characters of extracted `pdf_text` for search even when original PDFs are deleted).
- Deletes original PDF files after successful processing by default.
- Provides dashboard search, upload, view, edit, delete, and Google Docs export.
- Imports local bare Acts into SQLite and opens section text from clickable dashboard provision chips.

## Setup

```bash
cd ~/sccparser
./setup.sh
```

Edit `.env`:

```bash
TELEGRAM_BOT_TOKEN=your_bot_token
AI_PROVIDER=ollama
OLLAMA_MODEL=llama3.2
BACKEND_PORT=5757
```

## Install Command (Recommended)

Run the installer to add the `sccparser` command to your terminal:

```bash
./install_sccparser.sh
source ~/.zshrc
```

## Running 24/7

Start everything:
```bash
sccparser on
# or: sccparser start
```

Stop everything:
```bash
sccparser off
# or: sccparser stop
```

Check status:
```bash
sccparser status
```

View logs:
```bash
sccparser logs        # Backend logs
sccparser bot-logs    # Telegram bot logs
```

Dashboard: `http://localhost:5757`

## Legacy Scripts (Still Work)

```bash
./start          # Start with health checks
./run_all.sh     # Simple start both services
./run_backend.sh # Backend only
./run_bot.sh     # Bot only
```

Dashboard:
```text
http://localhost:5757
```

## Bare Act Lookup

Put bare Act PDFs in the local `Bare Acts ` folder and import them:

```bash
.venv/bin/python import_bare_acts.py
```

The importer stores parsed section text in SQLite under `legal_provisions`. Dashboard section chips such as `IPC §409` and `CrPC §482` are clickable and open a small local popup. The local LLM is not used for this lookup.

> **Bare Act Sources:** Bare Act PDFs in `Bare Acts ` are intended to be official Gazette / India Code statutory texts (public statutory enactments of India). Verify each file against official India Code / Gazette publications before redistributing, and do not add copyrighted third-party commentaries.

## Google Docs Export

1. Create an OAuth desktop client in Google Cloud.
2. Enable Google Docs API and Google Drive API.
3. Download the OAuth JSON file.
4. Save it as `google_credentials.json` in this folder, or set `GOOGLE_DRIVE_CREDENTIALS_PATH` in `.env`.
5. Click `Export to Google Docs` in the dashboard or send `/export_google` to the bot.
6. Optional: set `GOOGLE_DOC_ID` to update an existing document instead of creating a new one.
7. Optional: set `AUTO_EXPORT_GOOGLE_DOCS=true` to export after every successful PDF ingestion.

The first export opens a browser auth flow and stores the token at `google_token.json`. For a 24x7 terminal workflow, run the first export manually once so the token exists before enabling automatic export.

## AI Provider Options

Gemini:

```bash
AI_PROVIDER=gemini
GEMINI_API_KEY=...
GEMINI_MODEL=gemini-2.5-pro
```

Ollama:

```bash
AI_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
OLLAMA_NUM_CTX=32768
AI_MAX_CHARS=350000
HIGH_COURT_ORDER_USE_AI=false
FAST_PARSE_FORMATS=
FORCE_AI_PARSE=false
```

Run Ollama separately:

```bash
ollama run llama3.2
```

Local HTTP:

```bash
AI_PROVIDER=local_http
LOCAL_AI_ENDPOINT=http://localhost:11434/api/legal-citation-parse
```

The endpoint must accept:

```json
{"filename": "case.pdf", "text": "...", "schema": {}}
```

and return the extracted citation JSON.

Codex CLI:

```bash
AI_PROVIDER=codex_cli
CODEX_CLI_COMMAND=codex
```

This requires a working local Codex CLI setup and is mainly useful as a fallback parser.

## Extracted Fields

- `citation_name`
- `court`
- `year`
- `petition_type`
- `case_number`
- `detected_format`
- `neutral_citation`
- `bench`
- `party_names`
- `appearances`
- `order_type`
- `directions`
- `next_hearing_date`
- `disposition`
- `cited_cases`
- `acts_referred`
- `headnote`
- `important_principles`
- `subsections`
- `brief_facts`
- `sections`
- `laws`
- `holding`
- `ratio`
- `headnotes`
- `key_quotes`
- `judges`
- `date_judgment`

User-editable dashboard fields (not extracted by AI):
- `tags`
- `notes`

## 24/7 Operation

The system is designed to run continuously:
- Auto-restart on crash (via launchd service)
- Health monitoring with `HEALTH_CHECK.sh`
- Log rotation to prevent disk bloat
- Works with Tailscale for remote access

### Auto-start on Boot (Optional)

To start SCC Parser automatically when your Mac boots:

```bash
# Copy the example plist and edit paths to match your machine
cp com.sccparser.service.plist.example com.sccparser.service.plist
# Edit com.sccparser.service.plist — replace /path/to/sccparser with your actual path

# Copy to LaunchAgents and load
cp com.sccparser.service.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.sccparser.service.plist

# To unload later:
# launchctl unload ~/Library/LaunchAgents/com.sccparser.service.plist
```

### Periodic Health Check (Optional)

Add to crontab for automatic health checks:
```bash
# Edit crontab
crontab -e

# Add this line to check every 5 minutes and restart if needed:
*/5 * * * * ~/sccparser/HEALTH_CHECK.sh >> ~/sccparser/logs/healthcheck.log 2>&1
```

## Notes

- **Port**: Now uses `5757` to avoid conflicts with other services
- Original PDF files are deleted after successful ingestion by default (`DELETE_PDF_AFTER_PROCESSING=true`), though up to `100,000` characters of extracted `pdf_text` remain in unencrypted local SQLite (`instance/citations.db`) for search. Set `DELETE_PDF_AFTER_PROCESSING=false` to keep the PDF files as well.
- Scanned PDFs are not supported in this MVP because you said your PDFs are text-based.
- The app binds to `127.0.0.1:5757` for localhost-only use and requires the API/dashboard auth token (`API_AUTH_TOKEN` or `instance/.api_token`). For network access, set `BACKEND_HOST=0.0.0.0` in `.env` and configure `ALLOWED_ORIGINS` as needed.

## Privacy & Data Flow

- **Telegram transport**: Forwarding PDFs through the Telegram bot sends those files through Telegram's cloud servers. Configure `ALLOWED_TELEGRAM_USER_IDS` in `.env` so only authorized Telegram users can interact with your bot. To avoid Telegram completely, upload PDFs directly from the local browser dashboard.
- **AI providers**: `AI_PROVIDER=ollama` and `AI_PROVIDER=local_http` process text locally. `AI_PROVIDER=gemini` and `AI_PROVIDER=codex_cli` send up to `AI_MAX_CHARS` (default `350,000` characters) of unredacted PDF text to external AI services, which see real names, numbers, and case figures in the document.
- **Google Docs export**: Exporting via the dashboard, `/export_google`, or `AUTO_EXPORT_GOOGLE_DOCS=true` uploads citation metadata to your Google Docs account.
- **Confidentiality**: Remove or mask client-identifying details before loading documents if confidentiality requires it (for example, manually using a separate pseudonymisation tool prior to upload).
