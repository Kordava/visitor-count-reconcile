# Visitor Count Reconcile

A museum analyst can combine two hourly attendance feeds and see the source for every hour. Synthetic primary counts of 0, missing, and 18 produce 0, 12, 18, and a final gap after fallback.

[Run and verify the demo](#run-and-verify-the-demo)

## Run and verify the demo

Verified on Linux with CPython 3.12.3, pip 24.0, and setuptools 80.9.0. The build interpreter needs setuptools 68 or newer. The installed command uses only the Python standard library.

Open Bash in the checkout root and install a wheel into a temporary environment. The commands below run the installed CLI from outside the checkout.

```bash
PROJECT="$(pwd)"
RUN_DIR="$(mktemp -d)"
python3.12 -m pip wheel --no-build-isolation --no-deps --wheel-dir "$RUN_DIR" .
python3.12 -m venv "$RUN_DIR/venv"
. "$RUN_DIR/venv/bin/activate"
python -m pip install --no-index --no-deps "$RUN_DIR"/*.whl
cd "$RUN_DIR"
```

```bash
visitor-count-reconcile "$PROJECT/examples/museum.json" > attendance.json
python -c 'import json; r=json.load(open("attendance.json")); actual=[(x["visitors"],x["source"],x["missing"]) for x in r]; assert actual == [(0,"primary",False),(12,"fallback",False),(18,"primary",False),(None,None,True)]; print(actual)'
```

The grid starts at an offset-aware timestamp on a UTC hour. Both feeds contain hour, report timestamp, and a visitor count or null. Each source can have an empty list. Output hours are ordered from the explicit start and include the source name and the missing flag.

## Engineering decision

Sorting all reports by recency can replace a valid primary reading with a newer fallback report. Resolve revisions within each source first, then apply source priority. Only a null or absent primary count permits fallback. Zero is a valid count.

See the [implementation](src/visitor_count_reconcile.py) and the [regression tests](tests/test_cli.py).

## Run the tests

Run the full suite from the same temporary directory with its environment active.

```bash
python -m unittest discover -s "$PROJECT/tests" -v
```
