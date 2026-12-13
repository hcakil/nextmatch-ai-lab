# Project: NextMatchAI AI Layer (draft scope)

This file defines the scope; before each part starts, a detailed spec is written with OpenSpec.

## Context
NextMatchAI: a Flutter web + Firebase + TypeScript Cloud Functions product that brings international medical graduates' (IMG) program research, contact discovery and outreach drafting into a single flow. Case study: https://hcakil.github.io/nextmatchai-case-study/

## Starting point
The product's AI features are one-shot prompt calls (for example outreach drafts and follow-ups). What it lacked, and what this repository adds as a public, synthetic-data project: an eval set, a tool-using agent, and a tool interface for other clients.

## To do in the public repo
1. **Eval harness (Python)** — `evals/`
   - Input: synthetic candidate profile + target faculty + PubMed-like publication abstracts
   - Measured: grounding (is there a made-up paper or claim), personalization, length and tone, cost, latency
   - Method: rule checks + LLM-as-judge; results as a table; regression in CI
2. **Program Fit Agent** — `agent/`
   - Tools: search in a synthetic program catalog, publication search, parsed CV
   - Output: ranked programs + rationales that cite sources
   - Quality is measured with the eval from item 1
3. **MCP server** — `mcp/`
   - Makes program search and draft generation tools usable from Claude or another client
4. **Flutter integration** (on the production side, separate work)
   - Connect the agent results to the NextMatchAI UI

## Privacy rules
- Production code is not copied; only concepts are used as reference.
- Real user data, faculty emails and campaign data never go public. All data is synthetic.
- Keys live only in `.env`; `.env.example` is in the repo.

## What the README needs
- Problem and scope (1 paragraph)
- Architecture diagram
- Eval results table (by model/prompt version)
- Known errors and limits
- Next steps
