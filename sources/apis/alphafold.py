"""AlphaFold API — Predicted structure retrieval and validation"""

import requests
from utils import get_logger

logger = get_logger(__name__)

ALPHAFOLD_BASE_URL = "https://alphafold.ebi.ac.uk"


def get_alphafold_model(uniprot_id: str) -> dict:
    """
    Get AlphaFold predicted structure URL and validate it exists.

    Args:
        uniprot_id: UniProt accession ID

    Returns:
        dict with keys: url, exists, confidence (pLDDT if available)
    """
    model_url = f"{ALPHAFOLD_BASE_URL}/files/AF-{uniprot_id}-F1-model_v4.pdb"
    api_url = f"{ALPHAFOLD_BASE_URL}/api/prediction/{uniprot_id}"

    result = {
        "url": model_url,
        "exists": False,
        "confidence": None,
    }

    try:
        # Use the AlphaFold API to check metadata
        response = requests.get(api_url, timeout=10)

        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list) and len(data) > 0:
                entry = data[0]
                result["exists"] = True
                result["confidence"] = entry.get("confidenceAvgLocalScore")
                result["url"] = entry.get("pdbUrl", model_url)
                logger.debug(f"AlphaFold model found for {uniprot_id} (pLDDT={result['confidence']})")
            else:
                logger.debug(f"No AlphaFold prediction for {uniprot_id}")
        elif response.status_code == 404:
            logger.debug(f"No AlphaFold entry for {uniprot_id}")
        else:
            logger.warning(f"AlphaFold API returned {response.status_code} for {uniprot_id}")

    except requests.exceptions.Timeout:
        logger.warning(f"AlphaFold API timeout for {uniprot_id}")
    except Exception as e:
        logger.warning(f"AlphaFold API error for {uniprot_id}: {e}")

    return result
