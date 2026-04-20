def get_drugbank_ligands(uniprot_id, api_key):
    url = f"https://api.drugbank.com/v1/us/drugs?targets={uniprot_id}"
    headers = {"Authorization": f"Bearer {api_key}"}
    return fetch_json(url, headers=headers)
