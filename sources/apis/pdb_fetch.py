from utils.http import fetch_json
import requests

def get_pdb_structures(uniprot_id):
    """
    Retourne la liste des PDB associés à un UniProt ID.
    Utilise l'API RCSB Search avec une requête valide.
    """

    url = "https://search.rcsb.org/rcsbsearch/v2/query"

    query = {
        "query": {
            "type": "terminal",
            "service": "text",
            "parameters": {
                "attribute": "rcsb_polymer_entity_container_identifiers.reference_sequence_identifiers.database_accession",
                "operator": "exact_match",
                "value": uniprot_id
            }
        },
        "return_type": "entry"
    }

    try:
        data = fetch_json(url, params=None, headers=None, json=query)
    except Exception:
        return []

    results = []
    for hit in data.get("result_set", []):
        results.append(hit.get("identifier"))

    return results
