from tools import fetch_gene_metadata
from agent import ScopingBrief, verify_citations

def run_evals():
    print("🧪 Running R&D Bioinformatics Agent Guardrail Evals...")

    # Test 1: Legacy Alias Resolution (HER2 -> ERBB2)
    res = fetch_gene_metadata("HER2", "human")
    assert res.get("official_symbol") == "ERBB2", f"Expected ERBB2, got {res}"
    print("✅ Test 1 Passed: Legacy alias HER2 resolved to ERBB2")

    # Test 2: Invalid / Non-Existent Gene Graceful Halt
    bad_gene = fetch_gene_metadata("NOTAREALGENE999", "human")
    assert "error" in bad_gene, "Expected error dict for invalid gene"
    print("✅ Test 2 Passed: Invalid gene symbol handled cleanly")

    # Test 3: Citation Guardrail Catches Hallucinated IDs & Allows Prefixed Valid IDs
    mock_evidence = {"gene_metadata": {"uniprot_id": "Q9NZC2"}, "recent_literature": [{"id": "39123456"}]}
    mock_brief = ScopingBrief(
        target_overview="Test",
        assay_and_data_risks=["Risk 1"],
        pipeline_dependencies=["nf-core/scrnaseq"],
        cross_functional_questions=["[CompBio] Confirm GRCh38"],
        critical_unknowns=["Tissue type unspecified"],
        cited_ids=["UniProt: Q9NZC2", "39123456", "FAKE_ID_999"]
    )
    flagged = verify_citations(mock_brief, mock_evidence)
    assert flagged == ["FAKE_ID_999"], f"Expected only FAKE_ID_999 flagged, got {flagged}"
    print("✅ Test 3 Passed: Citation guardrail normalized valid IDs and caught hallucinated ID")

if __name__ == "__main__":
    run_evals()
