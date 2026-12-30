import requests

def fetch_gene_metadata(gene_symbol: str, species: str = "human") -> dict:
    """Resolves gene aliases and fetches summary metadata from MyGene.info."""
    url = "https://mygene.info" + "/v3/query"
    params = {
        "q": f"symbol:{gene_symbol} OR alias:{gene_symbol}",
        "species": species,
        "fields": "symbol,name,alias,summary,type_of_gene,uniprot.Swiss-Prot",
        "size": 1
    }
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    hits = resp.json().get("hits", [])
    if not hits:
        return {"error": f"No gene found for {gene_symbol} in {species}"}
    
    hit = hits[0]
    uniprot_id = hit.get("uniprot", {}).get("Swiss-Prot")
    if isinstance(uniprot_id, list):
        uniprot_id = uniprot_id[0]
        
    return {
        "official_symbol": hit.get("symbol"),
        "name": hit.get("name"),
        "aliases": hit.get("alias", []),
        "summary": hit.get("summary", "No summary available."),
        "uniprot_id": uniprot_id
    }

def fetch_protein_context(uniprot_id: str) -> dict:
    """Fetches protein function from UniProt."""
    if not uniprot_id:
        return {"note": "No Swiss-Prot UniProt ID available."}
    url = "https://uniprot.org" + f"/uniprotkb/{uniprot_id}.json"
    resp = requests.get(url, timeout=10)
    if resp.status_code != 200:
        return {"error": f"UniProt lookup failed for {uniprot_id}"}
    
    data = resp.json()
    functions = [
        c["texts"][0]["value"]
        for c in data.get("comments", [])
        if c.get("commentType") == "FUNCTION" and c.get("texts")
    ]
    return {
        "uniprot_id": uniprot_id,
        "protein_function": functions[0] if functions else "Not annotated"
    }

def fetch_recent_literature(official_symbol: str, assay_modality: str) -> list:
    """Fetches top 4 recent papers/preprints from Europe PMC."""
    url = "https://ebi.ac.uk" + "/europepmc/webservices/rest/search"
    query = f'("{official_symbol}") AND ("{assay_modality}") AND (FIRST_PDATE:[2024-01-01 TO 2026-12-31])'
    params = {"query": query, "format": "json", "pageSize": 4, "resultType": "core"}
    
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    results = resp.json().get("resultList", {}).get("result", [])
    
    papers = []
    for r in results:
        papers.append({
            "id": r.get("pmid") or r.get("id"),
            "source": r.get("source"),
            "title": r.get("title"),
            "pubYear": r.get("pubYear"),
            "abstract": (r.get("abstractText") or "")[:600] + "..."
        })
    return papers
