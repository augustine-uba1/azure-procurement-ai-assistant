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

Deployment, publishing, APIM, and Foundry integration are later steps; the
following uses existing Azure resources. The container listens on
`0.0.0.0:8000`; use **8000** as the Container Apps target port.

**Security:** This milestone does not authenticate MCP callers. Do not expose
it publicly or treat a managed identity as client authentication. Use internal
ingress and trusted network access for the smoke test; add a proper
authentication/authorization boundary before wider access. Search documents
and queries may be sensitive.

From the repository root in Git Bash, build and push remotely using an existing
Azure Container Registry (ACR); local Docker is optional:

```bash
acr_name="<existing-acr-name>"
image_tag="$(git rev-parse --short HEAD)"

az acr build \
  --registry "$acr_name" \
  --image "policy-search-mcp:$image_tag" \
  --file apps/policy-search-mcp/Dockerfile \
  apps/policy-search-mcp
```

For an existing Container Apps environment, resource group and Search service,
the following example uses a **user-assigned** managed identity for both image
pull and Search access. Fill in the placeholders and export the four Search
settings above first. The operator needs permission to create the identity,
assign roles and create a Container App. The registry must permit managed
identity pulls; for an ABAC-enabled registry use the applicable repository
reader role instead of `AcrPull`.

```bash
resource_group="<resource-group>"
environment="<existing-container-apps-environment>"
search_service="<search-service-name>"
identity_name="<new-identity-name>"
app_name="<container-app-name>"

az identity create -g "$resource_group" -n "$identity_name"
identity_id="$(az identity show -g "$resource_group" -n "$identity_name" --query id -o tsv)"
principal_id="$(az identity show -g "$resource_group" -n "$identity_name" --query principalId -o tsv)"
client_id="$(az identity show -g "$resource_group" -n "$identity_name" --query clientId -o tsv)"
acr_id="$(az acr show -n "$acr_name" --query id -o tsv)"
acr_server="$(az acr show -n "$acr_name" --query loginServer -o tsv)"
search_id="$(az search service show -g "$resource_group" -n "$search_service" --query id -o tsv)"

az role assignment create --assignee-object-id "$principal_id" --assignee-principal-type ServicePrincipal \
  --role AcrPull --scope "$acr_id"
az role assignment create --assignee-object-id "$principal_id" --assignee-principal-type ServicePrincipal \
  --role "Search Index Data Reader" --scope "$search_id/indexes/$AZURE_SEARCH_INDEX_NAME"

# Allow role assignments to propagate before creating the app.
az containerapp create -g "$resource_group" -n "$app_name" \
  --environment "$environment" \
  --image "$acr_server/policy-search-mcp:$image_tag" \
  --user-assigned "$identity_id" \
  --registry-server "$acr_server" --registry-identity "$identity_id" \
  --ingress internal --target-port 8000 --min-replicas 1 --max-replicas 1 \
  --env-vars "AZURE_CLIENT_ID=$client_id" \
    "AZURE_SEARCH_ENDPOINT=$AZURE_SEARCH_ENDPOINT" \
    "AZURE_SEARCH_INDEX_NAME=$AZURE_SEARCH_INDEX_NAME" \
    "AZURE_SEARCH_CONTENT_FIELD=$AZURE_SEARCH_CONTENT_FIELD" \
    "AZURE_SEARCH_SOURCE_FIELD=$AZURE_SEARCH_SOURCE_FIELD"
```

Use the Search service's actual resource group in `az search service show` if
it differs. `AZURE_CLIENT_ID` selects the user-assigned identity for Azure
Identity; the four Search settings are not credentials. The single replica
keeps stateful MCP sessions on the same instance. Configure an HTTP liveness
probe on port 8000 and path `/healthz` in the Container App's container
settings; it must not depend on Search availability.

Obtain the internal FQDN and, from a client with network access to the
environment, check liveness and connect an MCP client to the HTTPS endpoint:

```bash
fqdn="$(az containerapp show -g "$resource_group" -n "$app_name" --query properties.configuration.ingress.fqdn -o tsv)"
curl -i "https://$fqdn/healthz"
echo "https://$fqdn/mcp"
```

Choose Streamable HTTP, list the tool and repeat both live queries above.
Diagnose image pulls and role propagation, Search network access, actual field
names and index contents if the checks fail. Never paste credentials into
client configuration or issue comments.
