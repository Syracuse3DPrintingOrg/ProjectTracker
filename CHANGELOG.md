# Changelog

## [Unreleased]

### Changed

- The interface is calmer: solid accent colours instead of gradients, a
  plain background, square-cornered navigation buttons and slightly
  rounder controls everywhere else.
- The container now runs on Python 3.15, with current releases of
  FastAPI, Uvicorn, httpx and the other libraries, and SortableJS 1.15.7
  for drag and drop.
- **Attachments open more carefully.** PDFs, images, video, audio and
  plain text still open in the browser from a file's link. Every other
  type, web pages and SVG drawings included, now downloads instead.
  Previews inside SQ are unchanged.
- Previews turn away Word, Excel and 3MF files that would unpack to more
  than 200 MB, and an upload over the 100 MB limit is refused before it
  is read.
- `settings.json`, the session key and the connector status file are now
  readable only by the account SQ runs as.
- The Pi display script keeps the display address in a file only root
  and the display user can read.

### Fixed

- Card titles, project names and repo paths that contain quotation marks
  now show as plain text on the calendar and the Claude Code dashboard.
- **Android TV pop-up.** The display address now reaches the TV whole.
  Before, everything after the first option was cut off, so a display
  with a theme, a text size or a display token opened without them.
- **Raspberry Pi displays** with options or a display token in their
  address no longer sit on a blank screen for up to fifteen minutes at
  boot while the script waits on an address it had read wrongly. Re-run
  `pi-display-setup.sh` with the display's URL to pick up the fix.
- **Restore** brings back each project's description and whether it is a
  list or a board. A backup file that is damaged is refused with a clear
  message, and nothing is changed.
- Dropping a card into a column that also holds archived cards puts it
  where you dropped it.
- Ticking a subtask done from the board or a kiosk now records the move
  in its activity.
- Search treats `%` and `_` as the characters themselves.
- A new card sent to a column from another project is refused instead of
  vanishing from both boards.
- A viewer can use the sign-in form to switch to another account.
- Odd input no longer produces a server error: a display or connector
  token with accented characters, an empty field in a card update sent
  through the API, a damaged 3MF or SolidWorks file, an unusual
  connector report, or an AI server that answers with something other
  than JSON.

## [0.17.0] - 2026-11-18

### Added

- **Sign in with Pocket ID.** Link your account once from the Account
  page and sign in with a passkey from then on. Pocket ID's `admins`
  group makes someone an admin in SQ. Set it up under Settings, Users
  and Access.
- **Pocket ID only.** An admin whose account is linked can make Pocket
  ID the only way in: the password form goes away and passwords stop
  working, except for an admin recovery sign-in at `/login/recovery`
  for days when Pocket ID is down. API keys, display tokens and the
  Claude Code connector keep working as before.
- **Claim a fresh SQ with Pocket ID.** On an SQ with no users yet, the
  first person from Pocket ID's `admins` group to sign in becomes its
  admin. Accounts made this way can set a password later from the
  Account page, for the recovery sign-in.

### Changed

- **Cards save themselves.** Edits in an open card now save as you
  type, and closing the dialog with Escape keeps them too, so a stray
  keypress no longer throws away a long description. A new card is
  added when you close it with a title; Cancel still discards it. The
  project description on the overview page saves the same way.

## [0.16.0] - 2026-07-23

### Added

- **Simple lists.** Not everything is a project. Create a simple list
  (from the welcome page or a right-click on any board) and you get a
  plain checklist: type, press Enter, tick things off, checked items
  sink to the bottom, and Clear checked sweeps them away. Under the
  hood list items are ordinary cards, so a shopping list item can still
  go on the Today list, show on the kitchen wall display, and turn up
  in search.
