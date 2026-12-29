# Backlog

**Status: approved on 2026-12-23.**

| Task | Outcome | Requirements | Depends on | State |
|---|---|---|---|---|
| RLPP-01 | The package installs from `src/` with every resource, and tests protect today's behaviour | NFR-01, NFR-02 | – | done |
| RLPP-02 | The code is split into the modules of the module guide, with no change for the user | – | RLPP-01 | done |
| RLPP-03 | Two sprites with the same filename no longer overwrite each other, folders with accents work, projects can be moved, and adding a sprite no longer writes a copy next to the original | R-04, R-11 | RLPP-02 | done |
| RLPP-04 | Every bold cell in the DD-07 tables behaves sensibly | R-03 | RLPP-02 | proposed |
| RLPP-05 | The Export menu writes the script, and asks before replacing one | R-08, R-09, R-10 | RLPP-02 | done |
| RLPP-06 | Snake from the book runs and learns, in `examples/snake` | R-12 | RLPP-03, RLPP-05 | done |
| RLPP-07 | A second Snake senses how much free space each move leaves, compared with the first | G-03 | RLPP-06 | done |
| RLPP-11 | A third Snake can fill the whole board | G-03 | RLPP-07 | done |
| RLPP-12 | Flappy Bird runs and learns, with the pipes as a compound (PIPES) | G-03 | RLPP-05 | done |
| RLPP-13 | Breakout runs and learns, with blocks that change color as they lose strength | G-03 | RLPP-05 | done |
| RLPP-08 | New and Load work in the File menu | R-13 | RLPP-02 | proposed |
| RLPP-10 | The designer runs on Qt 6 (PySide6) | NFR-01 | RLPP-02 | done |
| RLPP-09 | An agent can use a model served by LM Studio as its brain | G-05 | RLPP-06 | done |
