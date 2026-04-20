# sources/chembl.py
import requests

def get_chembl_target(uniprot_id):
    """Retourne le target_chembl_id associé à un UniProt ID."""
    url = f"https://www.ebi.ac.uk/chembl/api/data/target.json?target_components__accession={uniprot_id}"

    try:
        data = requests.get(url, timeout=10).json()
    except Exception:
        return None

    targets = data.get("targets", [])
    if not targets:
        return None

    return targets[0].get("target_chembl_id")


def get_chembl_ligands(uniprot_id):
    """Retourne les ligands ChEMBL associés à un GPCR."""
    chembl_id = get_chembl_target(uniprot_id)
    if not chembl_id:
        return []

    url = f"https://www.ebi.ac.uk/chembl/api/data/activity.json?target_chembl_id={chembl_id}&limit=1000"

    try:
        data = requests.get(url, timeout=10).json()
    except Exception:
        return []

    ligands = []
    for act in data.get("activities", []):
        k={
            "ligand_id": act.get("molecule_chembl_id"),
            "name": act.get("molecule_pref_name"),
            "type": act.get("standard_type"),
            "affinity": {
                "type": act.get("standard_type"),
                "value": act.get("standard_value"),
                "unit": act.get("standard_units")
            }
        }
        ligands.append(k)
    return ligands

get_chembl_ligands("P08908")