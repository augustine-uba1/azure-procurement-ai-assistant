---
title: Azure Procurement AI Assistant
---

# Azure Procurement AI Assistant

**Does a £15,000 software purchase require VP sign-off?**

This case study shows how an AI assistant can use procurement policy and supplier risk data to explain an approval decision. The authorised approver makes the final decision.

## The scenario

A procurement officer asks about a £15,000 software purchase from supplier `884`. In this fictional example, the supplier is low risk and the policy requires VP sign-off for software purchases over £10,000. The assistant should cite the policy clause, report the supplier’s risk tier and explain how to route the purchase for approval.

## Architecture and build progress

| Component | Responsibility | Status |
| --- | --- | --- |
| FastAPI on Azure App Service | Provides a read-only supplier risk API and a browser lookup page. | Deployed |
| Custom MCP server and Azure AI Search | Searches sample procurement policies and returns up to three ranked excerpts with source filenames. | Deployed to Azure Container Apps with internal ingress. Verified that the server can query Azure AI Search using managed identity. |
| Azure API Management | Provides the gateway for tool access and exposes the supplier lookup as an MCP tool. | Planned |
| Microsoft Foundry | Calls both tools and uses their results to explain the approval route. | Planned |

**Next milestone**  
Connect both tools to Microsoft Foundry through Azure API Management. Verify that the assistant cites the correct policy clause for the £15,000 scenario and explains when evidence is missing.

[View the merged policy-search implementation](https://github.com/augustine-uba1/azure-procurement-ai-assistant/pull/4)

## Try the supplier lookup

- Enter `884` to see Northbridge Software, risk score `28`, and tier `low`.
- Enter `999` to see `Supplier not found`.

[Open the supplier risk demo](https://au-supplier-risk-dev.azurewebsites.net/)

## LinkedIn series

The series starts with a walkthrough of the target architecture. Short follow-up conversations with subject matter experts will cover tool development, infrastructure, security, governance and operations.

[View the source repository](https://github.com/augustine-uba1/azure-procurement-ai-assistant)
