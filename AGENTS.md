# Repository Guidelines

## Project structure

Start with `.ruleset/registry/` for routing decisions, brand membership and reviewed exceptions. `tools/classify.py` reads those files and the upstream snapshots in `.ruleset/cache/` to generate `.ruleset/canonical/`. `tools/build.py` renders subscriptions for eight clients, including `Mihomo/`, `Loon/` and `sing-box/`.

`DNS/` and `Geo/` hold published resources. Add source images directly under `icons/`. Edit `tools/docs.py` for generated READMEs and `docs/PIPELINE.md`. The quality report comes from `tools/quality_report.py`.

## Build and verify

Run commands from the repository root. CI uses Python 3.12. Create a virtual environment and install the pinned dependencies with `python -m pip install -r tools/requirements.txt`.

- For classification changes, set `RULESET_DLC_DIR` to `.ruleset/cache/v2fly` and run `python tools/classify.py`.
- `python tools/build.py --offline` rebuilds subscriptions using saved snapshots. Set `MIHOMO_BIN` and `SING_BOX_BIN` to the compiler executables.
- `python tools/geo.py` rebuilds GeoSite and can download updated databases. Run it after changing subscription contents.
- `python tools/verify.py` checks generated artifacts, routing, blocking exceptions and Geo data. Run `git diff --check` before committing.

## Coding style and naming

Use four spaces and `snake_case` for Python functions and variables. Keep registry JSON in UTF-8 with two-space indentation. Use lowercase domains and specify `exact` or `suffix` explicitly. Name brand bundles `Google` or `Apple` without an `All` suffix. Preserve spaces in product names such as `Google AI`.

## Testing

Place `unittest` cases in `tools/test_*.py` and name methods `test_*`. Run `python -m unittest discover -s tools -p "test_*.py"`. For a routing change, test a matching host and a nearby host that must remain unaffected. Check that `Business Allow` still takes precedence when placed before `Ads`.

## Commits and pull requests

Use a short imperative subject. Recent commits use `feat:`, `docs:` and `chore:`. In the PR, identify affected subscriptions, link source evidence and related issues, and list the checks you ran. Explain removals or large count changes. Include a preview for visible layout changes.
