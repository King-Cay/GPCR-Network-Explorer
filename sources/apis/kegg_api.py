"""
KEGG API integration for metabolic and signaling pathways.
"""

import requests
from utils.http import request_with_timeout
from utils import get_logger

logger = get_logger(__name__)

KEGG_API_BASE = "http://rest.kegg.jp"

# Cache for pathway names to avoid fetching the full list on every call
_kegg_pathway_names_cache = {}


def get_kegg_pathways(uniprot_id: str) -> list:
    """
    Fetch KEGG pathways for a given UniProt ID.
    
    Args:
        uniprot_id: UniProt accession ID (e.g., "P08908")
        
    Returns:
        List of dicts representing pathways:
        [{"pathway_id": str, "name": str, "source": "KEGG"}]
    """
    if not uniprot_id:
        return []
        
    pathways = []
    
    try:
        # 1. Convert UniProt ID to KEGG gene ID
        conv_url = f"{KEGG_API_BASE}/conv/genes/up:{uniprot_id}"
        conv_res = request_with_timeout(conv_url)
        
        if conv_res.status_code != 200 or not conv_res.text.strip():
            logger.debug(f"UniProt ID {uniprot_id} not found in KEGG mapping")
            return []
            
        # Response format: "up:P08908\thsa:3350"
        parts = conv_res.text.strip().split("\t")
        if len(parts) != 2:
            return []
            
        kegg_gene_id = parts[1]
        
        # 2. Get pathways linked to this gene
        link_url = f"{KEGG_API_BASE}/link/pathway/{kegg_gene_id}"
        link_res = request_with_timeout(link_url)
        
        if link_res.status_code != 200 or not link_res.text.strip():
            return []
            
        # Response format: "hsa:3350\tpath:hsa04024"
        lines = link_res.text.strip().split("\n")
        pathway_ids = []
        for line in lines:
            line_parts = line.split("\t")
            if len(line_parts) == 2:
                # Remove "path:" prefix
                p_id = line_parts[1].replace("path:", "")
                pathway_ids.append(p_id)
                
        # 3. Resolve pathway names
        _ensure_pathway_names()
        
        for p_id in pathway_ids:
            name = _kegg_pathway_names_cache.get(p_id, f"KEGG Pathway {p_id}")
            # Clean up the name (remove the organism suffix like " - Homo sapiens (human)")
            name = name.split(" - Homo sapiens")[0].strip()
            
            pathways.append({
                "pathway_id": p_id,
                "name": name,
                "source": "KEGG"
            })
            
        logger.debug(f"KEGG: Found {len(pathways)} pathways for {uniprot_id}")
        return pathways
        
    except requests.exceptions.RequestException as e:
        logger.warning(f"KEGG API request error for {uniprot_id}: {e}")
    except Exception as e:
        logger.warning(f"KEGG parsing error for {uniprot_id}: {e}")
        
    return []


def _ensure_pathway_names():
    """Fetches and caches all human pathway names from KEGG if not already done."""
    global _kegg_pathway_names_cache
    
    if _kegg_pathway_names_cache:
        return
        
    try:
        url = f"{KEGG_API_BASE}/list/pathway/hsa"
        res = request_with_timeout(url)
        
        if res.status_code == 200:
            lines = res.text.strip().split("\n")
            for line in lines:
                parts = line.split("\t")
                if len(parts) == 2:
                    p_id, p_name = parts[0], parts[1]
                    _kegg_pathway_names_cache[p_id] = p_name
    except Exception as e:
        logger.warning(f"Failed to fetch KEGG pathway names: {e}")
