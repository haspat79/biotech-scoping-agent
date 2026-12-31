import json
import re
import time
from datetime import datetime
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from tools import fetch_gene_metadata, fetch_protein_context, fetch_recent_literature

class ScopingBrief(BaseModel):
    target_overview: str = Field(description="Biological function, alias resolution, and protein role with citations.")
    assay_and_data_risks: list[str] = Field(description="Wet-lab sample prep, expression, or batch effect risks.")
    pipeline_dependencies: list[str] = Field(description="Required bioinformatics tools (e.g., nf-core), reference builds, and compute notes.")
    cross_functional_questions: list[str] = Field(description="Actionable questions labeled [Wet-Lab], [CompBio], or [DataEng].")
    critical_unknowns: list[str] = Field(description="Missing metadata like species, tissue, or genome build.")
    cited_ids: list[str] = Field(description="Raw accession IDs or PMIDs only (e.g., 'P04626', '39123456') without prefixes.")

def verify_citations(brief: ScopingBrief, raw_evidence: dict) -> list[str]:
    """Normalizes prefixes and verifies every cited ID exists in the fetched API payload."""
    evidence_str = json.dumps(raw_evidence)
    hallucinated = []
    for cid in brief.cited_ids:
        clean_id = re.sub(r'^(UniProt|PMID|ID|PPR)\s*:\s*', '', cid, flags=re.IGNORECASE).strip()
        if clean_id and clean_id not in evidence_str:
            hallucinated.append(cid)
    return hallucinated

def get_candidate_models(client) -> list[str]:
    """Starts with gemini-3.5-flash-lite and dynamically appends available flash/gemma models on your key."""
    candidates = ["gemini-3.5-flash-lite"]
    try:
        for m in client.models.list():
            name = m.name.replace("models/", "")
            if ("flash" in name or "gemma-3" in name) and "tts" not in name and "image" not in name and name not in candidates:
                candidates.append(name)
    except Exception:
        pass
    candidates.append("gemini-3.5-flash-lite")  # Final retry after backoff
    return candidates[:5]

def generate_with_fallback(client, prompt: str, system_instruction: str):
    """Tries primary model and falls back across active models on your API key with retry backoff."""
    models_to_try = get_candidate_models(client)
    last_error = None
    for model_name in models_to_try:
        try:
            print(f"🤖 Synthesizing brief using {model_name}...")
            return client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    response_schema=ScopingBrief,
                    temperature=0.2,
                ),
            )
        except Exception as e:
            print(f"⚠️ {model_name} unavailable ({type(e).__name__}), waiting 5s before fallback...")
            time.sleep(5)
            last_error = e
    raise last_error

def run_scoping_agent(gene_symbol: str, assay_modality: str, species: str = "human"):
    print(f"🔎 Gathering public R&D evidence for {gene_symbol} ({assay_modality})...")
    gene_data = fetch_gene_metadata(gene_symbol, species)
    if "error" in gene_data:
        print(f"❌ Halted: {gene_data['error']}")
        return
    
    protein_data = fetch_protein_context(gene_data.get("uniprot_id"))
    lit_data = fetch_recent_literature(gene_data["official_symbol"], assay_modality)
    
    raw_evidence = {
        "input": {"queried_symbol": gene_symbol, "assay": assay_modality, "species": species},
        "gene_metadata": gene_data,
        "protein_context": protein_data,
        "recent_literature": lit_data
    }

    client = genai.Client()
    system_instruction = (
        "You are a Principal Technical Program Manager in R&D Bioinformatics. "
        "Synthesize ONLY the provided JSON evidence into a concise scoping brief. "
        "Cite exact UniProt IDs and paper IDs inline (e.g., [UniProt: P04626] or [ID: 39123456]). "
        "In the cited_ids field, list ONLY the raw ID strings (e.g., 'P04626') without prefixes. "
        "Never invent citations. If tissue type or reference genome build is unspecified, list it under critical_unknowns."
    )

    response = generate_with_fallback(
        client,
        f"Generate an R&D Scoping Brief from this evidence:\n{json.dumps(raw_evidence, indent=2)}",
        system_instruction
    )

    brief = ScopingBrief.model_validate_json(response.text)
    bad_citations = verify_citations(brief, raw_evidence)
    eval_status = "✅ PASSED (100% Verified Citations)" if not bad_citations else f"⚠️ WARNING: Unverified IDs {bad_citations}"

    date_str = datetime.now().strftime("%Y-%m-%d")
    md_output = f"""# R&D Bioinformatics Scoping Brief: {gene_data['official_symbol']} ({assay_modality})
**Status:** DRAFT – FOR SCOPING ONLY | **Date:** {date_str} | **Citation Eval:** {eval_status}

## 1. Biological & Target Summary
{brief.target_overview}

## 2. Assay & Data Generation Risks
{chr(10).join(f"- {item}" for item in brief.assay_and_data_risks)}

## 3. Bioinformatics Pipeline & Compute Dependencies
{chr(10).join(f"- {item}" for item in brief.pipeline_dependencies)}

## 4. Cross-Functional Action Items
{chr(10).join(f"- {item}" for item in brief.cross_functional_questions)}

## 5. Critical Unknowns
{chr(10).join(f"- {item}" for item in brief.critical_unknowns)}
"""
    filename = f"reports/{date_str}_{gene_data['official_symbol']}_brief.md"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(md_output)
    print(f"📄 Brief saved to {filename} | {eval_status}")

if __name__ == "__main__":
    watchlist = [
        {"gene": "HER2", "assay": "spatial transcriptomics"},
        {"gene": "TREM2", "assay": "scRNA-seq"}
    ]
    for item in watchlist:
        run_scoping_agent(item["gene"], item["assay"])
