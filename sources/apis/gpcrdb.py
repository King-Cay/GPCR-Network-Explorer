"""GPCRdb API — GPCR classification, family, and structural data"""

import requests
from utils.http import fetch_json
from utils import get_logger

logger = get_logger(__name__)

GPCRDB_BASE = "https://gpcrdb.org/services"


def get_gpcrdb_receptor(uniprot_id: str) -> dict:
    """
    Get GPCR classification and metadata from GPCRdb.

    Args:
        uniprot_id: UniProt accession ID (e.g., "P07550")

    Returns:
        dict with: class, family, entry_name, genes, structures_count, 
                   g_protein_coupling (empty — not available via GPCRdb API, 
                   will be populated from IUPHAR/BPS in Phase 2)
    """
    empty_result = {
        "class": None,
        "family": None,
        "entry_name": None,
        "genes": [],
        "tm_domains": [],
        "g_protein_coupling": [],
        "structures": [],
    }

    # Step 1: Resolve UniProt ID -> GPCRdb entry name
    lookup_url = f"{GPCRDB_BASE}/protein/accession/{uniprot_id}/"
    try:
        lookup = fetch_json(lookup_url)
        entry_name = lookup.get("entry_name")
        if not entry_name:
            logger.debug(f"No entry_name found for {uniprot_id}")
            return empty_result
    except Exception:
        logger.debug(f"Receptor {uniprot_id} not found in GPCRdb")
        return empty_result

    # Step 2: Get full protein details using entry name
    protein_url = f"{GPCRDB_BASE}/protein/{entry_name}/"
    try:
        data = fetch_json(protein_url)
    except Exception as e:
        logger.warning(f"GPCRdb protein fetch error for {entry_name}: {e}")
        return empty_result

    # Parse the family code (e.g., "001_001_003_008")
    family_code = data.get("family", "")
    gpcr_class = _parse_class_from_family(family_code)

    # Step 3: Get structure count for this receptor
    structures = []
    try:
        struct_url = f"{GPCRDB_BASE}/structure/protein/{entry_name}/"
        struct_data = fetch_json(struct_url)
        if isinstance(struct_data, list):
            structures = [
                {
                    "pdb_code": s.get("pdb_code"),
                    "resolution": s.get("resolution"),
                    "state": s.get("state"),
                    "type": s.get("type"),
                    "ligands": s.get("ligands", []),
                }
                for s in struct_data
            ]
            logger.debug(f"GPCRdb: {len(structures)} structures for {entry_name}")
    except Exception as e:
        logger.debug(f"GPCRdb structures error for {entry_name}: {e}")

    result = {
        "class": gpcr_class,
        "family": family_code,
        "entry_name": entry_name,
        "genes": data.get("genes", []),
        "tm_domains": [],  # Residues endpoint available but heavy
        "g_protein_coupling": [],  # NOTE: Not available via GPCRdb REST API — will come from IUPHAR in Phase 2
        "structures": structures,
    }

    logger.debug(f"GPCRdb: {entry_name} -> class={gpcr_class}, family={family_code}, {len(structures)} structures")
    return result


def _parse_class_from_family(family_code: str) -> str:
    """
    Parse GPCR class from GPCRdb family code.
    
    Family codes follow the pattern: class_ligandtype_receptorfamily_subtype
    e.g., "001_001_003_008" = Class A, Aminergic, Adrenoceptor, Beta
    """
    if not family_code:
        return None

    parts = family_code.split("_")
    if not parts:
        return None

    class_map = {
        "001": "Class A (Rhodopsin)",
        "002": "Class B1 (Secretin)",
        "003": "Class B2 (Adhesion)",
        "004": "Class C (Glutamate)",
        "005": "Class F (Frizzled)",
        "006": "Class T (Taste 2)",
        "007": "Other",
    }

    return class_map.get(parts[0], f"Unknown ({parts[0]})")
