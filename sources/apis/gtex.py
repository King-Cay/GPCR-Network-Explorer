"""GTEx API — Tissue-level gene expression data"""

import requests
from utils import get_logger

logger = get_logger(__name__)

GTEX_API_BASE = "https://gtexportal.org/api/v2"


def _resolve_gencode_id(gene_symbol: str) -> str:
    """
    Resolve a gene symbol (e.g., "HTR1A") to a Gencode ID (e.g., "ENSG00000178394.4")
    using the GTEx reference gene API.

    Returns:
        Gencode ID string or None if not found.
    """
    url = f"{GTEX_API_BASE}/reference/gene"
    params = {"geneId": gene_symbol, "datasetId": "gtex_v8"}

    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
        genes = data.get("data", [])
        if genes:
            gencode_id = genes[0].get("gencodeId")
            logger.debug(f"Resolved {gene_symbol} -> {gencode_id}")
            return gencode_id
    except Exception as e:
        logger.warning(f"GTEx gene lookup failed for {gene_symbol}: {e}")

    return None


def get_gtex_expression(gene_symbol: str) -> list:
    """
    Get median gene expression across tissues from GTEx.

    Args:
        gene_symbol: HGNC gene symbol (e.g., "HTR1A", "GPER1")

    Returns:
        List of dicts: [{"tissue": str, "expression_level": float, "unit": "TPM"}]
        Returns empty list on error or if gene not found.
    """
    # GTEx requires a Gencode ID, resolve from gene symbol
    gencode_id = _resolve_gencode_id(gene_symbol)
    if not gencode_id:
        logger.debug(f"Could not resolve Gencode ID for {gene_symbol}")
        return []

    url = f"{GTEX_API_BASE}/expression/medianGeneExpression"
    params = {
        "gencodeId": gencode_id,
        "datasetId": "gtex_v8",
    }

    try:
        response = requests.get(url, params=params, timeout=15)

        if response.status_code == 404:
            logger.debug(f"Gene {gene_symbol} ({gencode_id}) not found in GTEx expression data")
            return []

        response.raise_for_status()
        data = response.json()

    except requests.exceptions.Timeout:
        logger.warning(f"GTEx API timeout for {gene_symbol}")
        return []
    except requests.exceptions.RequestException as e:
        logger.warning(f"GTEx API error for {gene_symbol}: {e}")
        return []
    except Exception as e:
        logger.warning(f"GTEx parse error for {gene_symbol}: {e}")
        return []

    # Parse response — GTEx v2 returns {"data": [...]}
    raw_data = data.get("data", [])

    if not isinstance(raw_data, list):
        logger.debug(f"Unexpected GTEx response format for {gene_symbol}")
        return []

    expression_list = []
    for entry in raw_data:
        tissue = entry.get("tissueSiteDetailId") or entry.get("tissueId")
        median_tpm = entry.get("median")

        if tissue and median_tpm is not None:
            try:
                expression_list.append({
                    "tissue": tissue,
                    "expression_level": float(median_tpm),
                    "unit": "TPM",
                })
            except (ValueError, TypeError):
                continue

    logger.debug(f"GTEx: {len(expression_list)} tissues found for {gene_symbol}")
    return expression_list
