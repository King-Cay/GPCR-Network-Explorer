from utils.http import fetch_json
import requests

def get_reactome_pathways(uniprot_id):
    url = f"https://rest.uniprot.org/uniprotkb/{uniprot_id}"

    try:
        data = fetch_json(url)
        if not data:
            return []
    except requests.exceptions.HTTPError as e:
        code = e.response.status_code

        # 404 = protein not found
        if code == 404:
            return []

        # Other errors → ignore
        return []

    except Exception:
        # Timeout, network issues, etc.
        return []

    # Extract Reactome pathways from cross-references
    pathways = []
    cross_refs = data.get("uniProtKBCrossReferences", [])
    
    for ref in cross_refs:
        if ref.get("database") == "Reactome":
            # Find pathway name in properties
            pathway_name = ""
            properties = ref.get("properties", [])
            for prop in properties:
                if prop.get("key") == "PathwayName":
                    pathway_name = prop.get("value", "")
                    break
            
            pathways.append({
                "pathway_id": ref.get("id"),
                "name": pathway_name,
                "species": "Homo sapiens"  # Assuming human, as Reactome focuses on human
            })

    return pathways
