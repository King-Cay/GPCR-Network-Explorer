"""
Multi-source data aggregation for GPCRs with robust error handling
"""

import time
from typing import Dict, Any, Optional
from sources.apis.uniprot import get_uniprot_entry
from sources.apis.gpcrdb import get_gpcrdb_receptor
from sources.apis.reactome import get_reactome_pathways
from sources.apis.alphafold import get_alphafold_model
from sources.apis.pdb_fetch import get_pdb_structures
from sources.apis.gtex import get_gtex_expression
from sources.apis.tcga import get_tcga_mutations, get_tcga_clinical_data
from sources.apis.chembl import get_chembl_ligands
from sources.apis.string_api import get_string_interactions
from sources.apis.iuphar_api import get_iuphar_data
from sources.apis.kegg_api import get_kegg_pathways
from utils import build_receptor_json, get_logger

logger = get_logger(__name__)


def retry_with_backoff(func, *args, max_retries: int = 3, base_delay: float = 1.0, **kwargs) -> Any:
    """Execute function with automatic retry and exponential backoff."""
    for attempt in range(max_retries):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            if attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt)
                logger.warning(
                    f"Attempt {attempt + 1}/{max_retries} failed for {func.__name__}({args}). "
                    f"Retrying in {delay}s: {str(e)}"
                )
                time.sleep(delay)
            else:
                logger.error(
                    f"Final failure after {max_retries} attempts for {func.__name__}({args}): {str(e)}"
                )
                return None
    return None


def build_full_entry(uniprot_id: str) -> Dict[str, Any]:
    """Build complete entry for GPCR by aggregating data from multiple sources."""
    logger.info(f"Fetching data for GPCR: {uniprot_id}")
    
    uniprot_data = retry_with_backoff(get_uniprot_entry, uniprot_id)
    if not uniprot_data:
        logger.error(f"Failed to fetch UniProt data for {uniprot_id}. Skipping.")
        return {}
    
    gene_symbol = uniprot_data.get("gene_symbol")
    logger.debug(f"Gene symbol: {gene_symbol}")
    
    gpcrdb_data = {}
    try:
        gpcrdb_data = retry_with_backoff(get_gpcrdb_receptor, uniprot_id) or {}
        logger.debug(f"GPCRdb data fetched for {uniprot_id}")
    except Exception as e:
        logger.warning(f"GPCRdb error for {uniprot_id}: {e}")
    
    reactome_data = {}
    try:
        reactome_data = retry_with_backoff(get_reactome_pathways, uniprot_id) or {}
        logger.debug(f"Reactome pathways fetched for {uniprot_id}")
    except Exception as e:
        logger.warning(f"Reactome error for {uniprot_id}: {e}")
    
    pdb_data = {}
    try:
        pdb_data = retry_with_backoff(get_pdb_structures, uniprot_id) or {}
        logger.debug(f"PDB structures fetched for {uniprot_id}")
    except Exception as e:
        logger.warning(f"PDB error for {uniprot_id}: {e}")
    
    af_model = {}
    try:
        af_model = retry_with_backoff(get_alphafold_model, uniprot_id) or {}
        logger.debug(f"AlphaFold model fetched for {uniprot_id}")
    except Exception as e:
        logger.warning(f"AlphaFold error for {uniprot_id}: {e}")
    
    ligands = {}
    try:
        ligands = retry_with_backoff(get_chembl_ligands, uniprot_id) or {}
        logger.debug(f"ChEMBL ligands fetched for {uniprot_id}")
    except Exception as e:
        logger.warning(f"ChEMBL error for {uniprot_id}: {e}")
    
    gtex = {}
    tcga = {}
    if gene_symbol:
        try:
            gtex = retry_with_backoff(get_gtex_expression, gene_symbol) or {}
            logger.debug(f"GTEx data fetched for {gene_symbol}")
        except Exception as e:
            logger.warning(f"GTEx error for {gene_symbol}: {e}")
        
        try:
            tcga_mutations = retry_with_backoff(get_tcga_mutations, gene_symbol) or []
            logger.debug(f"TCGA mutations fetched for {gene_symbol}")
        except Exception as e:
            logger.warning(f"TCGA mutations error for {gene_symbol}: {e}")
            tcga_mutations = []
            
        try:
            tcga_clinical = retry_with_backoff(get_tcga_clinical_data, gene_symbol) or {}
            logger.debug(f"TCGA clinical data fetched for {gene_symbol}")
        except Exception as e:
            logger.warning(f"TCGA clinical error for {gene_symbol}: {e}")
            tcga_clinical = {}
            
        tcga = {
            "mutations": tcga_mutations,
            "clinical": tcga_clinical
        }
    else:
        logger.debug(f"No gene_symbol for {uniprot_id}, skipping GTEx/TCGA")
    
    # --- Phase 2: Secondary APIs ---
    iuphar = {}
    kegg = []
    string_data = []
    
    try:
        iuphar = retry_with_backoff(get_iuphar_data, uniprot_id) or {}
        logger.debug(f"IUPHAR data fetched for {uniprot_id}")
    except Exception as e:
        logger.warning(f"IUPHAR error for {uniprot_id}: {e}")
        
    try:
        kegg = retry_with_backoff(get_kegg_pathways, uniprot_id) or []
        logger.debug(f"KEGG pathways fetched for {uniprot_id}")
    except Exception as e:
        logger.warning(f"KEGG error for {uniprot_id}: {e}")
        
    if gene_symbol:
        try:
            string_data = retry_with_backoff(get_string_interactions, gene_symbol) or []
            logger.debug(f"STRING interactions fetched for {gene_symbol}")
        except Exception as e:
            logger.warning(f"STRING error for {gene_symbol}: {e}")

    try:
        result = build_receptor_json(
            uniprot_data,
            gpcrdb_data,
            reactome_data,
            pdb_data,
            af_model,
            gtex,
            tcga,
            ligands,
            string_data=string_data,
            iuphar_data=iuphar,
            kegg_data=kegg
        )
        logger.info(f"Complete entry built for {uniprot_id}")
        return result
    except Exception as e:
        logger.error(f"Error building entry for {uniprot_id}: {e}")
        return uniprot_data