- **Right-click everything.** The board grew real context menus:
  right-click a card for open, Today, assign, move, make subtask,
  archive, send to AI, or delete; right-click a column for rename, WIP
  limit, done toggle, archive finished, or delete; right-click empty
  space to add cards and columns or start a new project or list. The
  old column prompt is gone; the three-dot button opens the same menu.
  Long-press works on touch screens.

## [0.15.0] - 2026-07-23

### Added

- **Notifications.** Assign someone a card, mention them with @username
  in a comment, or comment on their card and they hear about it: a bell
  in the top bar collects it all, and your account page takes an ntfy
  topic or webhook URL if you want a ping on your phone. Nobody is
  notified about their own actions; the squirrel is not that annoying.
- **My work.** One page with every open card assigned to you across all
  projects, grouped and sorted by what is due first.
- **Reports.** Project overviews now show finished-per-week bars for the
  last eight weeks, how old your open cards are on average, and live
  per-column counts.
- **Import from Trello.** Drop a Trello board export into Backup and
  Restore and it becomes an SQ project: lists to columns, cards with
  descriptions, labels, and due dates, checklists as subtasks. Closed
  things stay closed in the past where they belong.
- **Archive finished cards.** Sweep a board's done column into the
  archive from the column menu or the project overview; archived cards
  leave the board, Today, and search, but stay in the overview's
  Archived list (and in backups) with one-click unarchive.
- **How SQ compares.** The docs gained an honest page mapping SQ to
  Trello and Jira: what matches, what SQ adds, and what it skips on
  purpose.

## [0.14.2] - 2026-07-23

### Added

- **SQ has a manual now.** Full documentation lives at
  syracuse3dprintingorg.github.io/ProjectTracker: getting started,
  boards, Today and wall displays, attachments and previews, AI
  features, integrations, and administration. The Updates pane and the
  README link straight to it.

## [0.14.1] - 2026-07-22

### Fixed

- **SolidWorks previews, round two.** Verified against real files from
  public CAD projects: classic SolidWorks files now yield their full
  preview image (proven on an actual part render). Files that are
  really STEP wearing a SolidWorks name (vendor downloads do this
  constantly) are detected by content and open in the full 3D viewer.
  Files in the newest sealed SolidWorks container say so plainly
  instead of pretending a preview might exist.

## [0.14.0] - 2026-07-22

### Added

- **Subtasks nest on the board.** A card with subtasks shows a count
  badge; click it and they unfold right under the parent, collapsed by
  default. Drag any card onto another card to make it a subtask, drag a
  subtask out into a column to make it a full task again. Subtasks are
  real cards now, with their own attachments, comments, and due dates,
  and old boards migrate automatically.
- **Project overview pages.** Every project gets a full page (the
  Overview button on its board): description, open tasks with their
  status and owners, completed work, every file attached anywhere in the
  project (click to preview), and recent activity.
- **Settings got a proper home.** A left sidebar with panes: a landing
  overview with stats and health checks, AI Assist, General, Users and
  Access, Hardware (wall displays, display token, and the Claude Code
  connector all in one place), Backup and Restore, and Updates, which
  tells you when a newer SQ is out and how to pull it. Works full width
  and collapses neatly on a phone.

### Fixed

- **SolidWorks previews actually show up.** SQ now digs the preview
  image out the same way Windows Explorer does (including the summary
  thumbnail and images buried in metafiles), so files that showed "no
  embedded preview" before now display. Full geometry still needs a
  commercially licensed CAD kernel (that is how the big quoting sites
  import SolidWorks), so STEP or STL exports remain the path to true 3D.
- **More formats preview.** Visio files show their embedded thumbnail,
  Illustrator files saved with PDF compatibility open as PDFs, and
  DipTrace files explain exactly what to export instead of failing
  silently.

## [0.13.0] - 2026-07-22

### Added

- **More previews.** SolidWorks parts and assemblies now show the
  preview image saved inside the file (with a note that full 3D needs a
  STEP or STL export; SolidWorks geometry itself is a sealed format).
  3MF and OBJ models convert on the fly and spin in the same 3D viewer
  as STL. IGES joins STEP in the CAD converter. Videos and audio play
  right in the preview, and zip files list what is inside. PDF preview
  was already there and stays.

