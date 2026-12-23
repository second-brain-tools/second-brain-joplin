# Configuration

Everything is set with environment variables: two for reaching Joplin
(`JOPLIN_*`) and the rest for the server itself (`SBJ_*`). The only one you must
set is `JOPLIN_API_TOKEN`. This page lists all of them, says where the server
reads them from, and describes the command line.

- [Where settings come from](#where-settings-come-from)
- [Joplin](#joplin) · [Notebooks](#notebooks) · [Semantic search](#semantic-search) ·
  [HTTP mode](#http-mode) · [Sign-in](#sign-in)
- [Command line](#command-line)
- [Optional installs](#optional-installs)

## Where settings come from

For each setting the server takes the first of these that gives a value:

1. **A `serve` option** on the command line, for the settings that have one
   (`--transport`, `--host`, `--port`, `--path`, `--public-url`).
2. **The environment** the server was started with. For a local client this is
   the `env` block of the client's MCP configuration
   ([install.md](install.md)).
3. **The file named by `--env-file`**: plain `KEY=value` lines. Use it for a
   server that a service manager starts, and keep it readable by you only
   (`chmod 600`), since it holds the Joplin token.
4. **A `.env` file,** in a development checkout only, and only when no
   `--env-file` is named: a named file is the whole configuration (see below).
5. **The default.**

Things to know:

- **Settings are read when the server starts.** Restart it after a change. In
  Claude Code, `/mcp` reconnects a server. Claude's apps keep the tool list they
  read from a connector, so after a change that adds a tool, takes one away or
  marks one differently, refresh that list as well
  ([troubleshooting](troubleshooting.md#http-mode)).
- **A variable set to nothing doesn't count as set** in step 2, so an empty
  `SBJ_NOTEBOOKS=` exported by a shell can't cancel the filter written in your
  env file. If a filter variable is still empty after every source is read, the
  server refuses to start: "show nothing" and "no filter" are opposite readings
  of it.
- **Remove a variable rather than leave it empty.** Most settings fall back to
  their default when empty, but four don't: an empty `JOPLIN_BASE_URL`,
  `SBJ_EMBEDDING_BACKEND` or `SBJ_VECTOR_STORE` is used as it is and fails, and
  an empty `SBJ_SEMANTIC_AUTO_SYNC` means false.
- **Lists are comma-separated,** and spaces around an entry are ignored. A
  notebook whose title contains a comma has to be named by its id.
- **True or false:** `1`, `true`, `yes` and `on` mean true, in any letter case.
  Anything else means false, except for `SBJ_REPLACE` and
  `SBJ_ASK_EVERY_TIME`. `SBJ_REPLACE` takes only a plain yes or no (`0`,
  `false`, `no`, `off`); it is off when unset or empty, and any other value
  stops the server from starting. `SBJ_ASK_EVERY_TIME` is stricter still, because it
  switches a protection: only `0`, `false`, `no` or `off` turns it off, an empty
  value counts as unset, and any other value stops the server from starting. To
  force it on over an env file that says `false`, set it to `true` in the
  environment: an empty value there doesn't, because a variable set to nothing
  doesn't count as set.
- **`.env` is for development.** Running from a clone of this repository, the
  server reads the `.env` at the top of that clone
  ([CONTRIBUTING.md](../CONTRIBUTING.md#running-the-server-locally)). An
  installed server reads no `.env` at all: not one in the directory it is
  started in, which is whatever project your MCP client has open, and not one in
  a directory above where it is installed, such as `~/.env`. A `.env` can point
  the server at a different Joplin or switch note creation on, so the only
  settings file an installed server reads is the one you name with `--env-file`.
  (Until 1.0.1 an installed server also read a `.env` from any directory above
  its install location.)
- **FastMCP's own settings.** FastMCP, the library this server is built on, has
  `FASTMCP_*` settings of its own, such as its log level. The server lets it
  read those from the environment, never from a `.env` in the working directory,
  and always chooses the transport itself: `FASTMCP_TRANSPORT` has no effect.
  Use `--transport` or `SBJ_TRANSPORT`.

## Joplin

| Variable | Default | |
|---|---|---|
| `JOPLIN_API_TOKEN` | none | **Required.** The token from Joplin Desktop: **Tools → Options → Web Clipper** (on macOS, **Joplin → Settings → Web Clipper**). Without it the server still starts, and a tool that asks Joplin for anything answers that Joplin rejected the request |
| `JOPLIN_BASE_URL` | `http://localhost:41184` | Where Joplin's Web Clipper service listens. Change it only if you changed the port in Joplin |
| `SBJ_JOPLIN_TIMEOUT` | `10` | Seconds Joplin has to answer a request. Raise it if a large search on a slow machine runs out of time |
| `SBJ_JOPLIN_CONNECT_TIMEOUT` | `3` | Seconds to open the connection to Joplin. It is on the same machine, so this takes milliseconds when Joplin is there |

Both timeouts take a number of seconds above 0 (`2.5` works). Empty is the
default; anything else (`0`, `-1`, `ten`) stops `serve`, `reindex`,
`notebooks` and `restore` from starting, with a message naming the variable.

When a request runs out of time, the server asks Joplin's `/ping`, with the same
timeouts. If that gets no answer either, Joplin is taken to be hung: for the next
30 seconds every tool call is refused at once with the same "didn't answer"
message, without asking Joplin. When the 30 seconds are up, the next call pings
first and goes ahead if Joplin answers; calls that come while it waits are still
refused. A Joplin that answers its ping is never held, however slow a request
was. In an outage the first call waits up to twice `SBJ_JOPLIN_TIMEOUT`, and the
calls after it don't wait.
See [Joplin didn't answer](troubleshooting.md#joplin-didnt-answer).

Joplin's API takes the token in the address of each request, which is why Joplin should only ever
be reached on the same machine, and why HTTP mode keeps that address out of its
logs.

Requests to Joplin always go straight to that address. Proxy settings
(`HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, or the system's own on macOS and
Windows) are ignored for them: a proxy would be handed the token, and couldn't
reach the Joplin on your machine anyway.

## Notebooks

These apply to every tool, over stdio and HTTP alike.

| Variable | Default | |
|---|---|---|
| `SBJ_NOTEBOOKS` | none: every notebook | Only these notebooks are visible |
| `SBJ_EXCLUDE_NOTEBOOKS` | none | These notebooks are hidden |
| `SBJ_WRITE_NOTEBOOKS` | none: read-only | New notes may be created in these notebooks. `*` means every visible notebook. Without it `joplin_create_note` doesn't exist |
| `SBJ_EDIT_NOTEBOOKS` | none: no note can be changed | Notes in these notebooks may be changed by the tools that change notes. `*` means every visible notebook. Without it none of those tools exists. It is separate from `SBJ_WRITE_NOTEBOOKS`, which only ever allows a new note |
| `SBJ_CREATE_NOTES_MAX` | `0`: off | With `SBJ_WRITE_NOTEBOOKS`, adds `joplin_create_notes`, which creates up to this many notes (at most 20) in one call, so one approval covers them all. 0 leaves it out. Anything but a whole number from 0 to 20 stops the server from starting |
| `SBJ_MAX_NOTE_CHARS` | `100000` | The longest note the write tools accept, in characters: the text of a new or replaced note, the text an edit leaves, and what one call may carry ([below](#how-long-a-note-may-be)). A whole number from 1000 to 1000000, written without commas; anything else stops the server from starting |
| `SBJ_REPLACE` | `false` | `true` adds `joplin_replace_note`, which rewrites a whole note, to the tools `SBJ_EDIT_NOTEBOOKS` allows. A value that is neither a yes nor a no stops the server from starting |
| `SBJ_ASK_EVERY_TIME` | `true` | The write tools (`joplin_create_note`, `joplin_create_notes`, `joplin_edit_note`, `joplin_replace_note`) are marked to ask Claude's clients to put every call to a person. `false` leaves the mark off, for a client whose prompt for a marked tool can't be answered. Notes can then be created, and with `SBJ_EDIT_NOTEBOOKS` changed, without asking you: read [what you give up](remote-access.md#a-client-whose-prompt-cant-be-answered) first |

- An entry is a notebook's **id or its exact title**, and covers that notebook
  and every notebook under it. Prefer ids: an id survives a rename, and a title
  must belong to one notebook only.
- **Hiding wins.** With both filter variables set, a notebook is visible when
  the first covers it and the second doesn't. A hidden notebook can't be
  written to, whatever `SBJ_WRITE_NOTEBOOKS` lists.
- **A setting that doesn't match Joplin's notebooks is refused,** never read as
  "everything". The server won't start (when Joplin isn't answering at start-up
  it starts, and checks on every call instead; the same goes for a title it can't
  find while some notebooks [aren't decrypted yet](#end-to-end-encryption)). If a notebook is renamed or
  deleted while it runs, a wrong filter makes every tool refuse, a wrong
  `SBJ_WRITE_NOTEBOOKS` makes note creation refuse, and a wrong
  `SBJ_EDIT_NOTEBOOKS` makes the tools that change notes refuse, until the
  setting is fixed.
- `second-brain-joplin notebooks` lists every notebook with its id and shows
  what your settings make of it ([below](#second-brain-joplin-notebooks)).

### How long a note may be

`SBJ_MAX_NOTE_CHARS` is one limit, used everywhere a write tool checks a length:

- `joplin_create_note`: the note's text.
- `joplin_create_notes`: the text of all the notes in the call together.
- `joplin_replace_note`: the new text.
- `joplin_edit_note`: the text the note would hold after the change, and the
  text in the call itself (every `old`, `new`, `append` and `prepend`
  together).

A refusal names the limit and writes nothing, and each tool's description
names the limit in force, so a client knows it before it calls.

What one call may carry follows the setting too, rather than staying at
100,000. `joplin_create_note` and `joplin_replace_note` always carry the whole
note, so a fixed limit per call would make a raised setting do nothing for
them, and two limits would be harder to reason about than one. Before raising
it, think about your client: it has its own practical ceiling on a tool call,
and a long note can still be changed in several small edits.

The read tools don't change. One page of `joplin_read` is at most 100,000
characters (`max_chars`), so a longer note is read in pages: call again with
`offset` set to `next_offset` until it is null, and the joined pages have the
note's `body_sha256`. Or read its `outline`, then one `section`. A note written
in Joplin itself can be any length; this setting only limits what the write
tools put there.

The rules in full:
[Choosing which notebooks are exposed](remote-access.md#choosing-which-notebooks-are-exposed),
[Creating notes](remote-access.md#creating-notes) and
[Changing notes](remote-access.md#changing-notes).

## End-to-end encryption

Joplin can encrypt what it syncs. The server never sees the encryption password
and has no setting for it: it reads what Joplin on its own machine has decrypted.
So that Joplin needs the master password, and has to be unlocked again after
anything that makes it forget it.

- **Name notebooks by id.** Joplin encrypts titles too. Until it has decrypted the
  notebooks, a setting that names a title can't be checked, so every tool that
  depends on it refuses. Ids are never encrypted. A server that starts in that
  state logs a warning and checks on every call.
- **A note that isn't decrypted yet is never shown as empty.** Reading or changing
  it is refused with a message that says why. Lists and searches leave it out and
  count it in `not_decrypted` ([tools.md](tools.md)), and the semantic index takes
  it in at a later sync.
- **A new note is saved even when Joplin may be locked,** and comes back with a
  `warning`: Joplin doesn't sync a note it can't encrypt.
- **To watch for it,** `/healthz` gives the same count in
  [HTTP mode](remote-access.md#how-it-behaves).
- **The copies on this machine aren't encrypted.** Encryption covers what Joplin
  syncs. Joplin's own database, the semantic index and the copies kept before a
  change are readable on the server's disk; use disk encryption for those.

**What the warning can't see.** Joplin's API doesn't say whether it is locked, so
the server goes by the notes: any that aren't decrypted yet mean Joplin may be
locked. A locked Joplin that holds none gives no warning. That happens when
encryption is turned on from another device while the server's Joplin has only
readable notes: its sync then stops before it receives an encrypted one. So give
the server's Joplin the password as soon as you turn encryption on, and check that
it syncs. This was checked with the Joplin 3.7.1 terminal app in December 2026.
Joplin Desktop wasn't tested.

## Changing notes

With `SBJ_EDIT_NOTEBOOKS` set, the server keeps a copy of a note before every
change and limits how many changes it makes in a day
([what protects a change](remote-access.md#changing-notes)).

| Variable | Default | |
|---|---|---|
| `SBJ_UNDO_DIR` | `$XDG_DATA_HOME/second-brain-joplin/undo`, else `~/.local/share/second-brain-joplin/undo` | Where the kept copies go, one file per change, readable only by the user the server runs as |
| `SBJ_UNDO_DAYS` | `90` | How many days a copy is kept at least; older ones are removed at the next change the server applies |
| `SBJ_UNDO_MAX_MB` | `500` | The most the copies may take on disk; past it the oldest go first, never one from the last day |
| `SBJ_CHANGES_PER_DAY` | `100` | The most changes in one day, all tools and restores together; a change counts unless it is known to have failed. New notes don't count. It resets at the server's local midnight |

Each is a whole number of at least 1; anything else stops the commands from
starting. The copies can't be switched off: they are what makes a change safe
to allow. A copy holds the note's title, text and notebook as they were, so
the folder holds note text, like the semantic index.

## Semantic search

These matter only with the `[semantic]` install
([semantic-search.md](semantic-search.md)).

| Variable | Default | |
|---|---|---|
| `SBJ_EMBEDDING_BACKEND` | `fastembed` | `fastembed`, or `sentence-transformers` (needs the `[semantic-st]` install too) |
| `SBJ_EMBEDDING_MODEL` | the backend's default | A model id. The defaults are `BAAI/bge-small-en-v1.5` for FastEmbed and `BAAI/bge-m3` for sentence-transformers |
| `SBJ_VECTOR_STORE` | `sqlite-vec` | `sqlite-vec`, or `chroma` (needs the `[semantic-chroma]` install too) |
| `SBJ_INDEX_DIR` | `~/.local/share/second-brain-joplin/index` | Where the index is kept. With `XDG_DATA_HOME` set, the default is `$XDG_DATA_HOME/second-brain-joplin/index`. On Windows `~` is your user folder, so the default is `C:\Users\<you>\.local\share\second-brain-joplin\index` |
| `SBJ_SEMANTIC_AUTO_SYNC` | `true` | Bring the index up to date before each semantic search. With `false`, a search doesn't sync first: the index changes when you call `joplin_reindex` or run the `reindex` command, and in HTTP mode also at each background sync (`SBJ_SYNC_INTERVAL_MINUTES`) |

- **Changing the model rebuilds the index** at the next sync, without being
  asked.
- **The index holds text from your notes,** unencrypted. Treat the directory as
  you treat the notes ([SECURITY.md](../SECURITY.md#semantic-search)).
- **Every server and command that shares an index directory shares the index.**
  Run `second-brain-joplin reindex` with the same settings as the server
  (`--env-file`), or it indexes notes the server's filter hides.

## HTTP mode

These matter only for `serve --transport http`
([remote-access.md](remote-access.md)).

| Variable | Option | Default | |
|---|---|---|---|
| `SBJ_TRANSPORT` | `--transport` | `stdio` | `stdio` for a client on the same machine, `http` for a Claude custom connector |
| `SBJ_HOST` | `--host` | `127.0.0.1` | The address to listen on. Keep it on loopback and let a tunnel or reverse proxy publish it |
| `SBJ_PORT` | `--port` | `8775` | 1 to 65535 |
| `SBJ_HTTP_PATH` | `--path` | `/mcp` | The path of the MCP endpoint; it must start with `/` |
| `SBJ_PUBLIC_URL` | `--public-url` | none | The server's public origin, such as `https://joplin.example.com`: `https`, no path. Sign-in requires it |
| `SBJ_RATE_LIMIT_PER_MINUTE` | | `60` | Tool calls per minute for each signed-in account, with bursts of half that. `0` turns the limit off |
| `SBJ_SYNC_INTERVAL_MINUTES` | | `15` | Minutes between background syncs of the semantic index. `0` turns them off |

There is no variable for `--no-auth`. Running without sign-in has to be visible
on the command line, and is accepted only on a loopback address with no public
URL ([Start-up refusals](remote-access.md#start-up-refusals)). A setting the
server can't use (a port that isn't a number, a public URL with a path, sign-in
half configured) stops it from starting, with a message that names the setting;
[troubleshooting.md](troubleshooting.md#http-mode) lists them.

## Sign-in

HTTP mode signs you in with GitHub and lets in only the accounts you list. Set
the first four together or not at all
([Sign-in](remote-access.md#sign-in)).

| Variable | Default | |
|---|---|---|
| `SBJ_GITHUB_CLIENT_ID` | none | The client id of your GitHub OAuth App |
| `SBJ_GITHUB_CLIENT_SECRET` | none | Its client secret |
| `SBJ_JWT_SIGNING_KEY` | none | At least 32 characters, for example from `openssl rand -base64 32`. Changing it signs every client out |
| `SBJ_ALLOWED_GITHUB_IDS` | none | The numeric GitHub user ids allowed in, separated by commas or spaces. Ids, not logins: `https://api.github.com/users/<login>` shows yours |
| `SBJ_OAUTH_REDIRECT_URIS` | `https://claude.ai/api/mcp/auth_callback` | The OAuth clients allowed to register, as `https` addresses separated by commas or spaces. The default admits claude.ai only |

## Command line

```
second-brain-joplin [--version] <command> [options]
```

Run with no command it prints its help. It exits with `0` on success, `2` when
it refuses a configuration (the message says what to fix), and `1` when Joplin
or the semantic install is the problem.

### `second-brain-joplin serve`

Starts the MCP server. This is the command an MCP client runs.

| Option | |
|---|---|
| `--transport {stdio,http}` | `stdio` (default) or `http` |
| `--host`, `--port`, `--path`, `--public-url` | HTTP mode: see the table [above](#http-mode). Given with stdio, they are refused |
| `--no-auth` | HTTP mode without sign-in, on loopback only, for a local test |
| `--env-file PATH` | Read settings from this file first. A missing file is an error |

### `second-brain-joplin reindex`

Builds or updates the semantic index from the command line, with no time limit.
Use it for the first build and for a full rebuild. It needs the `[semantic]`
install and Joplin running.

| Option | |
|---|---|
| `--full` | Throw the index away and embed every note again |
| `--env-file PATH` | Read settings from this file first |

It prints what changed, and whether a notebook filter was in force:

```
added=158 updated=0 deleted=0 total=158 model=BAAI/bge-small-en-v1.5
Notebook filter: not set; every note is indexed. If the server has one, run this with the server's --env-file.
```

### `second-brain-joplin notebooks`

Lists every notebook with its id and note count, marked `hidden`, `visible`,
`writable`, `editable` or `writable+editable` under the settings it was run with. Use it to find the ids for the
notebook settings, and to check them before a client sees through them. It needs
Joplin running.

| Option | |
|---|---|
| `--env-file PATH` | Read settings from this file first |

```
Notebook filter: 3 of 4 notebooks visible.
Note creation: allowed in the 1 marked writable.
Changing notes: off (SBJ_EDIT_NOTEBOOKS is not set).
writable  c7d1e5a09b3f4c2d8e6f1a0b9c8d7e6f  Inbox (4)
hidden    5a1f0c2e9b7d4f63a8e1c0d2b4f6a7c9  Journal (212)
visible   9c40d1e7a3b24f58b6c9e0f1a2d3b4c5  Work (57)
visible   0b7e3f9a1c2d4e5f8a7b6c5d4e3f2a1b    Projects (31)
```

With `SBJ_EDIT_NOTEBOOKS` set, the `Changing notes:` line says where notes may be changed
(`Changing notes: allowed in the 2 marked editable.`), and a notebook that takes
both new notes and changes is marked `writable+editable`.

A notebook Joplin hasn't decrypted yet is marked `[not decrypted yet]`.

It lists hidden notebooks too, because this is your own terminal. When the
settings don't match Joplin's notebooks, it still prints the tree, with `?` for
each mark, and then says which entry is wrong. With `SBJ_ASK_EVERY_TIME=false`
and note creation on, a line after `Note creation:` says so:
`Asking before each note: left to the client (SBJ_ASK_EVERY_TIME is off).`
With `SBJ_MAX_NOTE_CHARS` set to anything but the default and a write tool on,
a line after `Changing notes:` says the limit:
`Longest note the write tools accept: 250,000 characters (SBJ_MAX_NOTE_CHARS; the default is 100,000).`
`serve` in HTTP mode logs the same at start-up.

### `second-brain-joplin restore`

Lists the copies the server kept of a note before changing it, or puts one back.

| Option | |
|---|---|
| `NOTE_ID` | The note's 32-character id |
| `--pick N` | Put copy N of the list back: its text, and its title if that changed |
| `--force` | Restore even if the copy doesn't refer to an attachment the note has now |
| `--env-file PATH` | Read settings from this file first (`SBJ_UNDO_DIR` above all) |

```
Kept copies of 4be0a1c2d3e4f5061728394a5b6c7d8e, newest first (in /home/me/.local/share/second-brain-joplin/undo):
    1  2026-11-22 10:14:03  before joplin_edit_note     1904 characters  (applied)
    2  2026-11-21 18:02:41  before joplin_edit_note     1873 characters  (applied)
Put one back with --pick N.
```

It never shows a copy's text. A restore is kept as a change of its own, so the
text it replaced can be put back the same way. It runs only on the server's
machine, as an operator's command: no tool can restore. The daily limit
doesn't stop a restore, but a restore counts toward it. It refuses a note in the trash, a conflict copy, an encrypted
note and one that isn't Markdown, like every change. Without `--force` it also
refuses a copy that would drop a reference to an attachment the note has now,
because Joplin deletes an attachment no note refers to.

## Optional installs

The base install has every tool except semantic search, which comes as
optional extras, so that the base stays small:

| Extra | Adds | For |
|---|---|---|
| `semantic` | FastEmbed and sqlite-vec | Semantic search with the default stack |
| `semantic-st` | sentence-transformers | The `bge-m3` model; install together with `semantic` and set `SBJ_EMBEDDING_BACKEND=sentence-transformers` |
| `semantic-chroma` | ChromaDB | A Chroma index; install together with `semantic` and set `SBJ_VECTOR_STORE=chroma` |

With `uvx`, name the extra in `--from`:

```bash
uvx --python 3.13 --from "second-brain-joplin[semantic]" second-brain-joplin serve
```

`--python 3.13` is there on purpose: see
[Which Python](install.md#which-python).
