# Local supplier-risk app

This independently runnable, read-only FastAPI app represents a fictional source
system. It stores two sample suppliers in memory: 884 (Northbridge Software,
low risk, 28) and 912 (Westfield Systems, high risk, 82). It is not a production
service and does not make purchase approval decisions.

## Setup and run

Requires Python 3.11 or later. From a clean clone, run these commands from the
repository root on macOS or Linux:

```sh
cd apps/supplier-risk
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

For Windows PowerShell, from the repository root:

```powershell
cd apps/supplier-risk
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The development requirements include the runtime dependencies and test tools.
For runtime only, install `requirements.txt` instead.

Open <http://127.0.0.1:8000/> for the lookup page, or
<http://127.0.0.1:8000/docs> for interactive API documentation. The OpenAPI
schema is at <http://127.0.0.1:8000/openapi.json>. For example:

```sh
curl http://127.0.0.1:8000/suppliers/884/risk-score
```

The endpoint accepts a positive integer supplier ID. Unknown suppliers return
404; invalid IDs return 422. Stop the server with Ctrl+C.

## Tests

With the environment activated, from `apps/supplier-risk` run:

```sh
python -m pytest -q
```