## [0.12.0] - 2026-07-18

### Added

- **Subtasks.** Cards now carry real subtasks: add, rename, tick, and
  delete them in the card dialog, see progress on the board, in kiosk
  rows, and in AI handoff prompts. The AI subtask button creates them
  directly (existing text checklists still work).
- **Assignees.** When your instance has users, every card takes an
  assignee: an initials chip shows who owns it, the board filter matches
  their name, and assignments land in the card's activity.
- **Comments and activity.** Every card keeps a trail: created, moved,
  assigned, files attached, and comments from anyone with member access.
  The dialog shows the feed with a comment box at the bottom.
- **STEP files preview in 3D.** STEP models now tessellate right in the
  browser (the converter ships with SQ, nothing is fetched from the
  internet) and render in the same spin-and-zoom viewer as STL.
  SolidWorks files still need an exported STEP or STL.
- **Personal Today lists.** Besides the shared list, each user gets
  their own Today. The rail switches between Everyone and Mine, every
  wall display can choose whose list it shows, and Plan my day fills
  whichever list you are looking at.
- **Kiosk footer.** The kiosk gained its squirrel badge and quick views:
  Today, Due soon, and Overdue, each tappable to swap the list on
  screen.

## [0.11.1] - 2026-07-16

### Fixed

- **AI buttons actually answer again.** Google retired the
  gemini-2.0-flash model SQ used by default, so every assist button
  failed quietly with a 404 from Gemini. The default is now
  gemini-2.5-flash; if you had typed a model name into Settings
  yourself, update it there.
- **Dropping files onto a board card works.** The board's card-sorting
  library intercepted file drags before SQ's drop handler could accept
  them, so the browser refused the drop. File drops now take priority
  over sorting.

## [0.11.0] - 2026-07-16

### Added

- **Attachments.** Drag any file onto a card (or into its dialog) and it
  sticks: drawings, spreadsheets, photos, meshes, firmware, whatever.
  Cards show a paperclip count, files download from the card, and
  deleting a card cleans its files up. Up to 100 MB per file.
- **Previews.** Click an attachment and SQ shows it right there: CSV and
  Excel as tables, Word documents and text or code as readable text,
  images and PDFs inline, and STL models in a spin-and-zoom 3D viewer
  built into the page (no plugins, works offline). STEP and SolidWorks
  files get an honest explanation and a download link; export an STL
  next to them for the 3D preview.
- **AI research.** A card's assist row gains "research approaches": the
  AI lays out realistic ways to get the task done, suggested steps, and
  pitfalls, which you can append to the card or copy.
- **Send a card to any AI.** Every card gets a handoff button that packs
  the whole card (details, checklist state, due date, attachment list)
  into one self-contained prompt: copy it, open it straight in Claude or
  ChatGPT, copy it for Gemini, or copy it as a ready-to-run Claude Code
  command.

## [0.10.0] - 2026-07-16

### Added

- **Kiosk mode.** A big, tappable Today dashboard at /kiosk: huge type,
  tap a task to check it off (recurring chores respawn as usual), a
  clock, a progress bar, and a footer that quietly mentions overdue
  cards and your most neglected project. Press Kiosk in the top bar and
  this browser becomes a wall screen; the preference sticks to the
  device, and the small x on the dashboard turns it back into the full
  app. Perfect for a tablet on the fridge.
- **Registered screens get the kiosk by default.** Browser displays from
  the Displays page now point at the kiosk dashboard, with their saved
  look (theme, size, TV margins) applied. Wall touchscreens can tick
  tasks off using the display token; the classic passive page stays at
  /display.

## [0.9.0] - 2026-07-16

### Added

