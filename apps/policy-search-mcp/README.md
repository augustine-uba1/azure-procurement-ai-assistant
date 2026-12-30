# Policy search MCP server

This read-only server exposes `search_compliance_policies(query)` over MCP
Streamable HTTP at `/mcp`. It sends keyword searches to the existing Azure AI
Search index, returning up to three ranked filenames and excerpts in `results`.
An empty `results` array means no matches; an MCP tool error indicates an
invalid query or a Search failure. The server does not modify the index,
indexer, skillset, or documents. `/healthz` is a liveness check, not a Search
readiness check.

Requires Python 3.11 or later. The official MCP Python SDK is pinned and tested
at **1.30.0**. Tests use synthetic settings and a fake Search client; neither
Azure credentials nor Docker are required.

## Local setup and tests

From the repository root in VS Code Git Bash on Windows:

```bash
cd apps/policy-search-mcp
py -3 -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

On Unix-like systems activate with `source .venv/bin/activate` instead.

## Configure and run against Azure

In the Azure Portal, open the Search service and select **Indexes** to find
the actual index name. Open that index and inspect its **Fields**: choose the
searchable and retrievable text/OCR field and the retrievable source filename
field. Confirm the index contains the intended documents, including OCR output,
using Search explorer. Do not assume the example field names match your index.

Grant your signed-in local user **Search Index Data Reader** on the target
index (or a suitable parent scope) through its Access control (IAM), and ensure
the Search service permits role-based data access and network access. The
deployed app identity needs the same role independently. Role assignments can
take time to propagate. `DefaultAzureCredential` uses Azure CLI credentials
locally and managed identity in Azure.

The `.env.example` lists the four required settings as placeholders only; it is
not loaded automatically. Replace the placeholders below with real values in
your shell, not in source control:

```bash
az login
az account show --query "{subscription:name,id:id}" -o table

export AZURE_SEARCH_ENDPOINT="https://<service>.search.windows.net"
export AZURE_SEARCH_INDEX_NAME="<actual-index-name>"
export AZURE_SEARCH_CONTENT_FIELD="<actual-content-field>"
export AZURE_SEARCH_SOURCE_FIELD="<actual-filename-field>"

python -m app.main
```

The server validates these variables at startup and listens on
`127.0.0.1:8000` by default. From a second terminal:

```bash
curl -i http://127.0.0.1:8000/healthz
```

Expect HTTP 200 even if Search is unavailable. Connect an MCP client such as
[MCP Inspector](https://github.com/modelcontextprotocol/inspector) to
`http://127.0.0.1:8000/mcp` using **Streamable HTTP**, list tools, select
`search_compliance_policies`, and invoke it with `{"query":"..."}`. For the
configured sample index, run these live smoke tests:

| Tool query | Expected evidence |
| --- | --- |
| `VP of Finance software purchase approval` | `Vendor_Approval_Limits.pdf`, clause 4.2, requiring VP of Finance sign-off over £10,000 |
| `"SR-HIGH"` | `Supplier_Risk_Review_Policy.pdf`, with the `SR-HIGH` queue code extracted from the embedded image |

For the second query include the double quotes in the query value (JSON:
`{"query":"\"SR-HIGH\""}`). Check the retrieved evidence in the source
documents as well: snippets depend on Search ranking, highlighting, and the
actual indexed text.

## Azure Container Apps deployment runbook

Use this runbook to redeploy the existing development app in Central US from
the latest commit on `origin/main`.

In VS Code, open a Git Bash terminal at the repository root.
**Run the Azure CLI and Git Bash commands in sections 1–5 in order.**
Start with section 1 and check each command's output before continuing.
Keep the same terminal open throughout. Later commands reuse variables
such as `$rg` and `$app` and the `az_value` function defined in section 1.

Use Azure CLI with `az containerapp` support. You need permission to inspect the
resources and index schema, run ACR builds, read image metadata, update the app,
read logs and execute a command in its replica. Local Docker is optional.

The MCP server listens on `0.0.0.0:8000` inside the container. Keep the
Container Apps target port and the HTTP liveness probe port set to **8000**.
The image update in section 4 preserves both settings.

**Keep ingress internal.** The app uses managed identity to pull the image and
query Search. It does not authenticate MCP callers. Never enable public ingress
for testing or put keys, tokens or full policy text in logs or pull requests.

### 1. Confirm the development target

