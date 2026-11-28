# Reinvented Wheels Verification (`is-my-code-shit` — `wheels` mode)

Use this after a default roast (or directly with `is-my-code-shit wheels <repo> [modules/functions]`) when you suspect hand-written functions re-implement an established library and want proof they agree before replacing them.

## Boundaries

- **Read-only on the user's checkout.** Clone into `T=$(mktemp -d)` (`git clone --no-hardlinks <repo> "$T/repo"`). Never run the repo's entry points, services, or `setup.py`.
- **Synthetic input only.** Always use fixed-seed synthetic data. Before importing any candidate module, read its top-level statements: if top-level code reads real data paths, `os.environ` data vars (`DATASET_*`, `*_DATA*`, `*_ROOT`), or the network, mark it **not compared** with the reason and do not import it. Clear data-related env vars in the script's environment.
- **Isolated temp environment.** Run all installs and scripts with `HOME=$T/home`, `XDG_CACHE_HOME=$T/home/.cache`, `XDG_CONFIG_HOME=$T/home/.config`, `UV_CACHE_DIR=$T/uv-cache`, `UV_PYTHON_INSTALL_DIR=$T/python`. Install locked deps into `$T/venv` (`uv sync --frozen --no-install-project` or `pip install -r`) before adding comparison libraries. Never install onto the system or write to real `~`. Remove `$T/venv`, `$T/python`, `$T/home`, and caches when done.
- **Web:** Official docs, package indexes, and issue trackers only. Never paste private code into searches.

## Steps

1. **Pick candidates by function** (from arguments, an earlier roast, or scanning for generic utilities: stats/metrics, resampling, file parsers, caching, HTTP, queues, validation). Describe each in one plain sentence without project jargon.
2. **Check ready-made options.** Standard library first, then already-installed dependencies, then established packages. Verify in official docs (note version and date) and check the issue tracker for known bugs in that version against the repo's supported runtime.
   - Preference ladder: `not needed → change habit → use as is → configure → extend → keep our own`.
3. **Compare on identical seeded synthetic input.**
   Write one script in `$T` that imports candidates cleanly (parent dir on `sys.path`, never the package dir itself) and tests edge cases (empty, ties, NaNs, single class/item, uneven spacing/shapes).
   - Fix coordinate/axis conventions in the script *before* running; never tweak them afterwards to force agreement.
   - Check **shape → dtype → NaN mask → values** (`numpy.allclose(ours, library, rtol=..., atol=..., equal_nan=True)`).
   - Standard tolerances (state both `rtol` and `atol`):
     | Case | Rule |
     |---|---|
     | Same definition (`float64`) | `rtol=1e-12, atol=1e-12` |
     | Same definition (`float32`) | `rtol=1e-6, atol=1e-6` |
     | Decisions / counts / routing | Exact match |
     | Same objective, different solver | `rtol=1e-4, atol=1e-4` |
     | Stochastic / different RNG | Difference within single-version spread across seeds |
   - Any mismatch beyond tolerance: determine which side is wrong. A bug in ours is a finding; a library limitation/bug is a valid reason to keep ours (record the failing input).
4. **Report one table** (per function):
   `Function | Ready-made option & version | Agreement (tolerance + numbers) | Replacement cost (deps/recompute/lines) | Recommendation`
   - Valid reasons to **keep**: no library has it, library is wrong/missing a required constraint (with evidence), wrong granularity, blocking version bug, or a heavy new dependency for <15 lines. *"It works"* is not a reason.
   - Save the comparison script and full output in `$T/notes` and give the user the path.
5. **Only if the user asks to replace:**
   On a fresh clone and branch `ai/wheels-<YYYYMMDD>` (never `main`, private repos only without explicit permission), replace the chosen functions, keep the old implementation temporarily as a regression test helper (`tests/legacy_<name>.py`) verifying agreement on the step-3 synthetic cases, run the repo's test suite, and open one PR.
