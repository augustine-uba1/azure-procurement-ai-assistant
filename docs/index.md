---
title: Azure Procurement AI Assistant
---

# Azure Procurement AI Assistant

**Can an AI assistant tell me whether a £15,000 software purchase requires VP sign-off?**

This case study walks through the target architecture for a governed procurement assistant on Azure.

## The scenario

A procurement officer asks about a £15,000 purchase from supplier 884. The assistant needs two pieces of evidence: the applicable procurement policy and the supplier’s current risk status. In this fictional example, the supplier is low risk, and the policy requires VP sign-off above £10,000. The assistant cites the relevant clause and explains the next step. The approval stays with the authorised person.

## The target design

| Component | Responsibility |
| --- | --- |
| Microsoft Foundry | Orchestrates the assistant and its tool calls |
| Azure API Management | Provides the gateway for access to MCP tools |
| Azure AI Search and a custom MCP server | Retrieve relevant procurement policy clauses |
| FastAPI supplier-risk service | Returns a fictional supplier risk score via a read-only REST endpoint, which APIM exposes as an MCP tool |

## Build progress

**First milestone:** Build the local FastAPI service and a browser page for supplier lookup. Policy search, Foundry integration and Azure deployment are planned.

## LinkedIn series

I’ll start with a walkthrough of the complete target architecture. Short follow-up conversations with subject matter experts will cover architecture decisions, security, infrastructure, tool development, governance and operations.

[View the source repository](https://github.com/augustine-uba1/azure-procurement-ai-assistant)
