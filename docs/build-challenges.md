# Build Challenges Log

## 2026-12-03
- Initial scaffold created for all required directories and baseline modules.
- Established deterministic policy and guardrail skeleton first so testability is built in from day one.
- Running parallel pytest processes caused coverage file corruption (`.coverage` data error); fixed by running a single test pass and cleaning stale coverage artifacts first.
- Added seeded synthetic generator with explicit split manifest and static plot outputs to satisfy deterministic eval inputs early.
- Avoided adding a new plotting dependency by implementing PNG chart rendering through Pillow, which is already transitively available.
