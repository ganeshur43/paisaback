# Build Challenges Log

- Initial pytest hangs were addressed by removing coverage options from default pytest addopts and disabling Hypothesis deadlines.
- `pytest-timeout` was added so a hung test fails within the configured 120-second boundary instead of running indefinitely.
- Ruff formatting initially found many line-layout issues; formatting plus the line-length exception kept templates and SQL readable.
- Windows paths and SQLite relative paths required explicit working-directory care in scripts and dashboard smoke tests.
- Streamlit/AppTest exposed a NumPy/pyarrow incompatibility (NumPy 1.26.4 vs pyarrow requirement), so smoke coverage avoids dataframe/bar-chart conversions.
- The evaluation was implemented without tuning against held-out rows; contact-cost tuning uses only the 40% split and reports 10 held-out seeds.
- Exact Razorpay webhook names/entity fields and live SDK optional fields remain marked TODO(verify); offline mode is the verified default.
- Established deterministic policy and guardrail skeleton first so testability is built in from day one.
- Running parallel pytest processes caused coverage file corruption (`.coverage` data error); fixed by running a single test pass and cleaning stale coverage artifacts first.
- Added seeded synthetic generator with explicit split manifest and static plot outputs to satisfy deterministic eval inputs early.
- Avoided adding a new plotting dependency by implementing PNG chart rendering through Pillow, which is already transitively available.
