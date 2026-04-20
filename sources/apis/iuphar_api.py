"""
IUPHAR/BPS Guide to Pharmacology API integration.
Fetches G-protein coupling data and pharmacological interactions.
"""

import re
import requests
from utils.http import request_with_timeout
from utils import get_logger

logger = get_logger(__name__)

IUPHAR_API_BASE = "https://www.guidetopharmacology.org/services"


def get_iuphar_data(uniprot_id: str) -> dict:
    """
    Fetch data from Guide to Pharmacology (IUPHAR/BPS) for a given UniProt ID.
    Extracts G-protein coupling (transduction).
    
    Args:
        uniprot_id: UniProt accession ID (e.g., "P08908")
        
    Returns:
        dict with keys: "target_id", "g_proteins" (list of strings)
    """
    if not uniprot_id:
        return {"target_id": None, "g_proteins": []}
        
    try:
        # 1. First, find the IUPHAR target ID via UniProt accession
        search_url = f"{IUPHAR_API_BASE}/targets"
        params = {"accession": uniprot_id}
        
        response = request_with_timeout(search_url, params=params)
        
        if response.status_code == 404:
            logger.debug(f"UniProt ID {uniprot_id} not found in IUPHAR")
            return {"target_id": None, "g_proteins": []}
            
        targets = response.json()
        if not targets or not isinstance(targets, list):
            return {"target_id": None, "g_proteins": []}
            
        target_id = targets[0].get("targetId")
        if not target_id:
            return {"target_id": None, "g_proteins": []}
            
        # 2. Extract transduction data (G-protein coupling)
        g_proteins = _fetch_transduction(target_id)
        
        logger.debug(f"IUPHAR: Found target {target_id} with {len(g_proteins)} G-proteins for {uniprot_id}")
        return {
            "target_id": target_id,
            "g_proteins": g_proteins
        }
        
    except requests.exceptions.Timeout:
        logger.warning(f"IUPHAR API timeout for {uniprot_id}")
    except requests.exceptions.RequestException as e:
        logger.warning(f"IUPHAR API error for {uniprot_id}: {e}")
    except Exception as e:
        logger.warning(f"IUPHAR parsing error for {uniprot_id}: {e}")
        
    return {"target_id": None, "g_proteins": []}


def _fetch_transduction(target_id: int) -> list:
    """Helper to fetch and clean transduction data (G-proteins)."""
    transduction_url = f"{IUPHAR_API_BASE}/targets/{target_id}/transduction"
    g_proteins = []
    
    try:
        res = request_with_timeout(transduction_url)
        if res.status_code == 200:
            data = res.json()
            for entry in data:
                transducer_raw = entry.get("transducers", "")
                if transducer_raw:
                    # Clean the HTML tags like <sub>i</sub>/G<sub>o</sub> family
                    # to make it readable: "Gi/Go"
                    clean_text = re.sub(r"<[^>]+>", "", transducer_raw)
                    clean_text = clean_text.replace(" family", "").strip()
                    if clean_text not in g_proteins:
                        g_proteins.append(clean_text)
    except Exception as e:
        logger.debug(f"Failed to fetch transduction for IUPHAR target {target_id}: {e}")
        
    return g_proteins
