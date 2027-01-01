# Azure Procurement AI Assistant

A portfolio project exploring how to build a governed procurement assistant with Microsoft Foundry, Azure AI Gateway, Azure AI Search and the Model Context Protocol (MCP).

## The case study

A procurement officer asks: “Can I approve a £15,000 software purchase from supplier 884 without VP sign-off?” The target assistant retrieves the applicable procurement policy and checks the supplier's current risk score. In the fictional scenario, supplier 884 is low risk, and the policy still requires VP sign-off for software purchases over £10,000. The assistant explains the approval route with a policy reference. A human makes the approval decision.

## Architecture at a glance

```mermaid
flowchart TD
    Officer["Procurement officer"] -->|Purchase question| Agent["Microsoft Foundry agent"]
    Agent -->|Read-only tool calls| Gateway["Azure AI Gateway"]
    Gateway -->|Supplier lookup| Supplier["Supplier-risk API · Azure App Service"]
    Gateway -->|Policy lookup| Policy["Policy-search MCP server · Internal Azure Container Apps"]
    Policy -->|Read policy evidence using managed identity| Search["Azure AI Search"]
```

Microsoft Foundry assembles the answer from two sources. The supplier-risk API returns a fictional risk rating. The policy-search MCP server retrieves evidence from Azure AI Search using an index-scoped managed identity. Azure AI Gateway is the planned access point for both tools.

## Project status and roadmap

| Milestone | Status |
| --- | --- |
| [Supplier-risk API and browser demo](apps/supplier-risk/README.md) | Deployed to Azure App Service. The demo uses fictional records and the API is read-only. |
| [Policy-search MCP server](apps/policy-search-mcp/README.md) | Deployed to Azure Container Apps with internal ingress. A live MCP call verified managed-identity access to Azure AI Search and returned policy evidence, including the £10,000 threshold. |
| Azure AI Gateway integration | Next. Verify private reachability to the policy server, configure caller access, and expose the read-only supplier operation as an MCP tool. |
| Microsoft Foundry integration | Planned. Connect the agent to the gateway and verify both tool calls with the £15,000 scenario. |
| Security, observability and answer quality | Planned. Test unauthorised calls and missing evidence, trace requests across the tool path, and check that the answer cites clause 4.2. The current retrieval smoke test returned the threshold but omitted the clause number. |

## Project site

[Read the public case study](https://augustine-uba1.github.io/azure-procurement-ai-assistant/).

The site will accompany a short LinkedIn series for AI developers, architects, and security and governance practitioners. The series starts with the full target architecture, then looks at individual design decisions with subject matter experts.
