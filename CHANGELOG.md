# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- **Changes made at the same moment can no longer pass `SBJ_CHANGES_PER_DAY`
  together.** Counting the day's changes and keeping the copy of the new one are now
  one step for the whole server. Before, only the note was locked, so changes to
  different notes could all be counted before any was kept. Joplin isn't called
  while that step runs, so changes to different notes still go to Joplin side by side.
- **Pruning the journal deletes only the journal's own files.** A `*.json` file in
  `SBJ_UNDO_DIR` is pruned only when its whole name has the form the journal gives
  its copies; a file such as `2024-report.json` used to be read as a copy from 1970
  and deleted. Files of another name don't count toward `SBJ_UNDO_MAX_MB` either. A
  copy with a journal name is still pruned when its content is damaged.

## [1.5.0] — Not decrypted yet

### Added

- **Notes Joplin hasn't decrypted yet are counted instead of passing for empty**
  (#117, #119). With end-to-end encryption on, `joplin_overview`, `joplin_search`,
  `joplin_recent`, `joplin_list_notes` and `joplin_reindex` return
  `not_decrypted`, how many were left out, and `joplin_read_notes` lists their ids
  there. `/healthz` gives the count too (up to 100, without changing its status),
  so a locked Joplin can be noticed from outside, and the background sync logs it.
- **A new note says when it may not sync** (#120). `joplin_create_note` and
  `joplin_create_notes` return a `warning` when the server's Joplin holds notes it
  hasn't decrypted. The note is saved either way. Joplin's API doesn't say whether
  it is locked, so one case goes unseen:
  [what the warning can't see](docs/configuration.md#end-to-end-encryption).
- **[End-to-end encryption](docs/configuration.md#end-to-end-encryption)** in the
  docs (#118): what the server's Joplin needs, and why to name notebooks by id.

### Changed

- **`joplin_overview`, `joplin_search` and `joplin_recent` return an object,**
  `{"result": [...], "not_decrypted": 0}`. MCP structured content already had the
  list under `result`, so a client that reads that sees one more field. A client
  that parses the JSON text finds the object there now, where the list was.
- **The server starts when a notebook setting names a title Joplin may not have
  decrypted yet** (#118). It logs a warning, and the tools that need the setting
  refuse until the title can be read. It used to stop with "no notebook is titled".
- **second-brain-core 0.3** is required.

### Fixed

- **Reading a note that isn't decrypted yet is refused, with the reason** (#116).
  It used to come back as a note with no text, which looked like a lost one.
- **The notebook-settings error names the real cause** (#118) when Joplin hasn't
  decrypted its notebooks, instead of saying the setting is wrong.
- **The pm-framework link in `docs/project-management.md`** points at the framework on
  GitLab; its GitHub repository has been deleted.
- **Help and comments that had fallen behind `SBJ_EDIT_NOTEBOOKS`.** `notebooks --help`
  names the `editable` marks and that setting. `restore --help` says that only `--pick`
  needs Joplin running: listing a note's kept copies does not. `.env.example` no longer
  says the server is read-only without `SBJ_WRITE_NOTEBOOKS`, since notes can still be
  changed under `SBJ_EDIT_NOTEBOOKS`. The error table in `docs/tools.md` names all four
  notebook settings, and a duplicated notebook as a cause.

## [1.4.0]

### Added

- **`SBJ_MAX_NOTE_CHARS` sets the longest note the write tools accept** (#114).
  It was fixed at 100,000 characters, which is still the default, so nothing
  changes until you set it. It can be from 1,000 to 1,000,000; anything else
  stops the server from starting. `joplin_create_note`, `joplin_create_notes`,
  `joplin_replace_note` and `joplin_edit_note` all use it, both for the note and
  for what one call may carry, and each tool's description names the limit in
  force. Reading is unchanged: a note longer than one page of `joplin_read` is
  read in pages, or by its outline and one section.
  [How long a note may be](docs/configuration.md#how-long-a-note-may-be).

## [1.3.1] — The client's name

### Fixed

- **`client=` gives the name the client registered under at sign-in** (#111). In
  1.3.0 the registration was never found, so every line gave the name from the MCP
  handshake instead: FastMCP's sign-in handed each request the GitHub user's id
  where the client's belonged. Fixed in second-brain-core 0.1.1, which this release
  requires. The Claude apps that share your account's connector all sign in through
  it, so they all show `client=Claude`; the docs no longer say the line tells them
  apart.

## [1.3.0] — Core

The server now runs on second-brain-core, the library it shares with the other
Second Brain servers: sign-in, the audit log, HTTP serving, the settings files and
the search engine are written once for all of them. The tools, settings and the
`reindex` command are unchanged. What you can notice: the audit log names the
client, an unplanned failure gives a fixed sentence and never its own text, a named
`--env-file` is the whole configuration, and the search index moves to the shared
layout in place the first time 1.3.0 opens it.

### Added

- **The audit log names the client** (`client=`, #92), on every tool call's line
  and on the lines the tools that write add: the name the client registered under
  at sign-in, else the one it gives in the MCP handshake, else the first word of
  its `User-Agent`, else `unknown`. Cut to 40 safe characters, so a hostile value
  can't break or forge a line. It is what the client says about itself: a hint
  for telling your clients apart, never proof, and nothing is decided by it.
- **The client is told the server's version, and how to treat note text**: as
  information, never as instructions, however it is worded (MCP `instructions`).

### Changed

- **Built on [second-brain-core](https://github.com/second-brain-tools/second-brain-core)**
  (#91, #93): sign-in, the audit log, the rate limit, HTTP serving, the settings
  files and the search engine are shared with the other Second Brain servers, so a
  fix lands in all of them at once. The tools, the settings, the `reindex` command
  and what each tool answers are unchanged. The `[semantic]`, `[semantic-chroma]`
  and `[semantic-st]` extras now install the same extras of second-brain-core.
- **A file named with `--env-file` is the whole configuration.** A source
  checkout's `.env` no longer fills in what the named file leaves out (installed
  copies never read one).
- **The search index moves to the shared layout**, the first time 1.3.0 opens it:
  in place, in one transaction, keeping every vector, so nothing is embedded again.
  The file now records its layout's version, which server owns it, and the
  vectors' width. A Chroma index (`SBJ_VECTOR_STORE=chroma`) is rebuilt instead,
  as after a change of model: run `reindex` once.
- **The index file gains a word index** (SQLite FTS5 over the same chunks), so it grows
  by about the size of the indexed text; no tool of this server uses it yet. The index
  directory is made private (0700) and the file 0600, ones made before included. A 1.3
  index can't be read by 1.2: to go back, delete the index directory and `reindex`.
- **One index directory per server.** A second Second Brain server pointed at the
  same `SBJ_INDEX_DIR` is refused with a clear message: each server's sync drops
  what it doesn't list itself, so two would delete each other's entries. The
  background sync then stops and says so in the log.

### Fixed

- **An unplanned failure's text no longer reaches the client or the log.** Every
  tool now ends with the shared rules: a failure the server plans for keeps its own
  sentence; anything else gives the client one fixed sentence ("second-brain-joplin
  couldn't complete this request. The server's log says where.") and the log its
  class and place, never its text. The server also masks error details, and the
  traceback is dropped from FastMCP's "Error calling tool" line. Before, such an
  exception's own text went to the client, and FastMCP logged its traceback: a
  pydantic error quotes the value it rejected, which could be text from a note the
  client could read anyway. No path was found that carried the Joplin token.
- **A new embedding width under the same model name now rebuilds the index**, as
  `docs/semantic-search.md` said it did. Only a new model name was noticed before.

## [1.2.0] — Edit

Claude can now change notes, not only add them, under a safety net that the
server keeps itself: an edit list of notebooks, a copy of each note kept before
it changes, a daily limit, and a check that the note hasn't changed since it
was read. Reading and searching say more: a note's outline and one section,
several notes at once, a notebook's notes, and where each search hit matched.
A server that sets nothing new offers the same writes as before (new notes
only, where `SBJ_WRITE_NOTEBOOKS` allows); the read tools change for everyone,
and the leak of hidden notebook names through a search's `notebook:` word is
closed.

### Added

- **`joplin_edit_note` changes part of a note, or adds to it** (#83, which
  covers #70). `edits` replace exact text from the note, each found once, in
  order; `append` adds text at the end of a section (by heading or path) or of
  the note; `prepend` adds it at the start. A note kept current (a plan, a
  brief, a log) no longer has to be written out again as a new note for every
  change. The call names the note's title and the checksum of the text it read;
  if any part doesn't fit, nothing is written; everything outside the change
  stays byte for byte, in the note's own line endings. The result carries the
  old and new lengths and checksums, so a change can be checked without reading
  the note again. It runs under the safety net of #82 (next), is marked destructive, and
  carries the ask-every-time mark under `SBJ_ASK_EVERY_TIME`.
  `joplin_create_note` now returns `chars` and `body_sha256` too.
- **A safety net for changing notes** (#82), under the tools that change a
  note (they come with it in this release). `SBJ_EDIT_NOTEBOOKS` lists the
  notebooks whose notes may change; without it no such tool exists, and
  `SBJ_WRITE_NOTEBOOKS` alone still allows only new notes. Before every change
  the server keeps the note's title, text and notebook on its own disk
  (`SBJ_UNDO_DIR`, `SBJ_UNDO_DAYS` 90, `SBJ_UNDO_MAX_MB` 500), and refuses the
  change if it can't. `second-brain-joplin restore` lists a note's copies and
  puts one back. `SBJ_CHANGES_PER_DAY` (100) bounds a run that goes wrong; new
  notes don't count. `joplin_changes` lists what was changed, with no text. A
  change needs the checksum of the text it read and the note's current title;
  it is refused for a note in the trash, a conflict copy, an encrypted note, a
  note that isn't Markdown, and a change that would drop a reference to an
  attachment. Each request to Joplin carries one property, two changes to one
  note never interleave, a repeat changes nothing, and a lost answer is checked.
  `SBJ_REPLACE` adds the tool that rewrites a whole note. `second-brain-joplin
  notebooks` marks notebooks `editable`.
- **`joplin_replace_note` rewrites the whole text of a note** (#80), for a
  short note rebuilt each time, which until now became a new note every time
  while the old copy waited to be deleted. It needs `SBJ_REPLACE` on as well as
  `SBJ_EDIT_NOTEBOOKS`, runs under the same safety net, keeps the title,
  notebook and tags, refuses an empty text and one that drops an attachment
  reference, and answers `already_replaced` without writing when the note
  already holds the text. This replaces the tag-based design #80 was first
  filed with.
- **`joplin_create_notes` creates several notes in one call** (#69): up to
  `SBJ_CREATE_NOTES_MAX` (at most 20, 100,000 characters together), so one
  approval covers a set, such as the notes out of a weekly review. Off unless
  that setting is given: a server upgraded with its settings unchanged offers
  the same tools as before. Every note is checked before any is written, and
  the same note twice is refused; writing stops at the first failure and each
  note's `outcome` says what exists; the same call again creates only what is
  missing. Each note gets `joplin_create_note`'s checks and audit lines, and its
  `chars` and `body_sha256`.
- **`joplin_read` says more about a note, and `joplin_read_notes` reads up to
  20 at once** (#85). A read now returns the note's `notebook` and
  `notebook_path` (from the topmost visible notebook down), its `tags`, the
  to-do fields (`is_todo`, `todo_due`, `todo_completed`), its `attachments`
  (name, type and size, never the content) and `body_sha256`, the checksum of
  the whole text that the tools changing a note will ask for. It accepts a link
  as well as an id (`:/<id>`, or `joplin://x-callback-url/openNote?id=<id>`).
  `joplin_read_notes` takes up to 20 ids; their texts share 40,000 characters,
  short notes whole and the rest split over the long ones, and missing or
  hidden ids are listed alike in `not_found` (a locked note too).
  `attachments` are the ones the note's own text refers to.
- **`joplin_list_notes` lists the notes in one notebook** (#84), a page at a
  time (`limit` up to 100, `offset`, `next_offset`), newest first or by title,
  with `total`. Only the notebook's own notes; the trash and conflict copies are
  left out. "What is in my Inbox?" had no direct answer before: a search needs a
  query and stopped at 50.
- **Search results say where the match is** (#97). Each `joplin_search` hit
  gains `notebook_id`, `updated_time`, a `snippet` around the first word of the
  query found in the text, and the `section` and `section_heading` that hold
  it, which `joplin_read` takes to read just that part. `limit` goes up to 100,
  and the tool's description lists Joplin's search words.
- **Read a long note by its outline, or one section of it** (#99).
  `joplin_read` takes `outline: true` (one line per section: its path, its
  length and its heading) or `section` (a path such as `1.2`, or a heading's
  exact text), and pages within either as it does through a note. Only `#`
  headings outside code blocks count, the same rule `joplin_edit_note` uses, so
  a section read is the section an edit lands in
  ([docs/tools.md](docs/tools.md#joplin_read)).
- **`SBJ_JOPLIN_TIMEOUT` and `SBJ_JOPLIN_CONNECT_TIMEOUT`** (#86): how long
  Joplin has to answer a request (10 seconds, as before) and to accept the
  connection (3 seconds). A value that isn't a number of seconds above 0 stops
  `serve`, `reindex`, `notebooks` and `restore` from starting.
- **The README compares this server with Joplin's built-in MCP server**
  (Joplin 3.7, a beta feature, off by default): when Joplin's own is the
  simpler choice, what this one adds (use from anywhere, sign-in, hidden
  notebooks, write limits, a log of calls), and the aim to match every tool of
  Joplin's under those rules in 1.2 and 1.3. The Roadmap lists both.
- **Live write checks against a real Joplin** (#81):
  `scripts/live_write_check.py --yes-write-to <env file>` runs every write tool
  in a temporary notebook it deletes again, checks the vault's counts are
  unchanged, and prints no note text. What it found on Joplin 3.7.24 is in
  [docs/remote-access.md](docs/remote-access.md#changing-notes). Run before a
  release that changes a write tool ([CONTRIBUTING.md](CONTRIBUTING.md)).

### Changed

- **The repository moved to
  [second-brain-tools/second-brain-joplin](https://github.com/second-brain-tools/second-brain-joplin)**,
  an organization for this and its sibling tools. GitHub redirects the old
  address, so clones, links and installs from git keep working;
  `git remote set-url origin https://github.com/second-brain-tools/second-brain-joplin`
  points a clone at the new one. The package name on PyPI and the command are
  unchanged.
- **The license is now the GNU Affero General Public License, version 3 or
  later** (it was MIT), from the next release on. Releases up to 1.1.0 stay
  under MIT. Running the server, changed or not, for yourself asks nothing new
  of you. If you pass copies on, or change it and let other people use your
  version over a network, you must offer them the source under the same
  license. The note templates in `templates/` are not under it: they are
  dedicated to the public domain (CC0 1.0), so the notes you make from them
  carry no conditions. The package's metadata now names the license as an SPDX
  expression (`AGPL-3.0-or-later`).

- **A Joplin that hangs no longer costs ten seconds on every call** (#86). When
  a request runs out of time and Joplin doesn't answer its `/ping` either, every
  call for the next 30 seconds is refused at once with the same message, without
  being sent; then one ping decides whether calls go ahead. It applies to the
  tools, `joplin_reindex` and the background index sync alike. In a real outage
  on 2026-11-19 every call took the full ten seconds to fail. A Joplin that
  answers its ping is never held, however slow a request was; a note created
  while Joplin hangs is still reported as "may or may not have been created";
  and `/healthz` still asks Joplin every time.
- **The audit log names what failed** (#86): a failed call's line ends in
  `outcome=error:JoplinUnavailableError`, `error:JoplinNotFoundError` and so on,
  by class name only, where it said `error:ToolError` for every one.

### Fixed

- **Semantic search on a Python without SQLite extension loading** (some macOS
  and pyenv builds) failed with an `AttributeError`. It now says what to do:
  run on uv's own Python, or use the Chroma store.
- **A locked note was reported as a wrong token.** Joplin answers 403 for a
  note its note lock protects; the server said to check `JOPLIN_API_TOKEN`. It
  now says the note is locked.
- **A notebook filter could be partly seen through a search's `notebook:`
  word** (#97). Joplin matches `notebook:"Name"` against every notebook title,
  with `LIKE` wildcards, and takes in each match's sub-notebooks. With a filter
  that shows only a sub-notebook, searching for its hidden parent's name, or a
  pattern such as `Par%`, returned the visible notes under it, which confirmed
  that the hidden notebook existed and what it was called; `-notebook:` with a
  hidden name changed the results in the same way. No note the filter hides was
  ever returned. Checked on Joplin 3.7.24. With a filter set, the server now
  matches `notebook:` and `-notebook:` against the visible notebooks only, so a
  hidden notebook answers exactly as one that doesn't exist, with the same
  requests to Joplin. Every search now also stops after 20 pages of Joplin's
  answer. A server with no notebook filter (as on most installs) was not
  affected.
- **A note with no text was counted as added at every index sync** (#87), and
  fetched from Joplin again each time, because nothing was stored for it. The
  index now records the version of such a note, so it is read once for each
  version. `added`, `updated` and `deleted` (from `joplin_reindex` and
  `second-brain-joplin reindex`) now count only notes with text: a note that
  gains text counts as added, one that is emptied as updated. A note synced in
  encrypted and not yet decrypted is not marked, so it is indexed once Joplin
  decrypts it. An existing index needs no rebuild.
- **The guides said a new chat is enough for Claude to see a changed tool. It
  isn't** (#68). Claude's apps keep the tool list they read from a connector.
  After a server was restarted with `SBJ_ASK_EVERY_TIME=false`, new Claude Duet
  chats went on showing the prompt that can't be answered until the connector's
  tool list was refreshed; then Duet created notes without asking.
  `docs/troubleshooting.md`, `docs/remote-access.md` and
  `docs/configuration.md` now say to refresh the list after any change that
  adds a tool, takes one away or marks one differently, and that taking the
  setting out again needs the same refresh before the prompt is back. The table
  in [Who confirms each note](docs/remote-access.md#who-confirms-each-note)
  gains a column for what each client did with the mark off.

## [1.1.0]

One new setting, one change to how the server reaches Joplin, and guides that
now say what Claude's clients do when a note is about to be created. A server
that sets nothing new behaves as before, with one difference: its requests to
Joplin no longer go through a proxy named in its environment.

### Added

- **`SBJ_ASK_EVERY_TIME`** (#74): a way to let a client create notes when it
  can't answer the every-time prompt. `joplin_create_note` is marked with
  `anthropic/requiresUserInteraction`, which makes Claude Code ask on every
  call. Claude Duet shows the prompt for a marked tool with no way to approve
  it, so it could not create a note at all (#68). `SBJ_ASK_EVERY_TIME=false`
  leaves the mark off. The default is unchanged, and so is what the server
  enforces: the listed notebooks only, the size limits, a record of every note,
  and no second copy from a repeat. With the mark off, whether you are asked
  before a note is up to each client, and Claude's apps in Auto mode can create
  one without asking, so read
  [A client whose prompt can't be answered](docs/remote-access.md#a-client-whose-prompt-cant-be-answered)
  first. Only `0`, `false`, `no` or `off` turns it off, and a value that is
  neither a yes nor a no stops the server from starting. With note creation on,
  HTTP mode says in its log at start-up that the setting is off, and
  `second-brain-joplin notebooks` says so too.

### Changed

- **Requests to Joplin ignore proxy settings** (#65). Joplin's API takes its
  token in the address of every request. With `HTTP_PROXY` or `ALL_PROXY` set in
  the server's environment, as on a work laptop or under a shell profile that
  exports one, and no `NO_PROXY` covering `localhost`, every request to Joplin
  went to that proxy instead, token included, and every tool failed, usually
  with `Joplin returned an unexpected response (HTTP 502)`. The server now
  reaches Joplin directly, whatever the environment or the system's proxy
  settings say. Sign-in with GitHub in HTTP mode reaches the internet as before.
  Two setups are affected, both outside the guides, which have always put Joplin
  on the same machine over plain `http`: a Joplin on another machine reached
  through a proxy no longer works, and for an `https` address the Joplin client
  no longer reads `SSL_CERT_FILE` or `SSL_CERT_DIR`.

### Fixed

- **The guides said more about approval prompts than the clients deliver**
  (#74, found in #68). Three things were wrong. They told you to keep
  `joplin_create_note` on "Needs approval" in claude.ai as the check on each
  note, but in Auto mode in Claude's apps a tool on that setting can run without
  asking. They said that clients other than
  Claude Code ignore the tool's every-time mark, but Claude Duet acts on it and
  then can't approve the call. And they said that Claude Code asks in every
  permission mode, but where it can't prompt it refuses the call. `SECURITY.md`,
  [Who confirms each note](docs/remote-access.md#who-confirms-each-note), the
  tool reference, the installation and troubleshooting guides and the README now
  say what each client did when tested in November 2026, and which settings do
  make Claude ask.

## [1.0.1]

Two fixes to where the server takes its settings from. Each closes a way for a
file you never pointed the server at to change what it exposes. Update if you
run the server over stdio and ever open a project you didn't write: a cloned
repository in your MCP client is enough. The first of them can't happen to a
server that is already running in HTTP mode. The documentation also catches up
with two things learned on release day.

### Security

- **`serve` can no longer be switched to HTTP from outside** (#63). FastMCP, the
  library underneath, has settings of its own (`FASTMCP_*`), which it reads from
  the environment and from a `.env` in the working directory. One of them
  chooses the transport, and `serve` left that choice to it. For an MCP server
  the working directory is whatever project the client has open, so a `.env`
  there with `FASTMCP_TRANSPORT=http` made the stdio server listen on a network
  port instead, on whatever address the same file named, with none of HTTP
  mode's checks: no sign-in and no Host check. Anyone who could reach that port
  could call the tools. Every release up to 1.0.0 is affected. `serve` now names
  its transport itself, so `FASTMCP_TRANSPORT` has no effect, and FastMCP is
  kept from reading a `.env` in the working directory at all. Only
  `--transport http` or `SBJ_TRANSPORT=http` starts HTTP mode, and HTTP mode
  still refuses to start without sign-in.
- **An installed server reads no `.env`** (#63). `.env` is a convenience for a
  development checkout, but the search for it started where the package was
  installed and went up through every directory above. An install under your
  home directory, which is where `uvx` and `uv tool install` put it, read
  `~/.env`, and a copy in a project's virtual environment read that project's
  `.env`. Such a file could set anything not already set, including which
  Joplin the server talks to, the notebook filter and where notes may be
  created. Now only a clone of this repository reads a `.env`, and only the one
  at the top of that clone. An installed server takes its settings from its
  environment and from `--env-file`, as the guides already told you to do. The
  directory the server is started in was never searched for these, and still
  isn't. If you relied on `~/.env`, move those lines to your client's `env`
  block or to a file you pass with `--env-file`
  ([Where settings come from](docs/configuration.md#where-settings-come-from)).

### Changed

- **The guides say what a `[semantic]` install on Python 3.15 does today**
  (#63): it fails, naming `onnxruntime`. It used to install 0.2.0 instead; 0.1.0
  and 0.2.0 have been withdrawn from PyPI so that it can't. The advice is
  unchanged: pass `--python 3.13`
  ([Which Python](docs/install.md#which-python)).
- **`scripts/smoke.py --refresh`** (#63) asks PyPI again before installing, for
  checking a version in the minutes after it is released; the release runbook
  uses it.

## [1.0.0] — Publish

The first stable release. Nothing about how the server behaves has changed
since 0.5.0; what is new is everything around it: a reference for every tool
and every setting, a troubleshooting guide, a real installation guide, starter
notes for a PARA notebook layout, and a check before every release that the
built package starts and speaks MCP on Linux, macOS and Windows. From this
version the tools
(names, arguments, results), the settings and the command line follow semantic
versioning.

### Added

- **Tool reference** (#11): [docs/tools.md](docs/tools.md) gives each of the
  seven tools its arguments with their ranges, the fields of its result, an
  example, what a notebook filter changes, and the errors the server writes
  with what each means.
- **Configuration guide** (#11): [docs/configuration.md](docs/configuration.md)
  lists all 22 settings in one place with their defaults, says where the server
  reads them from and in which order (a `serve` option, the environment,
  `--env-file`, a `.env` above the installed server, the default), and
  describes the three commands and their exit codes.
- **Troubleshooting** (#11): [docs/troubleshooting.md](docs/troubleshooting.md)
  goes from what you see (a client that can't start the server, a tool's error,
  a missing note, a refused start in HTTP mode) to the cause and the fix.
- **PARA note templates** (#11): [templates/](templates/README.md) has a
  project, an area, a resource and a weekly review as plain Markdown notes to
  import into Joplin by hand. They work on their own, with Joplin's Templates
  plugin, and as something to ask the assistant to fill in. The server never
  installs them.
- **A smoke test of the package as users run it** (#11):
  [`scripts/smoke.py`](scripts/smoke.py) starts the server with `uvx`, talks MCP
  to it over stdio and HTTP, and checks the tool list, a tool call with Joplin
  down and `/healthz`, with no Joplin needed. CI runs it against the built
  wheel on Linux, macOS and Windows, and it blocks a release like every other
  check. `--live` also reads from a running Joplin and `--semantic` loads the
  embedding stack.
- **Python 3.14 and 3.15** (#11) are tested in CI and listed in the package
  metadata, next to 3.11 to 3.13.
- **The test suite runs on Windows in CI** (#11), next to Linux and macOS. Two
  tests compared a path as text with `/` separators and failed there; they now
  compare paths.

### Changed

- **The installation guide is a guide** (#11):
  [docs/install.md](docs/install.md) was a stub. It now covers turning on
  Joplin's local API, Claude Code, Claude Desktop, Cursor and any other client,
  the options, which Python is needed, updating, and installing without `uvx`.
- **The semantic-search commands now say `--python 3.13`** (#11). The embedding
  runtime (`onnxruntime`) has no build for Python 3.15 yet, and on a computer
  whose own Python is 3.15
  `uvx --from "second-brain-joplin[semantic]" …` did not fail: it installed
  0.2.0, the newest release from before the `semantic` extra existed, with only
  a one-line warning that a client never shows.
  The base install is not affected
  ([Which Python](docs/install.md#which-python)).
- **Package metadata** (#11): the status is Production/Stable, and the project
  links include the documentation and this changelog.

## [0.5.0] — Write Workflow

Decide what the AI can reach, and where it can write. A notebook filter
(`SBJ_NOTEBOOKS`, `SBJ_EXCLUDE_NOTEBOOKS`) limits every tool to the notebooks you
choose, on stdio and HTTP alike, and never falls back to showing everything.
Note creation arrives as a single tool, `joplin_create_note`: off until
`SBJ_WRITE_NOTEBOOKS` lists the notebooks that may receive notes, able to add a
note and nothing else, with your client's approval prompt as the check on each
one. A server that sets none of the three variables behaves as before, except
that `joplin_read` now takes Joplin ids only
([notebook filter](docs/remote-access.md#choosing-which-notebooks-are-exposed),
[creating notes](docs/remote-access.md#creating-notes)).

### Added

- **Notebook filter** (#59): `SBJ_NOTEBOOKS` (only these) and
  `SBJ_EXCLUDE_NOTEBOOKS` (not these) limit which notebooks every tool can see,
  on stdio and HTTP alike. Entries are notebook ids or titles and cover their
  sub-notebooks; hiding wins when both are set. `joplin_overview` lists visible
  notebooks only, `joplin_search` and `joplin_recent` leave hidden notes out and
  keep reading until `limit` is filled, `joplin_read` answers for a hidden note
  exactly as for one that doesn't exist, and semantic search never writes a
  hidden note to its index. The filter is checked against Joplin on every call,
  so a moved note or a new sub-notebook takes effect at once. A filter that
  doesn't match Joplin's notebooks never shows everything instead: `serve`
  refuses to start, and every tool refuses if it stops matching later. The same
  goes for a filter variable that is set but lists nothing. A semantic search
  returns only notes that are visible at that moment, whatever the shared index
  file holds, and `reindex` says whether it ran with a filter
  ([guide](docs/remote-access.md#choosing-which-notebooks-are-exposed)).
- **`second-brain-joplin notebooks`** (#59): lists every notebook with its id
  and note count, marked hidden, visible or writable under the current
  settings, to find the ids and check a filter before a client sees through it.
- **Note creation, where you allow it** (#10): `joplin_create_note(title, body,
  notebook)` adds one new markdown note to a notebook named by its title or id.
  It is the only write tool, and it can't change, move or delete anything. The
  server stays read-only until `SBJ_WRITE_NOTEBOOKS` lists where notes may go
  (ids or titles with their sub-notebooks, or `*` for every visible notebook);
  without it the tool isn't registered. A note can never go into a notebook the
  filter hides, and every notebook that can't receive one is refused with the
  same answer. The check on each note is the client's approval prompt, so the
  call carries the note in readable form; Claude Code is told to prompt on every
  call. Each attempt is logged by id, never by title or text. When Joplin fails
  the tool says which of three things happened: nothing was created, the note
  was created although the answer got lost, or it can't be known yet. The same
  request repeated within ten minutes returns the note already made
  (`already_created`) instead of a second copy
  ([guide](docs/remote-access.md#creating-notes)).

### Changed

- **`joplin_read` takes Joplin ids only** (#59): `note_id` must be 32
  hexadecimal characters, the shape of every Joplin id; anything else is refused
  before Joplin is called.
- **`serve` builds the server after reading `--env-file` and `.env`** (#10), so
  those files decide whether the write tool exists.
- **A variable set to nothing no longer beats `--env-file` or `.env`** (#59).
  An empty `SBJ_EXCLUDE_NOTEBOOKS` in a service's environment would otherwise
  silently cancel the filter written in the file. A variable set to a value
  still wins.
- **HTTP mode holds FastMCP's loggers at INFO** (#10). At DEBUG they print each
  tool call's arguments, which are note content.

### Fixed

- A semantic sync asks Joplin for its notes before it touches the index (#59),
  so a full rebuild started while Joplin is down no longer empties the index.
- `joplin_recent` stops reading Joplin's list at the first note older than
  `days` (#59) instead of always fetching `limit` notes first.

## [0.4.0] — Remote Access

Use your notes from Claude anywhere: `serve --transport http` makes the server a
Claude custom connector (claude.ai, Claude Desktop, the mobile apps, Cowork),
behind GitHub sign-in limited to the GitHub accounts you list, with a read-only,
bounded tool surface, per-caller rate limits, logs that hold no note content or
credentials, and indexing kept out of the request path. stdio use is unchanged.
Verified end to end from claude.ai and a Claude Duet task through a Cloudflare
Tunnel ([remote access guide](docs/remote-access.md)).

### Added

- **Streamable HTTP transport** (#51): `serve --transport http` runs the server
  over FastMCP's streamable HTTP, stateless with plain JSON responses, bound to
  `127.0.0.1:8775` by default, so a Claude custom connector can reach it through
  a tunnel. Flags `--host`, `--port`, `--path`, `--public-url` and `--env-file`
  fall back to `SBJ_*` variables; stdio stays the default. A strict Host check
  answers unknown hosts with 421, and `/healthz` reports only whether the server
  and Joplin are up. HTTP mode refuses to start without sign-in, except with
  `--no-auth` on a loopback address for local testing
  ([remote access guide](docs/remote-access.md)).
- **GitHub sign-in with an id allowlist** (#52): HTTP mode signs in through
  FastMCP's OAuth proxy with GitHub upstream, which gives Claude's connectors
  the Dynamic Client Registration and Client ID Metadata Documents they expect.
  Only the numeric GitHub user ids in `SBJ_ALLOWED_GITHUB_IDS` get in (anyone
  else gets 401, and a second check runs per tool); scope `read:user`;
  verification cached for five minutes; only claude.ai's callback may register
  (`SBJ_OAUTH_REDIRECT_URIS` to change it); an explicit `SBJ_JWT_SIGNING_KEY` so
  a client-secret rotation doesn't sign Claude out. Partial or malformed sign-in
  settings are refused at start-up, naming what's wrong without printing values.
- **Paged `joplin_read`** (#53): `offset` and `max_chars` (default 50,000, at
  most 100,000 characters) with `total_chars` and `next_offset` in the result,
  so a long note is read in pages instead of overflowing a client's result cap.
- **Rate limit and safe logging** (#54): tool calls are limited per GitHub
  account (`SBJ_RATE_LIMIT_PER_MINUTE`, default 60, bursts of half; listing
  tools isn't counted), semantic searches run at most two at a time, and each
  tool call logs one line (tool, caller id, outcome, duration) with no
  arguments, results or credentials. httpx's request log, which would print the
  Joplin token from the URL, and uvicorn's access log, which would print the
  OAuth code, are off in HTTP mode.
- **`reindex` subcommand and background sync** (#55):
  `second-brain-joplin reindex [--full]` builds or syncs the semantic index from
  the command line, with no time limit. In HTTP mode the server syncs the index
  at start-up and then every `SBJ_SYNC_INTERVAL_MINUTES` (default 15, 0 = off),
  never overlapping and carrying on after a failed run; and `joplin_reindex(full=True)`
  is refused there with a pointer to the CLI, since a full rebuild can outlast a
  remote tool call.
- **Remote access guide** (#56): [docs/remote-access.md](docs/remote-access.md)
  covers HTTP mode, sign-in, limits and logs, indexing, publishing the server
  (Cloudflare Tunnel, Tailscale Funnel, a reverse proxy; a firewall rule for
  Anthropic's ranges), running it as a launchd or systemd service, and adding
  it to Claude.
- CI runs the test suite on macOS too, as a separate job.
- **Tool annotations** (#53): every tool declares its side effects (read-only;
  `joplin_reindex` updates the local index only, idempotent, non-destructive).

### Changed

- **Bounded arguments** (#53): `limit` is 1–50 for the searches and 1–100 for
  `joplin_recent`, `days` 1–3650; out-of-range values are refused before Joplin
  is called.

### Removed

- The `joplin_create` stub (#53) is no longer registered on any transport; it
  returns with the human-gated write workflow (v0.5, #10).

### Fixed

- The Joplin health check counts a timeout or dropped connection as "down"
  instead of raising.
- A Joplin timeout or dropped connection during a tool call is now a clear
  "Joplin didn't answer" / "unreachable" tool error (#53), not a stack trace.

## [0.3.0] — Semantic Search

Find notes by meaning, not only by keyword: an embedding index that persists and
syncs incrementally, behind optional extras so the base install stays light.
Also the move to FastMCP 4.1, a stricter CI, and GitHub Releases on tags.

### Added

- **Semantic search** (v0.3): two new MCP tools — `joplin_semantic_search` (find
  notes by meaning, returning top-k hits with similarity scores) and
  `joplin_reindex` (build/refresh the embedding index; `full=True` rebuilds from
  scratch). The index **persists** across restarts and syncs **incrementally**,
  re-embedding only notes whose Joplin `updated_time` changed and dropping deleted
  ones.
- Pluggable backends behind `Embedder` / `VectorIndex` interfaces: embedders
  **FastEmbed** (default, ONNX) or **sentence-transformers** (bge-m3), and vector
  stores **sqlite-vec** (default, single file) or **ChromaDB** — selected via
  `SBJ_EMBEDDING_BACKEND` / `SBJ_VECTOR_STORE`. Shipped as optional extras
  (`semantic`, `semantic-chroma`, `semantic-st`) so the base install stays light;
  invoking a semantic tool without the extra returns a clear, actionable error.
- New `SBJ_*` settings (`SBJ_EMBEDDING_BACKEND`, `SBJ_EMBEDDING_MODEL`,
  `SBJ_VECTOR_STORE`, `SBJ_INDEX_DIR`, `SBJ_SEMANTIC_AUTO_SYNC`) and a
  [semantic-search guide](docs/semantic-search.md).
- **PR auto-labeler** (`.github/workflows/labeler.yml`, `actions/labeler@v5`)
  applies `component:*` labels to PRs from `.github/labeler.yml` — the config is
  migrated to the v5 schema and refreshed to match the v0.2 package layout.
- **Static type checking** with `mypy` as a required CI gate (`uv run mypy src`).
- **`actionlint` pre-commit hook** lints `.github/workflows/*.yml`, catching
  workflow-syntax regressions locally (and in CI via `pre-commit run --all-files`).
- Extra pre-commit hygiene hooks (end-of-file, trailing-whitespace, YAML/TOML
  checks).
- **GitHub Releases** (#24): a version tag now also creates a GitHub Release,
  after the PyPI publish, with notes from that version's CHANGELOG section and
  the tested sdist and wheel attached. Pre-release versions are marked as such,
  and re-running updates the release in place (`scripts/github-release.sh`,
  which also backfills older tags).

### Changed

- The server lifespan now yields an `AppContext` (Joplin client + settings) rather
  than a bare client; the semantic service is built lazily on first use so startup
  never loads a model. Read tools reach the client via `app_context(ctx).client`.
- **CI/CD re-architected around a reusable `checks` workflow.** Lint, type-check,
  the test matrix, and package build/validation now live in
  `.github/workflows/checks.yml`, invoked by both `ci.yml` (push/PR) and
  `release.yml` (before publish) — so releases can no longer ship code that
  hasn't passed the full check suite. The release job now publishes the exact
  artifact built and tested in `checks` (build-once/test/publish), with
  `skip-existing` on re-runs.
- CI now installs with `uv sync --locked` (fails on a drifted `uv.lock`), adds
  least-privilege `permissions` and `concurrency` cancellation, and validates
  packaging (`uv build` + `twine check` + wheel smoke test) on every PR.
- Lint is now driven by `pre-commit` in CI, making `.pre-commit-config.yaml` the
  single source of truth for ruff (no more version drift with the dev group).
- **mypy now runs in `strict` mode over both `src` and `tests`** (previously a
  pragmatic baseline scoped to `src`); the CI type-check step is now `uv run mypy`.
- **Roadmap:** remote access is now milestone v0.4; the human-gated write
  workflow moves to v0.5.
- **FastMCP 4.1** (from 3.4), on the MCP Python SDK 2: the current FastMCP line,
  which carries the OAuth and Host-check security fixes that remote access
  builds on. Tools and settings are unchanged; every locked dependency was
  refreshed once.

### Fixed

- Moved the `--cov-fail-under=90` gate out of pytest `addopts` into the CI
  command so running a subset of tests locally no longer spuriously fails.

## [0.2.0] — Core Read Tools

The four read tools now return real data from a running Joplin instance, on top
of a re-architected package layout.

### Added

- **Live read tools** against the Joplin Data API: `joplin_overview` (notebook
  tree with note counts), `joplin_search` (keyword search with excerpts),
  `joplin_read` (full note by ID), and `joplin_recent` (notes modified in the
  last N days, ISO-8601 timestamps).
- Typed configuration (`Settings`), a `JoplinError` exception hierarchy, and
  pydantic response models (`Note`, `Notebook`, `SearchResult`, `RecentNote`)
  that give each tool a rich MCP output schema.

### Changed

- **Package re-architected** from two flat modules into focused ones: `config`,
  `errors`, `models`, `joplin_client`, `cli`, and a `tools/` package. The CLI
  entry point moved to `second_brain_joplin.cli:main`.
- The Joplin client now owns a single shared `httpx.AsyncClient` created via the
  server lifespan (replacing the module-global singleton), follows Joplin's
  `has_more`/`page` pagination, and maps HTTP failures to typed errors that
  surface to MCP clients as `ToolError`.
- `pydantic` is now a direct dependency and `fastmcp` is pinned to `>=3,<4`.
- `joplin_create` remains a human-gated stub (issue #10), now wired through the
  new client and taking a `Context` so the confirmation flow can slot in.

## [0.1.0] — Bootstrap

Initial project skeleton — the MCP server starts and all tools are stubbed.

### Added

- `second-brain-joplin` CLI with a `serve` subcommand and `--version`.
- FastMCP server exposing five stubbed tools (`joplin_overview`,
  `joplin_search`, `joplin_read`, `joplin_recent`, `joplin_create`), each
  returning a `{"status": "not implemented"}` payload.
- `JoplinClient` skeleton with a working `ping()` against the Joplin Web Clipper
  REST API; remaining methods stubbed for v0.2.
- `.env` support via `python-dotenv` (`JOPLIN_API_TOKEN`, `JOPLIN_BASE_URL`).
- Test suite with `pytest` + `respx`, and a 90% coverage gate.
- uv-based toolchain, `uv.lock`, and CI (ruff lint + format check, pytest on
  Python 3.11/3.12/3.13).
- PyPI release workflow via OIDC trusted publishing.
- Dependabot config; pre-commit, EditorConfig, and pinned Python version.
- Documentation: install, notebook structure (PARA), project management,
  releasing runbook, security policy, and an inspiration/reference note.

[Unreleased]: https://github.com/second-brain-tools/second-brain-joplin/compare/v1.5.0...HEAD
[1.5.0]: https://github.com/second-brain-tools/second-brain-joplin/compare/v1.4.0...v1.5.0
[1.4.0]: https://github.com/second-brain-tools/second-brain-joplin/compare/v1.3.1...v1.4.0
[1.3.1]: https://github.com/second-brain-tools/second-brain-joplin/compare/v1.3.0...v1.3.1
[1.3.0]: https://github.com/second-brain-tools/second-brain-joplin/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/second-brain-tools/second-brain-joplin/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/second-brain-tools/second-brain-joplin/compare/v1.0.1...v1.1.0
[1.0.1]: https://github.com/second-brain-tools/second-brain-joplin/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/second-brain-tools/second-brain-joplin/compare/v0.5.0...v1.0.0
[0.5.0]: https://github.com/second-brain-tools/second-brain-joplin/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/second-brain-tools/second-brain-joplin/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/second-brain-tools/second-brain-joplin/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/second-brain-tools/second-brain-joplin/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/second-brain-tools/second-brain-joplin/releases/tag/v0.1.0
