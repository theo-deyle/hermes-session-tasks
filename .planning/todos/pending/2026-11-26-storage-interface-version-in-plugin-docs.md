---
created: 2026-11-26T04:30:00Z
title: Storage interface version in the plugin docs
area: docs
severity: minor
files: [README.md, plugin/README.md, plugin/session_tasks/session_reader.py]
---

## Problem

These three files say that the storage interface starts in Hermes v0.24: `README.md` (line 10), `plugin/README.md` (line 10) and the docstring of `plugin/session_tasks/session_reader.py`.

`git ls-tree` of the Hermes tags shows that `persistence_assembly.py` is absent in v0.23.2 and present in v0.23.3 and v0.23.4. The interface starts in v0.23.3.

## Solution

Correct the three files in the next plugin release (Phase 9). That release carries the version step and the deploy.

- `plugin/` files are part of the installed plugin, so a change there needs a version bump and a deploy. Phase 8 runs neither.
- `tests/test_docs.py` requires `README.md` to start with `plugin/README.md`. Change both files in the same commit.
