---
title: Azure Procurement AI Assistant
---

# Azure Procurement AI Assistant

**Does a £15,000 software purchase require VP sign-off?**

This case study shows how an AI assistant can use procurement policy and supplier risk data to explain an approval decision. The authorised approver makes the final decision.

## The scenario

A procurement officer asks about a £15,000 software purchase from supplier `884`. In this fictional example, the supplier is low risk and the policy requires VP sign-off for software purchases over £10,000. The assistant should cite the policy clause, report the supplier’s risk tier and explain how to route the purchase for approval.

## Architecture at a glance

```mermaid
flowchart TD
    Officer["Procurement officer"] -->|Purchase question| Agent["Microsoft Foundry agent"]
    Agent -->|Read-only tool calls| Gateway["Azure AI Gateway"]
    Gateway -->|Supplier lookup| Supplier["Supplier-risk API · Azure App Service"]
    Gateway -->|Policy lookup| Policy["Policy-search MCP server · Internal Azure Container Apps"]
    Policy -->|Read policy evidence using managed identity| Search["Azure AI Search"]
```

The agent will use two read-only tools. The supplier API provides the risk rating, and the policy-search server provides the evidence for the approval route.

## Build progress

| Component | Status |
| --- | --- |
| Supplier-risk API and browser demo | Deployed on Azure App Service with fictional supplier records. |
| Policy-search MCP server | Deployed on Azure Container Apps with internal ingress. A live tool call used managed identity to retrieve policy evidence from Azure AI Search. |
| Azure AI Gateway | Next milestone. Verify that the gateway can reach the internal policy server and enforce caller access, then add the supplier lookup. |
| Microsoft Foundry agent | Planned. Connect both tools through the gateway and validate the full procurement scenario. |

The live policy lookup returned the £10,000 threshold. The end-to-end demo will also check the exact clause citation, how the agent handles missing evidence, and whether a tool call can be traced across the system.

[View the merged policy-search implementation](https://github.com/augustine-uba1/azure-procurement-ai-assistant/pull/4)

## Try the supplier lookup

- Enter `884` to see Northbridge Software, risk score `28`, and tier `low`.
- Enter `999` to see `Supplier not found`.

[Open the supplier risk demo](https://au-supplier-risk-dev.azurewebsites.net/)

## LinkedIn series

The series starts with a walkthrough of the target architecture. Short follow-up conversations with subject matter experts will cover tool development, infrastructure, security, governance and operations.

[View the source repository](https://github.com/augustine-uba1/azure-procurement-ai-assistant)

<script type="module">
  import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11.12.2/dist/mermaid.esm.min.mjs";

  const diagrams = Array.from(document.querySelectorAll("pre > code.language-mermaid"));
  const nodes = diagrams.map((code) => {
    const diagram = document.createElement("pre");
    diagram.className = "mermaid";
    diagram.textContent = code.textContent;
    code.parentElement.append(diagram);
    code.hidden = true;
    return diagram;
  });

  mermaid.initialize({ startOnLoad: false, securityLevel: "strict" });
  try {
    await mermaid.run({ nodes });
    for (const node of nodes) {
      node.parentElement.replaceWith(node);
    }
  } catch (error) {
    for (const node of nodes) {
      node.previousElementSibling.hidden = false;
      node.remove();
    }
    console.error("Architecture diagram could not render", error);
  }
</script>
