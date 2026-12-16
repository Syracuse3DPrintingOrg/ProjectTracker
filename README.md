# SQ &#128063;

**[Documentation](https://syracuse3dprintingorg.github.io/ProjectTracker/)**

**SQ** (short for Squirrel) is a lightweight, self-hosted project tracker
for people with seventeen projects and one attention span. Drag-and-drop
cards on a kanban board, a Today's Tasks list, wall displays, and a
built-in conscience: SQ remembers every project you started and nags you
(kindly) before you chase the next shiny thing. One Python service, one
SQLite file, no accounts to create.

## Features

- **Boards**: multiple projects, each with its own status columns (Backlog,
  To Do, In Progress, Done by default; rename, add, and reorder freely).
- **Cards**: title, description, priority (P0 to P4), due date, labels,
  subtasks, checklists, an assignee, comments with an activity trail,
  and recurrence (a finished recurring card respawns at the start with a
  fresh due date). Drag cards between columns or reorder within one, on
  desktop or touch. Columns take optional work-in-progress limits.
- **Attachments and previews**: drag any file onto a card. CSV and Excel
  preview as tables, Word and text as text, images, PDFs, video, and
  audio inline, zip contents as a listing, and STL, STEP, IGES, 3MF, and
  OBJ models in a built-in 3D viewer (the CAD converter ships with SQ
  and runs in your browser). SolidWorks and Visio files show the preview
  image saved inside them, the same one Windows Explorer shows; full
  SolidWorks geometry needs a commercially licensed CAD kernel (that is
  how the big quoting sites import it), so export STEP or STL for true
  3D. Illustrator files saved with PDF compatibility preview as PDF.
- **Hand a card to any AI**: one button packs a card into a
  self-contained prompt for Claude, ChatGPT, Gemini, or a Claude Code
  command; the built-in AI can also research approaches for a card.
- **Search and filter**: search every project from the top bar; filter
  the board as you type.
- **Today's Tasks**: drag any card onto the Today rail and it appears on
  your wall displays. Cards that reach a done column can be cleared from
  the list in one click.
- **Squirrel discipline**: every project is Chasing, Buried for later, or
  Cracked (done). Starting a new project while others sit unfinished gets
  you a gentle "SQUIRREL!" listing what you're abandoning, and boards nudge
  you about the stalest open project. Mark it Buried and SQ stops judging.
- **Calendar**: a month view of everything with a due date, across all
  projects or a filtered set. Overdue cards stand out; finished ones are
  crossed off.
- **Status displays**: register each screen on the Displays page and
  manage its look (theme, text size, clock, overscan margins) from the
  tracker.
  - A **Raspberry Pi** (3B+ is plenty) boots straight into the display:
    run [`scripts/pi-display-setup.sh`](scripts/pi-display-setup.sh) on a
    stock Raspberry Pi OS install with the display URL.
  - An **Android TV** can be popped up remotely: enable Network debugging
    on the TV, add it with its IP, and press Show. The tracker wakes the
    TV and opens the display over ADB.
  - An **ESP32** polls `/api/display`, a compact JSON payload built for
    microcontrollers. ESPHome examples:
    [`examples/esphome-tdisplay.yaml`](examples/esphome-tdisplay.yaml)
    (LILYGO T-Display, with button paging) and
    [`examples/esphome-display.yaml`](examples/esphome-display.yaml)
    (generic).
- **AI assist** (optional): break a card into subtasks, draft its
  description, or press Plan my day and let it pick today's tasks from
  everything open. Google Gemini by default; Anthropic Claude, OpenAI, and
  local Ollama also work. Configure a key on the Settings page and the
  assist buttons appear; without one they stay hidden.
- **Users and roles**: open on a trusted LAN by default; add users in
  Settings to turn on logins. Admins run the instance, members use the
  boards, viewers can look but not touch. Boards and the Today list are
  shared. Wall displays and the Claude Code connector authenticate with
  their own tokens, so devices never see a login page.
- **Backup**: one JSON download from Settings holds everything and
  restores in place.
- **Home Assistant**: REST sensors for today's tasks and overdue counts,
  service calls that pop the list onto a TV or create cards from
  automations, all authenticated with an API key from Settings.
  Ready-made configuration in
  [`homeassistant/sq.yaml`](homeassistant/sq.yaml).
- **Claude Code dashboard**: see what Claude Code is doing across your
  machines: active repos, sessions working versus waiting for input, and
  each repo's beads issue counts. Run
  [`scripts/claude-code-connector.py`](scripts/claude-code-connector.py)
  on each dev machine (the dashboard hands you the exact command and
  token) and link repos to boards for a live status chip on the board.

## Run it

```bash
docker compose up -d --build
```

Open http://localhost:9280 and create your first project. All data lives in
`./data` (a SQLite database plus `settings.json`), so back that folder up
and you have everything.

Without Docker:

```bash
pip install -r service/requirements.txt
cd service && uvicorn app.main:app --host 0.0.0.0 --port 9280
```

### Unraid

Add a container from the `Dockerfile` (or `docker compose up` on the
command line), map port 9280 and a path to `/data`. Nothing else is
required.

## Configuration

Everything is set from the Settings page and stored in `data/settings.json`.
Environment variables override saved settings:

| Variable | Meaning |
|---|---|
| `TRACKER_DATA_DIR` | Data directory (default `data`, `/data` in Docker) |
| `GEMINI_API_KEY` | Gemini key for AI assist |
| `ANTHROPIC_API_KEY` | Anthropic key |
| `OPENAI_API_KEY` | OpenAI key |
| `OLLAMA_URL` | Ollama server URL |
| `TRACKER_LLM_PROVIDER` | `gemini` (default), `anthropic`, `openai`, `ollama` |
| `TRACKER_LLM_MODEL` | Model override (blank uses a sensible default) |
| `TRACKER_TITLE` | App title shown in the header |

## Display API

`GET /api/display` returns the Today's Tasks list:

```json
{
  "app": "projecttracker",
  "version": "0.1.0",
  "generated_at": "2026-07-16T12:00:00Z",
  "count": 3,
  "remaining": 2,
  "tasks": [
    {"id": 7, "title": "Water the plants", "project": "Home",
     "status": "To Do", "done": false, "priority": 2, "due": ""}
  ]
}
```

When a password is set, displays append `?token=...` (generate the token
under Settings, Wall displays).

## Tests

```bash
pip install -r service/requirements.txt pytest
python -m pytest tests/ -q
```

Contributors: turn on the repository's git hooks after cloning with
`git config core.hooksPath .beads/hooks`. They check commit messages and
author addresses before a commit or push goes out.
