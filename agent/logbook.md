# Logbook

## 2026-12-23 · Restructure to src/ and first spec drafts

**Decisions (human)**
- Restructure before adding features. Existing scripts are replaced only after asking, with no backup.
- Exports stay in a single file. Senses such as antennae are written by the student, not included in the template.
- Snake will be rebuilt from chapters 5 and 6 of the book.

**Findings**
- PyQt5 5.15.12 crashes on Windows when a `QApplication` is created, because the only Qt build there is 5.15.2. 5.15.11 works, so the version is capped in `pyproject.toml`.
- `.venv` was running a regular installed copy of rlpp, not this folder. It is now an editable install.
- The state x event table exposed two bugs in the Stamp tool. A test confirmed that sprites with the same filename overwrite each other when saved.
- Chapters 7 and 8 have students call `update_position()` themselves, so the template must not call `update()` for every object.

**Checks**
- Exported scripts were byte-identical before and after the move.

**Approval (human)**
- Dossier, data definitions, module guide and backlog approved, with the three answers in dossier §10: relative sprite paths, declining writes nothing, and one question for both RL files.
