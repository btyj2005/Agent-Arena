# Agent Arena development plan

## Objectives

Build a small, reproducible experiment that shows how instructions change an agent's choices. Visitors should be able to run an identical pair of resource-recovery missions, inspect what each tool did and calculate the outcomes from Python state.

## Architecture

Streamlit owns session controls and presentation. An experiment owns two isolated Python missions on the same immutable seeded map. Live decisions use ChatNVIDIA and LangChain create_agent with a short model-to-tools step, message history and explicit budgets. The deterministic teaching policy uses the same engine and records the same metrics under a separate mode. An LCEL report chain provides optional structured interpretation of completed live results.

## Course concepts

Use the notebook patterns for reusable messages, few-shot and iterative prompting, runnable transforms, parallel chains, Pydantic schemas and autonomous tool use. See the learning mapping for lesson-level references. Course materials stay outside the repository.

## Roadmap and acceptance

1. Review the course and verify current package and provider APIs.
2. Implement Python game rules, seeded transforms and an independent feasibility check.
3. Test gameplay, then build the tool boundary, provider adapter and step controller.
4. Build six Streamlit pages, trace replay, paired results, CLI and report chain.
5. Run tests, review the rendered UI and capture real screenshots.
6. Attempt controlled live trials if authorized credentials are available. Publish reviewed source, deploy to Community Cloud and verify the resulting public URL.
7. Finish the learning guide and portfolio package with observed evidence.
