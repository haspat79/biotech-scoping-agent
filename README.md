# R&D Bioinformatics Target & Assay Scoping Agent

An automated, zero-cost AI agent built for Technical Product & Program Managers in Life Sciences and Biotech. Given a target gene symbol and assay modality, it queries live public bioinformatics APIs, synthesizes cross-functional R&D scoping briefs, and runs an automated citation-verification guardrail to prevent hallucinated references.

## System Architecture
1. **Deterministic Tool Layer (`tools.py`):** Queries **MyGene.info** (alias resolution, e.g., `HER2` → `ERBB2`), **UniProt** (canonical protein function), and **Europe PMC** (recent bioRxiv preprints & peer-reviewed literature) while filtering bloated JSON payloads (~85% token reduction).
2. **Structured Synthesis & Model Fallback (`agent.py`):** Enforces standardized TPM deliverables via Pydantic schemas and automatically falls back across Gemini Flash-Lite/Flash endpoints during `503`/`429` traffic spikes.
3. **Automated Citation Eval Guardrail:** Normalizes accession prefixes and verifies 100% of cited UniProt IDs and PMIDs/PPR IDs against raw API evidence before saving (`✅ PASSED` vs. `⚠️ WARNING`).
4. **Zero-Touch Cloud Automation:** Executes weekly via GitHub Actions (`cron`) and commits updated Markdown briefs to `/reports`.

## Portfolio Artifacts
* [`PRD.md`](./PRD.md) — Full Technical PM Product Requirements Document covering user personas, data lineage, evaluation benchmarks, HITL gates, and scaling cost projections.
* [`eval.py`](./eval.py) — Deterministic test suite validating alias resolution, invalid gene handling, and citation-verification guardrails.
* [`reports/`](./reports) — Sample R&D Bioinformatics Scoping Briefs generated automatically by the agent.
