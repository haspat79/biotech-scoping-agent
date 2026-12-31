# PRD: R&D Bioinformatics Target & Assay Scoping Agent

| Metadata | Details |
| :--- | :--- |
| **Owner** | Hasmukh Patel, Technical Product / Program Manager |
| **Stakeholders** | Translational Biology (Wet-Lab), Computational Biology, Data Engineering |
| **Stack** | Gemini Flash-Lite (Google AI Studio) + Python + MyGene / UniProt / Europe PMC APIs + GitHub Actions |

## 1. Problem Statement
Early target validation and assay scoping require 6–10 hours of manual literature and database triage per candidate across wet-lab and computational biology teams. Handoffs frequently miss critical dependencies (incompatible reference genome builds, low tissue expression, or missing `nf-core` pipeline support), causing mid-sprint rework.

## 2. Functional & Data Lineage Requirements
* **FR-1 (Alias Resolution):** Resolve legacy gene aliases (e.g., *HER2* → *ERBB2*) via MyGene.info prior to literature queries.
* **FR-2 (Zero-Hallucination Citations):** 100% of biological claims must link to verifiable UniProt or Europe PMC IDs returned by the tool layer.
* **FR-3 (Explicit Unknowns):** Flag omitted experimental metadata (tissue type, species, reference genome build) under `Critical Unknowns` rather than assuming defaults.

## 3. Guardrails, Evals & Human-in-the-Loop (HITL)
* **Automated Eval Gate:** Every brief passes through `verify_citations()` before publishing.
* **Model Spike Fallback:** Automatic fallback routing across `gemini-3.5-flash-lite` → `gemini-2.5-flash-lite` → `gemini-3-flash-preview` on `503`/`429` errors.
* **HITL Governance:** Outputs are tagged `DRAFT – FOR SCOPING ONLY` and require Computational Biology lead sign-off before sprint planning.