- **Home Assistant integration.** A new `/api/ha/summary` endpoint feeds
  HA REST sensors: today's remaining count, the task list, overdue
  cards, per-project open counts, and your stalest neglected project.
  Ready-to-paste configuration (sensors, TV display pop-up commands,
  card-creating rest_commands, and a cheeky leaving-home reminder
  automation) ships in `homeassistant/sq.yaml`.
- **API keys.** Create keys under Settings for Home Assistant and
  scripts: each has a name and a role (member acts, viewer reads,
  neither administers), is sent as an `X-API-Key` header, and is shown
  exactly once. Revoke instantly from the same table.
- **Members can pop up displays.** Triggering a TV display (show, hide,
  sleep) now needs only member rights, so automations and family members
  can put the list on screen; display configuration stays admin-only.

## [0.8.0] - 2026-07-16

### Added

- **Real user accounts.** SQ now supports multiple people on one
  instance. Manage users under Settings: everyone gets a username,
  password, and a role. Admins run the show (settings, users, displays,
  backups), members have full board access, viewers can look but not
  touch. Everyone shares the same boards and Today list.
- **Your account page.** Click your name in the top bar to change your
  password. Changing it signs you out everywhere, on purpose.
- **Safe upgrade.** An instance with the old single password keeps
  working: that password becomes the "admin" account. An instance with
  no password stays open until you add your first user (who must be an
  admin). Wall displays and the Claude Code connector keep using their
  own tokens, so no screen goes dark over this.

### Changed

- **Login asks for a username now.** If you upgraded from the single
  password, your username is "admin".

## [0.7.0] - 2026-07-16

### Added

- **Recurring cards.** Set a card to repeat (daily, weekly, monthly, and
  friends) and finishing it sends it back to the start of the board with
  a fresh due date and an unticked checklist. Perfect for the chores that
  are never actually done.
- **Plan my day.** One button on the Today rail asks your AI to pick 3
  to 6 tasks from everything open, favoring overdue and due-soon work,
  and drops them on the Today list (and your wall displays).
- **Work-in-progress limits.** Give any column a cap from its menu
  ("limit 3") and the header shows 2/3; blow past it and the column turns
  red. The squirrel says nothing, but you know.
- **Install it like an app.** SQ now has a proper icon and web app
  manifest, so a phone or tablet can pin it to the home screen and run
  it full screen.

## [0.6.1] - 2026-07-16

### Fixed

- **The mystery orange bar.** An empty nudge banner (just a squirrel, no
  message) showed on every board even when there was nothing to nag
  about. It now only appears when it actually has something to say.

### Changed

- **Sharper, darker, punchier.** Corners are crisp instead of rounded
  (the menu pills keep their shape), the background is nearly black, and
  borders and text got a contrast bump. Chips are squared off to match.

## [0.6.0] - 2026-07-16

### Added

- **This tracker has a name now: SQ.** Short for Squirrel, because we both
  know why you have this many projects. New identity across the app, plus
  a fresh dark theme: deep space background, violet-to-cyan accents, and a
  little glow where it counts.
