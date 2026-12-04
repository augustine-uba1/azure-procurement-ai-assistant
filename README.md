# Azure Procurement AI Assistant

A portfolio project exploring how to build a governed procurement assistant with Microsoft Foundry, Azure API Management, Azure AI Search and the Model Context Protocol (MCP).

## The case study

A procurement officer asks: “Can I approve a £15,000 software purchase from supplier 884 without VP sign-off?” The target assistant retrieves the applicable procurement policy and checks the supplier's current risk score. In the fictional scenario, supplier 884 is low risk, and the policy still requires VP sign-off for software purchases over £10,000. The assistant explains the approval route with a policy reference. A human makes the approval decision.

## Target architecture

Microsoft Foundry orchestrates the assistant. The target design routes tool calls through Azure API Management.

- **Policy lookup:** A custom MCP server queries Azure AI Search for relevant clauses.
- **Supplier lookup:** APIM exposes a read-only operation from the FastAPI supplier-risk service as an MCP tool.
- **Enterprise controls:** The project will document identity and tool permissions, tracing, and evaluation for missing or conflicting evidence.

## Project status and roadmap

The project is starting with the repository and public case study. The first implementation milestone is a local FastAPI supplier-risk API and a browser lookup page in `apps/supplier-risk/`.

1. Build and test the local supplier-risk service with fictional records.
2. Build policy retrieval using sample procurement documents.
3. Deploy the backends and connect the tools to Foundry through APIM.
4. Verify access controls, failure handling and answer quality.

The supplier-risk app README will contain local setup and test commands once the first milestone lands.

## Project site

[Read the public case study](https://augustine-uba1.github.io/azure-procurement-ai-assistant/).

The site will accompany a short LinkedIn series for AI developers, architects, and security and governance practitioners. The series starts with the full target architecture, then looks at individual design decisions with subject matter experts.