Run `az login` if needed. Check the subscription name and ID before continuing.
If necessary, select the development subscription with
`az account set --subscription "<subscription-id>"` and check again.

```bash
# Prevent Git Bash from rewriting Azure resource IDs and container paths.
export MSYS_NO_PATHCONV=1
az account show --query '{name:name,id:id,state:state}' -o json

rg=training
acr=acrprocurementdeva85e6092
environment=cae-procurement-dev
app=ca-policy-search-mcp-dev
identity=id-policy-search-mcp-dev
search=ragdemoaisearchaub

# Remove Windows carriage returns from single-line CLI values.
set -o pipefail
az_value() { az "$@" -o tsv | tr -d '\r'; }

az acr show -g "$rg" -n "$acr" --query '[id,loginServer,roleAssignmentMode]' -o tsv
az containerapp env show -g "$rg" -n "$environment" --query id -o tsv
az containerapp show -g "$rg" -n "$app" --query '{
  environment:properties.managedEnvironmentId,mode:properties.configuration.activeRevisionsMode,
  registry:properties.configuration.registries[].{server:server,identity:identity},
  ingress:properties.configuration.ingress,scale:properties.template.scale,
  container:properties.template.containers[0].{image:image,probes:probes},
  settings:properties.template.containers[0].env[?starts_with(name, `"AZURE_SEARCH_"`) || name==`"AZURE_CLIENT_ID"`]
}' -o json
```

Stop if the app points to a different environment or registry. Confirm the
`policy-search-mcp` container has internal HTTPS ingress (`external=false`,
`allowInsecure=false`), target port `8000` and an HTTP liveness probe on
`/healthz` at port `8000`. Keep single revision mode and both replica limits
at `1` so stateful MCP sessions stay on the same replica.

### 2. Verify managed identity and Search

```bash
az identity show -g "$rg" -n "$identity" --query '{id:id,clientId:clientId,principalId:principalId}'
principal=$(az_value identity show -g "$rg" -n "$identity" --query principalId)
az role assignment list --assignee "$principal" --all --fill-principal-name false \
  --query '[].[roleDefinitionName,scope]' -o table

endpoint="https://$search.search.windows.net"
index=procurement-policies-multi-model-rag
az rest --method get --resource https://search.azure.com \
  --url "$endpoint/indexes/$index?api-version=2025-09-01" \
  --query "{index:name,fields:fields[?name=='content_text' || name=='document_title'].[name,type,searchable,retrievable]}"
```

The registry identity must match the user-assigned identity resource ID.
Reuse its `AcrPull` assignment on this RBAC registry and `Search Index Data Reader`
on the Search service's `/indexes/procurement-policies-multi-model-rag` scope.
The schema check uses your CLI account. The app only needs to query the index.

Confirm the deployed settings match the following values. Both fields should
be retrievable strings and `content_text` must be searchable.

| App setting | Expected value |
| --- | --- |
| `AZURE_CLIENT_ID` | `clientId` from `az identity show` |
| `AZURE_SEARCH_ENDPOINT` | `https://ragdemoaisearchaub.search.windows.net` |
| `AZURE_SEARCH_INDEX_NAME` | `procurement-policies-multi-model-rag` |
| `AZURE_SEARCH_CONTENT_FIELD` | `content_text` |
| `AZURE_SEARCH_SOURCE_FIELD` | `document_title` |

Resolve any mismatch before deploying. The image update below preserves the
existing settings, identity, role assignments and probe.

### 3. Build and verify the image

Export only committed application files to a temporary directory. This keeps
uncommitted edits, local virtual environments and credentials out of the build.
Check the output of each block before moving on.

```bash
git status --short --branch
git fetch --no-tags origin main
git log -1 --oneline origin/main
```

After confirming the fetch succeeded and the commit is correct, build it.

```bash
sha=$(git rev-parse origin/main)
tag=$(git rev-parse --short "$sha")
image="policy-search-mcp:$tag"
registry=$(az_value acr show -g "$rg" -n "$acr" --query loginServer)
echo "Building $registry/$image from $sha"

(
  set -e
  root=$(pwd -P)
  stage=$(mktemp -d "$root/.policy-build.XXXXXXXX")
  [[ $(cd "$stage" && pwd -P) == "$root"/.policy-build.???????? ]] || exit 1
  trap 'cd "$root" && rm -rf -- "$stage"' EXIT
  git archive "$sha" apps/policy-search-mcp | tar -x -C "$stage"
  cd "$stage"
  az acr build -g "$rg" -r "$acr" --image "$image" \
    --file apps/policy-search-mcp/Dockerfile apps/policy-search-mcp \
    --no-logs --query '{run:runId,status:status,images:outputImages}' -o json
)
az acr repository show -n "$acr" --image "$image" --query '{tag:name,digest:digest}' -o json
```

