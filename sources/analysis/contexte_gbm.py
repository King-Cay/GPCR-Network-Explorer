"""
Analyse contextuelle du Glioblastome Multiforme (GBM).
Permet de tagger les ligands et récepteurs pertinents pour la maladie.
"""

def process_gbm_context(db_json: dict) -> dict:
    """
    Parcourt la base de données finalisée et ajoute un tag 'gbm_relevant' 
    aux ligands associés à des récepteurs actifs dans le contexte du GBM.
    
    Un récepteur est considéré pertinent pour le GBM s'il :
    1. Présente des mutations dans la cohorte TCGA-GBM
    2. A une expression modérée à forte dans les tissus cérébraux (GTEx)
    
    Args:
        db_json: Le dictionnaire JSON contenant toute la base de données.
        
    Returns:
        dict: La base de données mise à jour avec les tags de contexte.
    """
    gtex_brain_tissues = [
        "Brain - Amygdala", "Brain - Anterior cingulate cortex (BA24)",
        "Brain - Caudate (basal ganglia)", "Brain - Cerebellar Hemisphere",
        "Brain - Cerebellum", "Brain - Cortex", "Brain - Frontal Cortex (BA9)",
        "Brain - Hippocampus", "Brain - Hypothalamus", 
        "Brain - Nucleus accumbens (basal ganglia)", "Brain - Putamen (basal ganglia)",
        "Brain - Spinal cord (cervical c-1)", "Brain - Substantia nigra"
    ]
    
    gbm_receptors = set()
    
    # 1. Identifier les récepteurs pertinents
    for uid, entry in db_json.get("receptors", {}).items():
        is_relevant = False
        
        # Critère A: Mutations dans TCGA-GBM
        tcga_muts = entry.get("mutations", {}).get("tcga", [])
        if tcga_muts and len(tcga_muts) > 0:
            is_relevant = True
            
        # Critère B: Expression dans le cerveau (baseline pour le GBM)
        # S'il n'y a pas de mutation mais une forte expression cérébrale, on le garde
        if not is_relevant:
            gtex_data = entry.get("expression", {}).get("gtex", [])
            for ts in gtex_data:
                if ts.get("tissue") in gtex_brain_tissues and float(ts.get("expression_level", 0)) > 5.0:
                    is_relevant = True
                    break
                    
        if is_relevant:
            gbm_receptors.add(uid)
            entry["gbm_context"] = {
                "is_relevant": True,
                "reason": "Mutated in TCGA-GBM or highly expressed in normal brain tissue."
            }
            
    # 2. Tagger les ligands associés
    ligands_tagged = 0
    for edge in db_json.get("edges", {}).get("receptor_ligand", []):
        receptor_id = edge.get("receptor_id")
        ligand_id = edge.get("ligand_id")
        
        if receptor_id in gbm_receptors and ligand_id:
            ligand = db_json.get("ligands", {}).get(ligand_id)
            if ligand:
                if "gbm_relevant" not in ligand:
                    ligand["gbm_relevant"] = True
                    ligands_tagged += 1
                    
    # Log de l'analyse
    db_json["metadata"]["gbm_analysis"] = {
        "receptors_flagged": len(gbm_receptors),
        "ligands_flagged": ligands_tagged
    }
    
    return db_json
