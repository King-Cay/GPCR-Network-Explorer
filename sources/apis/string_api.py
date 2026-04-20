"""
STRING Database API integration for Protein-Protein Interactions (PPI).
"""

import requests
from utils.http import request_with_timeout
from utils import get_logger

logger = get_logger(__name__)

STRING_API_URL = "https://string-db.org/api/json/network"


def get_string_interactions(gene_symbol: str, limit: int = 15, min_score: float = 0.7) -> list:
    """
    Fetch protein-protein interactions for a given gene from STRING database.
    
    Args:
        gene_symbol: The HGNC gene symbol (e.g., "HTR1A")
        limit: Maximum number of interactions to return
        min_score: Minimum confidence score (0.0 to 1.0)
        
    Returns:
        A list of dicts representing interactions:
        [{"target_gene": str, "score": float, "source": "STRING"}]
    """
    if not gene_symbol:
        return []
        
    # STRING requires score as an integer from 0 to 1000
    required_score = int(min_score * 1000)
    
    params = {
        "identifiers": gene_symbol,
        "species": 9606,  # 9606 is Homo Sapiens
        "required_score": required_score,
        "caller_identity": "biomed_project_gpcr" # Good practice for STRING API
    }
    
    try:
        response = request_with_timeout(STRING_API_URL, params=params)
        data = response.json()
        
        if not isinstance(data, list):
            logger.debug(f"Unexpected response format from STRING for {gene_symbol}")
            return []
            
        interactions = []
        for item in data:
            # The API returns interactions between proteins. 
            # We need to find the interacting partner's name.
            name_a = item.get("preferredName_A")
            name_b = item.get("preferredName_B")
            score = item.get("score", 0.0)
            
            # Determine which one is the partner (not our query gene)
            target = None
            if name_a and name_a.upper() != gene_symbol.upper():
                target = name_a
            elif name_b and name_b.upper() != gene_symbol.upper():
                target = name_b
                
            if target:
                interactions.append({
                    "target_gene": target,
                    "score": float(score),
                    "source": "STRING",
                    "interaction_type": "ppi" # Protein-Protein Interaction
                })
        
        # Sort by score descending and apply limit
        interactions.sort(key=lambda x: x["score"], reverse=True)
        result = interactions[:limit]
        
        logger.debug(f"STRING: Found {len(result)} interactions for {gene_symbol} (score >= {min_score})")
        return result
        
    except requests.exceptions.RequestException as e:
        logger.warning(f"Error fetching STRING API for {gene_symbol}: {e}")
        return []
    except Exception as e:
        logger.warning(f"Error parsing STRING data for {gene_symbol}: {e}")
        return []
