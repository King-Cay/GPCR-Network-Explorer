"""TCGA/GDC API — Cancer mutations from the Genomic Data Commons"""

import requests
from utils import get_logger

logger = get_logger(__name__)

GDC_API_BASE = "https://api.gdc.cancer.gov"


def get_tcga_mutations(gene_symbol: str, project_id: str = "TCGA-GBM") -> list:
    """
    Get somatic mutations for a gene from TCGA via the GDC API.

    Args:
        gene_symbol: HGNC gene symbol (e.g., "GPER1", "HTR1A")
        project_id: Optional TCGA project filter (e.g., "TCGA-GBM" for glioblastoma)

    Returns:
        List of dicts with mutation details:
        [{
            "mutation_type": str,    # "SNP", "DEL", "INS"
            "position": int,
            "reference_allele": str,
            "alternate_allele": str,
            "consequence": str,      # "missense_variant", etc.
            "tcga_samples": int,     # Number of affected cases
            "cancer_types": list,    # e.g., ["GBM", "LGG"]
        }]
    """
    url = f"{GDC_API_BASE}/ssms"

    # Build filter for gene symbol
    filters = {
        "op": "and",
        "content": [
            {
                "op": "in",
                "content": {
                    "field": "consequence.transcript.gene.symbol",
                    "value": [gene_symbol]
                }
            }
        ]
    }

    # Optionally filter by TCGA project (e.g., TCGA-GBM)
    if project_id:
        filters["content"].append({
            "op": "in",
            "content": {
                "field": "occurrence.case.project.project_id",
                "value": [project_id]
            }
        })

    params = {
        "filters": _encode_filters(filters),
        "fields": (
            "ssm_id,"
            "mutation_type,"
            "chromosome,"
            "start_position,"
            "reference_allele,"
            "tumor_allele,"
            "consequence.transcript.consequence_type,"
            "consequence.transcript.gene.symbol,"
            "occurrence.case.project.project_id"
        ),
        "size": 100,
    }

    try:
        response = requests.get(url, params=params, timeout=15)

        if response.status_code == 404:
            logger.debug(f"No TCGA mutations for {gene_symbol}")
            return []

        response.raise_for_status()
        data = response.json()

    except requests.exceptions.Timeout:
        logger.warning(f"GDC API timeout for {gene_symbol}")
        return []
    except requests.exceptions.RequestException as e:
        logger.warning(f"GDC API error for {gene_symbol}: {e}")
        return []
    except Exception as e:
        logger.warning(f"GDC parse error for {gene_symbol}: {e}")
        return []

    # Parse mutations from response
    hits = data.get("data", {}).get("hits", [])
    mutations = []

    for hit in hits:
        # Extract consequence type
        consequence = "unknown"
        consequences = hit.get("consequence", [])
        if consequences:
            for c in consequences:
                transcript = c.get("transcript", {})
                if transcript.get("gene", {}).get("symbol") == gene_symbol:
                    consequence = transcript.get("consequence_type", "unknown")
                    break
            else:
                # Fallback to first consequence
                consequence = consequences[0].get("transcript", {}).get("consequence_type", "unknown")

        # Extract cancer types from occurrences
        cancer_types = set()
        for occ in hit.get("occurrence", []):
            proj = occ.get("case", {}).get("project", {}).get("project_id", "")
            if proj.startswith("TCGA-"):
                cancer_types.add(proj.replace("TCGA-", ""))

        mutations.append({
            "mutation_type": hit.get("mutation_type", "unknown"),
            "position": hit.get("start_position"),
            "reference_allele": hit.get("reference_allele"),
            "alternate_allele": hit.get("tumor_allele"),
            "consequence": consequence,
            "tcga_samples": len(hit.get("occurrence", [])),
            "cancer_types": sorted(cancer_types) if cancer_types else [],
        })

    logger.debug(f"TCGA: {len(mutations)} mutations found for {gene_symbol}")
    return mutations


def _encode_filters(filters: dict) -> str:
    """Encode filters dict as JSON string for GDC API query parameter."""
    import json
    return json.dumps(filters)


def get_tcga_clinical_data(gene_symbol: str, project_id: str = "TCGA-GBM") -> dict:
    """
    Get basic clinical survival data for cases with mutations in the given gene
    within a specific TCGA project.

    Args:
        gene_symbol: HGNC gene symbol (e.g., "GPER1")
        project_id: TCGA project filter (default: "TCGA-GBM")

    Returns:
        dict with clinical stats:
        {
            "cases_with_mutation": int,
            "average_days_to_death": float or None,
            "vital_status_breakdown": dict
        }
    """
    url = f"{GDC_API_BASE}/cases"

    filters = {
        "op": "and",
        "content": [
            {
                "op": "in",
                "content": {
                    "field": "project.project_id",
                    "value": [project_id]
                }
            },
            {
                "op": "in",
                "content": {
                    "field": "gene.symbol",
                    "value": [gene_symbol]
                }
            }
        ]
    }

    params = {
        "filters": _encode_filters(filters),
        "expand": "diagnoses",
        "size": 100,
    }

    result = {
        "cases_with_mutation": 0,
        "average_days_to_death": None,
        "vital_status_breakdown": {"Alive": 0, "Dead": 0, "Not Reported": 0}
    }

    try:
        response = requests.get(url, params=params, timeout=15)
        
        if response.status_code == 404:
            return result
            
        response.raise_for_status()
        data = response.json()
        
    except Exception as e:
        logger.warning(f"GDC Clinical API error for {gene_symbol}: {e}")
        return result

    hits = data.get("data", {}).get("hits", [])
    result["cases_with_mutation"] = len(hits)
    
    if not hits:
        return result

    valid_days = []
    
    for case in hits:
        diagnoses = case.get("diagnoses", [])
        if diagnoses:
            diag = diagnoses[0]
            status = diag.get("vital_status", "Not Reported")
            
            if status in result["vital_status_breakdown"]:
                result["vital_status_breakdown"][status] += 1
            else:
                result["vital_status_breakdown"][status] = 1
                
            days = diag.get("days_to_death")
            if days is not None:
                valid_days.append(float(days))

    if valid_days:
        result["average_days_to_death"] = sum(valid_days) / len(valid_days)
        
    logger.debug(f"TCGA Clinical: {result['cases_with_mutation']} GBM cases w/ {gene_symbol} mutation, Avg survival={result['average_days_to_death']}")
    return result
