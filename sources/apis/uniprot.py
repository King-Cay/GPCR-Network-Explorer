"""UniProt API — Protein sequence, metadata, and cross-references"""

from utils.http import fetch_json
from utils import get_logger

logger = get_logger(__name__)


def get_uniprot_entry(uniprot_id: str) -> dict:
    """
    Fetch protein entry from UniProt REST API.

    Args:
        uniprot_id: UniProt accession ID (e.g., "P08908")

    Returns:
        dict with keys: receptor_id, name, gene_symbol, sequence, mutations, pathways
    """
    url = f"https://rest.uniprot.org/uniprotkb/{uniprot_id}.json"
    data = fetch_json(url)

    # Extract gene symbol from genes array
    gene_symbol = None
    genes = data.get("genes", [])
    if genes:
        gene_symbol = genes[0].get("geneName", {}).get("value")

    # Extract protein name (with fallback)
    name = uniprot_id
    try:
        name = data["proteinDescription"]["recommendedName"]["fullName"]["value"]
    except (KeyError, TypeError):
        try:
            name = data["proteinDescription"]["submissionNames"][0]["fullName"]["value"]
        except (KeyError, TypeError, IndexError):
            logger.debug(f"No recommended name for {uniprot_id}")

    return {
        "receptor_id": uniprot_id,
        "name": name,
        "gene_symbol": gene_symbol,
        "sequence": data.get("sequence", {}).get("value"),
        "mutations": data.get("features", []),
        "pathways": [
            x["database"]
            for x in data.get("uniProtKBCrossReferences", [])
            if x.get("database") == "Reactome"
        ],
    }