Require a successful build and matching digests in both outputs. A pre-existing
tag alone does not prove this build succeeded. Record the commit, tag and digest.

### 4. Update the existing app

```bash
previous_image=$(az_value containerapp show -g "$rg" -n "$app" \
  --query 'properties.template.containers[0].image')
echo "Previous image $previous_image"
az containerapp update -g "$rg" -n "$app" --container-name policy-search-mcp \
  --image "$registry/$image" \
  --query '{latest:properties.latestRevisionName,ready:properties.latestReadyRevisionName,external:properties.configuration.ingress.external}'
```

Repeat the following checks while the new revision starts. During rollout the
previous revision may still be ready. Wait until the latest revision is healthy
with the expected image, 100% traffic and one ready replica.

```bash
revision=$(az_value containerapp show -g "$rg" -n "$app" --query properties.latestRevisionName)
az containerapp revision show -g "$rg" -n "$app" --revision "$revision" \
  --query '{name:name,health:properties.healthState,traffic:properties.trafficWeight,image:properties.template.containers[0].image}'
az containerapp replica list -g "$rg" -n "$app" --revision "$revision" \
  --query '[].{replica:name,ready:properties.containers[0].ready,restarts:properties.containers[0].restartCount}'
az containerapp logs show -g "$rg" -n "$app" --type system --tail 200 \
  | grep -F "$revision" | grep -E 'PulledImage|Failed|Started container'
```

### 5. Test the internal endpoint

Run the Python client already installed in the replica against the app's
internal HTTPS hostname. The short Base64 payload transports multiline Python
through `az containerapp exec` without shell quoting issues. It contains no secrets.

```bash
fqdn=$(az_value containerapp show -g "$rg" -n "$app" --query properties.configuration.ingress.fqdn)
echo "https://$fqdn/mcp"
payload=$(base64 -w0 <<'PY'
import asyncio, httpx, json, sys
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

async def check():
    base = "https://" + sys.argv[1]
    health = httpx.get(base + "/healthz", timeout=15)
    assert health.status_code == 200 and health.json() == {"status": "ok"}
    print("Health OK")
    async with streamable_http_client(base + "/mcp") as (r, w, _), ClientSession(r, w) as client:
        await client.initialize()
        tool = "search_compliance_policies"
        assert tool in [t.name for t in (await client.list_tools()).tools]
        print("Tool found", tool)
        result = await client.call_tool(tool, {"query": "VP of Finance software purchase approval"})
        assert not result.isError, "Policy query failed"
        data = result.structuredContent or json.loads(result.content[0].text)
        hits = [i["excerpt"] for i in data["results"] if i["source_filename"] == "Vendor_Approval_Limits.pdf"]
        assert any("software" in x.lower() for x in hits), "Missing software policy evidence"
        print("Vendor_Approval_Limits.pdf matched", len(hits), "excerpts")
        print("Clause and threshold", any("4.2" in x and "\u00a310,000" in x for x in hits))

asyncio.run(check())
PY
)
az containerapp exec -g "$rg" -n "$app" --revision "$revision" \
  --container policy-search-mcp \
  --command "python -c exec(__import__('base64').b64decode('$payload')) $fqdn"
```

Require health, tool discovery and a matching excerpt to pass. A healthy
replica alone cannot verify Search access. The original query can return
the right PDF while the first highlight cuts off clause 4.2. In this case
`Clause and threshold` prints `False`.

To check the clause separately, repeat the client block with the query
argument changed to `{"query": '"VP of Finance"'}`. Check that `Clause and
threshold` prints `True` for `4.2` and `£10,000`. Keep this diagnostic
separate from the original result.

For image pull failures, check system events, the registry identity and role
propagation. For tool errors, check the revision's console logs for
`ManagedIdentityCredential` and Search response status, then verify index
permissions, field names and network access. Keep ingress internal even if
console access fails. Report deployment health and tool verification separately.
