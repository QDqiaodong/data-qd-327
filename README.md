# Archive retention and independent holds

`Archive.store` records immutable bytes and an expiry tick in SQLite. A trusted caller can add or remove named holds; age never clears a hold. Deletion requires both an elapsed deadline and the absence of every hold. The check and logical removal run in a transaction. A deleted object identity remains reserved. The caller supplies an authoritative tick, identifies each hold, and authenticates requests. Each body is at most 1 MiB. Deletion controls API visibility, with no secure disk erasure guarantee.

## Run locally

Python 3.9+ with the standard library. The demo uses a synthetic archive and hold labels in a temporary database.

```sh
python3 -m venv .venv
.venv/bin/python -m pip check
.venv/bin/python -B -m unittest -v
.venv/bin/python -B demo.py
```

Expected demonstration output

```text
retention=blocked holds=blocked one_hold_remaining=blocked last_release=deleted
```