- **Project status.** Every project is Chasing (&#128063;), Buried for
  later (&#127793;), or Cracked it (&#9989;), set right from the board
  header. Buried and Cracked projects are left in peace.
- **Squirrel discipline.** Start a new project while others still have
  open cards and SQ asks, politely, if you really want to chase the shiny
  thing (with a list of what you'd be abandoning). Boards also show a
  gentle nudge about your stalest open project: dismiss it, or click
  through and go finish something.

## [0.5.0] - 2026-07-16

### Added

- **Every chat on the Claude Code dashboard.** Repo cards now list each
  chat by name (the title you gave it, or its generated name) with its
  branch, state, and how long ago it was active. Chats waiting on you
  show Claude's last message, so you can tell what the question is
  without switching windows.
- **Needs input floats to the top.** A highlighted section above the
  machine cards collects every chat that is waiting for input, across
  all machines, most recent first.

## [0.4.0] - 2026-07-16

### Added

- **Claude Code dashboard.** A new Claude Code pill in the top menu shows
  what Claude is doing on your development machines: which repos have
  active sessions, which are working versus waiting for your input, and
  each repo's beads issue tracker at a glance (in progress, open,
  blocked, with the in-progress titles). Repos waiting for input sort
  first and are highlighted.
- **The connector.** One small script
  (`scripts/claude-code-connector.py`, standard library only) runs on
  each dev machine and posts a status snapshot to the tracker every
  minute. It reads Claude Code's local session files and each repo's
  beads export; get the ready-made command, token included, from the
  dashboard when no machine reports yet. `--install` sets it up as a
  systemd user service.
- **Connect boards to repos.** Link a tracker project to a Claude Code
  repo from its board (the Connect Claude button) or from the dashboard.
  A linked board shows a live status chip (working, waiting, idle) and
  the dashboard links straight back to the board.

### Changed

- **The top menu is now pills.** Boards, Today, Calendar, Claude Code,
  and Displays sit in the top bar as pill buttons with the current page
  highlighted; search and Settings stay on the right.

## [0.3.0] - 2026-07-16

### Added

- **Checklists on cards.** Lines like "- [ ] sand the door" in a card's
  description become a real checklist: tick items off in the card dialog,
  see progress ("2/5") on the board, in search results, and on wall
  displays. The AI subtask button already writes this shape, so its
  output is now clickable.
- **Search.** The magnifier in the top bar searches titles, descriptions,
  and labels across every project. The board also gets a filter box that
  narrows cards as you type.
- **Backup and restore.** Download everything as one JSON file from
  Settings and restore it there too. Restoring replaces all boards, so it
  asks first.

## [0.2.0] - 2026-07-16

### Added

- **Calendar view.** A month grid of everything with a due date, across
  all projects or just the ones you tick in the filter. Overdue cards
  stand out, finished ones are crossed off, and clicking a card jumps to
  its board.
- **A real Displays page.** Register each wall screen (Pi kiosk, Android
  TV, ESP32) under Displays in the top nav: every display gets its own
  URL and its look (theme, text size, clock, TV overscan margins, hide
  finished tasks) is managed from the tracker, not on the device.
- **Pop up on Android TV.** Add a TV with its IP address, press Show, and
  the tracker wakes the TV and opens the display on it over network
  debugging. Hide sends it back home. Enable Developer options and
  Network debugging on the TV once; the first Show asks you to allow the
  connection on screen.
- **One-command Raspberry Pi kiosk.** `scripts/pi-display-setup.sh` turns
  a stock Raspberry Pi OS install into a display that boots straight into
  the list, waits for the tracker before starting, restarts if anything
  crashes, and supports rotated screens.
- **Nicer display page.** Light, dark, and high-contrast themes, a clock,
  a progress bar, overdue highlighting, and it only repaints when the
  list actually changes.
- **T-Display example.** A ready-to-flash ESPHome config for the LILYGO
  TTGO T-Display with paging by button, alongside the generic ESP32
  example.

## [0.1.0] - 2026-07-16

### Added

- **The tracker itself.** Kanban boards with drag-and-drop cards and
  statuses, multiple projects, priorities, due dates, and labels. Runs as
  one small container with a single data folder to back up.
- **Today's Tasks.** Drag a card onto the Today rail and it shows up on
  your wall displays: a full-screen page at `/display` for a Raspberry Pi,
  and compact JSON at `/api/display` for an ESP32 (ESPHome example
  included).
- **AI assist.** Break a card into subtasks or draft its description.
  Works with Google Gemini out of the box, or Anthropic Claude, OpenAI,
  and local Ollama; the buttons only appear once a provider is configured.
- **Optional password.** The app is open on a trusted network by default;
  set a password in Settings and displays switch to token access.
