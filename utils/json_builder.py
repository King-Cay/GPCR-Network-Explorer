# utils/json_builder.py
def build_receptor_json(
    uniprot_data,
    gpcrdb_data,
    reactome_data,
    pdb_data,
    af_model,
    gtex_data,
    tcga_data,
    ligands,
    string_data=None,
    iuphar_data=None,
    kegg_data=None
):
    # Safe fallback if not provided
    string_data = string_data or []
    iuphar_data = iuphar_data or {}
    kegg_data = kegg_data or []
    
    # Combine pathways from Reactome and KEGG
    all_pathways = list(reactome_data) if reactome_data else []
    for kp in kegg_data:
        # Avoid exact duplicates if source/name overlap
        if not any(p.get("pathway_id") == kp.get("pathway_id") for p in all_pathways):
            all_pathways.append(kp)
            
    # Combine G-proteins
    g_proteins = list(gpcrdb_data.get("g_protein_coupling", []))
    for gp in iuphar_data.get("g_proteins", []):
        if gp not in g_proteins:
            g_proteins.append(gp)

    return {
        "receptor_id": uniprot_data.get("receptor_id"),
        "name": uniprot_data.get("name"),
        "gene_symbol": uniprot_data.get("gene_symbol"),

        "class": gpcrdb_data.get("class"),
        "family": gpcrdb_data.get("family"),

        "sequence": uniprot_data.get("sequence"),
        "tm_domains": gpcrdb_data.get("tm_domains", []),

        "structures": {
            "pdb_ids": pdb_data,
            "alphafold_model": af_model
        },

        "g_protein_coupling": g_proteins,

        "mutations": {
            "uniprot": uniprot_data.get("mutations", []),
            "tcga": tcga_data.get("mutations", []) if isinstance(tcga_data, dict) else tcga_data
        },

        "expression": {
            "gtex": gtex_data,
            "tcga_clinical": tcga_data.get("clinical", {}) if isinstance(tcga_data, dict) else {}
        },

        "pathways": all_pathways,
        "ligands": ligands,
        "ppi_interactions": string_data
    }
