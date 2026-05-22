# mygit

`mygit` is an educational Git-like version control tool written in Python. It implements the local repository workflow from scratch so you can inspect how content-addressed objects, an index, commits, refs, diffs, and checkout fit together.

## Features

- `mygit init`
- `mygit add <paths...>`
- `mygit status`
- `mygit commit -m "message"`
- `mygit log`
- `mygit show <object-id>`
- `mygit cat-file <object-id>`
- `mygit diff`
- `mygit diff --cached`
- `mygit checkout <commit-id>`
- `mygit remote add <name> <path>`
- `mygit push <remote|path> [branch]`

## Project layout

- `src/mygit/cli.py` — CLI entrypoint and command dispatch
- `src/mygit/repository.py` — repository discovery and initialization
- `src/mygit/objects.py` — blob/tree/commit storage and parsing
- `src/mygit/index.py` — JSON staging index and tree building
- `src/mygit/refs.py` — `HEAD` and ref updates
- `src/mygit/status.py` — staged, unstaged, and untracked detection
- `src/mygit/diffing.py` — unified diffs
- `src/mygit/checkout.py` — safe commit checkout
- `tests/` — pytest coverage for the core workflow

## Repository internals

Initialized repositories contain a `.mygit/` directory with:

- `objects/` — loose objects stored by SHA-1 content hash
- `refs/heads/main` — the `main` branch ref (stores the current commit id)
- `HEAD` — symbolic ref to `refs/heads/main` (or a detached commit id)
- `index` — JSON staging area
- `config` — minimal repository metadata

Supported object types:

- `blob` — file contents
- `tree` — directory snapshot
- `commit` — root tree, parent, author, timestamp, message

## Diagrams

High-level data flow:

```mermaid
flowchart TD
  WT[Working tree files] -->|mygit add| IDX[".mygit/index"]
  IDX -->|mygit commit| OBJ[".mygit/objects/"]
  OBJ -->|write commit object| REF[".mygit/refs/heads/main"]
  HEAD[".mygit/HEAD"] --> REF
  IDX -->|mygit diff| WT
  REF -->|"mygit log/show"| OBJ
  IDX -->|"mygit diff --cached"| OBJ
```

`mygit init`:

```mermaid
flowchart TD
  A[mygit init] --> B["create .mygit/"]
  B --> C["mkdir objects/"]
  B --> D["mkdir refs/heads/"]
  B --> E["write HEAD = ref: refs/heads/main"]
  B --> F["create refs/heads/main (empty)"]
  B --> G["write index (JSON)"]
  B --> H["write config (JSON)"]
```

`mygit add <paths...>`:

```mermaid
flowchart TD
  A["mygit add"] --> B[expand paths to worktree files]
  B --> C[read file bytes]
  C --> D["compute object id (SHA-1)"]
  D --> E["write blob to .mygit/objects/ if missing"]
  E --> F["update .mygit/index entry"]
```

`mygit status`:

```mermaid
flowchart TD
  A[mygit status] --> B["load .mygit/index"]
  B --> C[resolve HEAD commit id]
  C --> D["build HEAD snapshot (tree to paths)"]
  D --> E[snapshot working tree]
  E --> F[compare: HEAD vs index vs working tree]
  F --> G[print staged / unstaged / untracked]
```

`mygit commit -m "..."`:

```mermaid
flowchart TD
  A["mygit commit -m"] --> B["load .mygit/index"]
  B --> C["build and write tree objects"]
  C --> D["resolve HEAD (parent)"]
  D --> E[write commit object]
  E --> F["update refs/heads/main"]
```

`mygit log`:

```mermaid
flowchart TD
  A[mygit log] --> B[resolve HEAD]
  B --> C[read commit object]
  C --> D[print commit]
  D --> E{parent?}
  E -->|yes| C
  E -->|no| Z[done]
```

`mygit show <object-id>`:

```mermaid
flowchart TD
  A["mygit show"] --> B[read object by id]
  B --> C{type?}
  C -->|commit| D[parse and print commit fields]
  C -->|tree| E[parse and list entries]
  C -->|blob| F[print bytes as text]
```

`mygit cat-file <object-id>`:

```mermaid
flowchart TD
  A["mygit cat-file"] --> B[read object by id]
  B --> C[print type]
  C --> D[print raw payload]
```

`mygit diff` (working tree vs index):

```mermaid
flowchart TD
  A[mygit diff] --> B["load .mygit/index"]
  B --> C[for each index entry]
  C --> D["read staged blob from objects/"]
  D --> E[read current file from working tree]
  E --> F[unified diff if different]
```

`mygit diff --cached` (index vs HEAD):

```mermaid
flowchart TD
  A["mygit diff --cached"] --> B["load .mygit/index"]
  B --> C[resolve HEAD commit id]
  C --> D["build HEAD snapshot (tree to paths)"]
  D --> E[for each index entry]
  E --> F["read HEAD version (if any)"]
  E --> G[read staged blob]
  F --> H[unified diff if different]
  G --> H
```

`mygit checkout <commit-id>`:

```mermaid
flowchart TD
  A["mygit checkout"] --> B[get_status]
  B --> C{staged or unstaged changes?}
  C -->|yes| X[error]
  C -->|no| D[read commit object]
  D --> E["build target snapshot (tree to paths)"]
  E --> F[delete files not in target]
  E --> G[write target files]
  G --> H["rewrite .mygit/index from target"]
  H --> I[detach HEAD to commit id]
```

`mygit remote add <name> <path>`:

```mermaid
flowchart TD
  A["mygit remote add"] --> B["load .mygit/config"]
  B --> C["set config.remotes[name] = absolute path"]
  C --> D["write .mygit/config"]
```

`mygit push <remote|path> [branch]`:

```mermaid
flowchart TD
  A["mygit push"] --> B["resolve remote to a directory"]
  B --> C{remote has .mygit/?}
  C -->|no| D["init remote .mygit/"]
  C -->|yes| E[use existing remote]
  D --> F["copy objects/ (missing only)"]
  E --> F
  F --> G["update refs/heads/<branch>"]
  G --> H["set HEAD -> refs/heads/<branch>"]
```

## Getting started

Install an editable `mygit` script (recommended):

```bash
python3 -m pip install -e .
mygit --help
```

Run without installing:

```bash
PYTHONPATH=src python3 -m mygit.cli --help
```

Basic workflow (use a new directory, since `init` creates `.mygit/` in the current directory):

```bash
mkdir demo-repo
cd demo-repo
MYGIT_AUTHOR="Your Name <you@example.com>" mygit init

printf 'hello\n' > hello.txt
mygit status
mygit add hello.txt
mygit commit -m "first commit"

printf 'hello world\n' > hello.txt
mygit diff
mygit add hello.txt
mygit commit -m "second commit"
mygit log
```

## Running tests

```bash
python3 -m pytest tests
```

## Publishing (git push)

`mygit` supports pushing to a remote on the local filesystem (a directory that will contain a `.mygit/`).

```bash
mkdir remote-repo
mygit remote add origin ./remote-repo
mygit push origin main
```

To publish this project to GitHub/GitLab, use Git:

```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin <repo-url>
git push -u origin main
```

## Current limitations

This is intentionally local and educational. It does not support merging, rebasing, cloning, or full Git index/packfile behavior. Remotes are local-path only (no SSH/HTTP protocols). `init` currently initializes the current directory rather than accepting a target path.
