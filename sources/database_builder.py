import json
from sources.config import DATA_DIR, MAX_GPCR, GPCR_IDS_FILE, JSON_DATABASE_FILE
from sources.data_fetcher import build_full_entry
from sources.db import init_db, get_session, RepositoryReceptor, RepositoryGene, RepositoryLigand, RepositoryPathway
from sources.db import RepositoryInteraction, RepositoryGProtein
from utils import get_logger

logger = get_logger(__name__)

try:
    with open(GPCR_IDS_FILE, "r", encoding="utf-8") as f:
        GPCR_LIST = json.load(f)
    
    GPCR_LIST = GPCR_LIST[:MAX_GPCR]
    logger.info(f"{len(GPCR_LIST)} GPCRs to process (MAX_GPCR={MAX_GPCR})")
    
except FileNotFoundError:
    logger.error(f"File {GPCR_IDS_FILE} not found")
    GPCR_LIST = []
except json.JSONDecodeError as e:
    logger.error(f"JSON parse error: {e}")
    GPCR_LIST = []

GPCR_LIST = GPCR_LIST[:10]  # for testing

def insert_receptor_to_sqlite(session, uid: str, entry: dict) -> bool:
    """
    Insert receptor and all relations into SQLite.
    Uses savepoints to allow individual entity failures without rolling back the receptor.
    
    Args:
        session: SQLAlchemy session
        uid: UniProt ID
        entry: Data dict from build_full_entry()
    
    Returns:
        True if successful, False otherwise
    """
    try:
        # Check if receptor already exists, skip if so
        existing = RepositoryReceptor.get_by_id(session, uid)
        if existing:
            logger.debug(f"Receptor {uid} already exists, skipping")
            return True
        
        # Insert receptor
        receptor = RepositoryReceptor.create(
            session,
            uniprot_id=uid,
            name=entry.get("name", uid),
            gene_symbol=entry.get("gene_symbol") or "unknown",
            class_name=entry.get("class") or "unknown",
            family=entry.get("family"),
            sequence=entry.get("sequence"),
            length=len(entry.get("sequence", "")) if entry.get("sequence") else None,
        )
        session.add(receptor)
        session.flush()  # Ensure receptor is created before foreign key references
        logger.debug(f"Receptor {uid} inserted into SQLite")
        
        # Insert gene if present
        gene_symbol = entry.get("gene_symbol")
        if gene_symbol:
            savepoint = session.begin_nested()
            try:
                from sources.db.models import Gene
                
                existing_gene = session.query(Gene).filter_by(gene_id=gene_symbol).first()
                if not existing_gene:
                    gene = RepositoryGene.create(session, gene_id=gene_symbol, symbol=gene_symbol)
                    session.add(gene)
                    session.flush()
                    logger.debug(f"Gene {gene_symbol} inserted")
                savepoint.commit()
            except Exception as e:
                savepoint.rollback()
                logger.debug(f"Gene insert skipped: {e}")
        
        # Insert pathways
        pathways = entry.get("pathways", [])
        for p in pathways:
            savepoint = session.begin_nested()
            try:
                pathway_id = p.get("pathway_id")
                if pathway_id:
                    from sources.db.models import Pathway
                    
                    existing_pathway = session.query(Pathway).filter_by(pathway_id=pathway_id).first()
                    if not existing_pathway:
                        pathway = RepositoryPathway.create(
                            session,
                            pathway_id=pathway_id,
                            name=p.get("name", ""),
                            database="Reactome"
                        )
                        session.add(pathway)
                        session.flush()
                        logger.debug(f"Pathway {pathway_id} inserted")
                savepoint.commit()
            except Exception as e:
                savepoint.rollback()
                logger.debug(f"Pathway insert skipped: {e}")
        
        # Insert ligands and interactions
        ligands = entry.get("ligands", [])
        for lig in ligands:
            savepoint = session.begin_nested()
            try:
                ligand_id = lig.get("ligand_id")
                if ligand_id:
                    from sources.db.models import Ligand
                    
                    # Try to use existing ligand first, or create new one
                    existing_ligand = session.query(Ligand).filter_by(ligand_id=ligand_id).first()
                    if not existing_ligand:
                        ligand = RepositoryLigand.create(
                            session,
                            ligand_id=ligand_id,
                            name=lig.get("name", ""),
                            ligand_type=lig.get("type", "unknown")
                        )
                        session.add(ligand)
                    
                    session.flush()
                    logger.debug(f"Ligand {ligand_id} ready")
                    
                    # Extract affinity value safely (can be dict, float, None, or nested)
                    affinity_val = lig.get("affinity")
                    affinity_numeric = None
                    if affinity_val:
                        if isinstance(affinity_val, dict):
                            affinity_numeric = affinity_val.get("value")
                        else:
                            affinity_numeric = affinity_val
                    
                    # Convert to float if numeric
                    try:
                        affinity_numeric = float(affinity_numeric) if affinity_numeric else None
                    except (TypeError, ValueError):
                        affinity_numeric = None
                    
                    # Insert interaction
                    interaction = RepositoryInteraction.create(
                        session,
                        receptor_uniprot_id=uid,
                        ligand_id=ligand_id,
                        interaction_type=lig.get("type", "binding"),
                        affinity_value=affinity_numeric
                    )
                    session.add(interaction)
                    session.flush()
                    logger.debug(f"Interaction for ligand {ligand_id} inserted")
                
                savepoint.commit()
            except Exception as e:
                savepoint.rollback()
                logger.debug(f"Ligand processing skipped: {e}")
        
        # ====== NEW: Insert structures (PDB + AlphaFold) ======
        _insert_structures(session, uid, entry)
        
        # ====== NEW: Insert G-proteins ======
        _insert_gproteins(session, uid, entry)
        
        # ====== NEW: Insert expression data (GTEx) ======
        _insert_expression(session, uid, gene_symbol, entry)
        
        # ====== NEW: Insert mutations (TCGA) ======
        _insert_mutations(session, uid, gene_symbol, entry)
        
        return True
    
    except Exception as e:
        logger.warning(f"Error inserting receptor {uid} to SQLite: {e}")
        return False


def _insert_structures(session, uid: str, entry: dict):
    """Insert PDB structures and AlphaFold model into structures table."""
    from sources.db.models import Structure
    
    structures_data = entry.get("structures", {})
    
    # Insert PDB structures
    pdb_ids = structures_data.get("pdb_ids", [])
    if isinstance(pdb_ids, list):
        for pdb_id in pdb_ids:
            if not pdb_id:
                continue
            savepoint = session.begin_nested()
            try:
                existing = session.query(Structure).filter_by(pdb_id=pdb_id).first()
                if not existing:
                    structure = Structure(
                        receptor_uniprot_id=uid,
                        pdb_id=pdb_id,
                        structure_type="PDB",
                    )
                    session.add(structure)
                    session.flush()
                    logger.debug(f"PDB structure {pdb_id} inserted for {uid}")
                savepoint.commit()
            except Exception as e:
                savepoint.rollback()
                logger.debug(f"PDB structure insert skipped ({pdb_id}): {e}")
    
    # Insert AlphaFold model
    af_data = structures_data.get("alphafold_model", {})
    if isinstance(af_data, dict) and af_data.get("exists"):
        savepoint = session.begin_nested()
        try:
            af_url = af_data.get("url", "")
            # Check no duplicate AlphaFold entry for this receptor
            existing_af = session.query(Structure).filter_by(
                receptor_uniprot_id=uid,
                structure_type="AlphaFold"
            ).first()
            if not existing_af:
                structure = Structure(
                    receptor_uniprot_id=uid,
                    pdb_id=f"AF-{uid}",
                    alphafold_url=af_url,
                    structure_type="AlphaFold",
                )
                session.add(structure)
                session.flush()
                logger.debug(f"AlphaFold model inserted for {uid}")
            savepoint.commit()
        except Exception as e:
            savepoint.rollback()
            logger.debug(f"AlphaFold insert skipped for {uid}: {e}")


def _insert_gproteins(session, uid: str, entry: dict):
    """Insert G-protein coupling data from GPCRdb."""
    from sources.db.models import GProtein, receptor_gprotein
    
    g_protein_coupling = entry.get("g_protein_coupling", [])
    if not isinstance(g_protein_coupling, list):
        return
    
    for gp_data in g_protein_coupling:
        savepoint = session.begin_nested()
        try:
            # Handle both string and dict formats from GPCRdb
            if isinstance(gp_data, str):
                subtype = gp_data
                family = _classify_gprotein_family(gp_data)
            elif isinstance(gp_data, dict):
                subtype = gp_data.get("subtype") or gp_data.get("name", "")
                family = gp_data.get("family") or _classify_gprotein_family(subtype)
            else:
                savepoint.commit()
                continue
            
            if not subtype:
                savepoint.commit()
                continue
            
            gprotein_id = f"GP_{subtype.replace(' ', '_').replace('/', '_')}"
            
            # Get or create G-protein
            existing_gp = RepositoryGProtein.get_by_id(session, gprotein_id)
            if not existing_gp:
                gprotein = RepositoryGProtein.create(
                    session,
                    gprotein_id=gprotein_id,
                    subtype=subtype,
                    family=family
                )
                session.add(gprotein)
                session.flush()
            
            # Link receptor to G-protein (association table)
            existing_link = session.execute(
                receptor_gprotein.select().where(
                    (receptor_gprotein.c.receptor_uniprot_id == uid) &
                    (receptor_gprotein.c.gprotein_id == gprotein_id)
                )
            ).first()
            
            if not existing_link:
                session.execute(
                    receptor_gprotein.insert().values(
                        receptor_uniprot_id=uid,
                        gprotein_id=gprotein_id
                    )
                )
                session.flush()
                logger.debug(f"G-protein {subtype} linked to {uid}")
            
            savepoint.commit()
        except Exception as e:
            savepoint.rollback()
            logger.debug(f"G-protein insert skipped: {e}")


def _classify_gprotein_family(subtype: str) -> str:
    """Classify G-protein subtype into family (Gs, Gi/o, Gq/11, G12/13)."""
    subtype_lower = subtype.lower()
    if "gs" in subtype_lower or "gnas" in subtype_lower:
        return "Gs"
    elif "gi" in subtype_lower or "go" in subtype_lower or "gnat" in subtype_lower:
        return "Gi/o"
    elif "gq" in subtype_lower or "g11" in subtype_lower or "g14" in subtype_lower or "g15" in subtype_lower:
        return "Gq/11"
    elif "g12" in subtype_lower or "g13" in subtype_lower:
        return "G12/13"
    return "Unknown"


def _insert_expression(session, uid: str, gene_symbol: str, entry: dict):
    """Insert GTEx expression data into expression_data table."""
    from sources.db.models import Expression, Gene
    
    if not gene_symbol:
        return
    
    expression_data = entry.get("expression", {})
    gtex_data = expression_data.get("gtex", [])
    
    if not isinstance(gtex_data, list):
        return
    
    # Ensure gene exists
    gene = session.query(Gene).filter_by(gene_id=gene_symbol).first()
    if not gene:
        return
    
    for expr in gtex_data:
        if not isinstance(expr, dict):
            continue
        
        tissue = expr.get("tissue")
        level = expr.get("expression_level")
        
        if not tissue or level is None:
            continue
        
        savepoint = session.begin_nested()
        try:
            existing = session.query(Expression).filter_by(
                receptor_uniprot_id=uid,
                tissue=tissue,
                expression_type="GTEx"
            ).first()
            
            if not existing:
                expression = Expression(
                    receptor_uniprot_id=uid,
                    gene_id=gene_symbol,
                    tissue=tissue,
                    expression_level=float(level),
                    expression_type="GTEx",
                )
                session.add(expression)
                session.flush()
            
            savepoint.commit()
        except Exception as e:
            savepoint.rollback()
            logger.debug(f"Expression insert skipped ({tissue}): {e}")
    
    logger.debug(f"Expression data inserted for {uid}")


def _insert_mutations(session, uid: str, gene_symbol: str, entry: dict):
    """Insert TCGA mutation data into mutations table."""
    from sources.db.models import Mutation, Gene
    
    if not gene_symbol:
        return
    
    mutation_data = entry.get("mutations", {})
    tcga_mutations = mutation_data.get("tcga", [])
    
    if not isinstance(tcga_mutations, list):
        return
    
    # Ensure gene exists
    gene = session.query(Gene).filter_by(gene_id=gene_symbol).first()
    if not gene:
        return
    
    for mut in tcga_mutations:
        if not isinstance(mut, dict):
            continue
        
        position = mut.get("position")
        mutation_type = mut.get("mutation_type", "unknown")
        
        if position is None:
            continue
        
        savepoint = session.begin_nested()
        try:
            existing = session.query(Mutation).filter_by(
                receptor_uniprot_id=uid,
                gene_id=gene_symbol,
                position=int(position),
                mutation_type=mutation_type
            ).first()
            
            if not existing:
                cancer_types = mut.get("cancer_types", [])
                mutation = Mutation(
                    receptor_uniprot_id=uid,
                    gene_id=gene_symbol,
                    mutation_type=mutation_type,
                    position=int(position),
                    reference_allele=mut.get("reference_allele"),
                    alternate_allele=mut.get("alternate_allele"),
                    consequence=mut.get("consequence"),
                    tcga_samples=mut.get("tcga_samples"),
                    cancer_types=json.dumps(cancer_types) if cancer_types else None,
                )
                session.add(mutation)
                session.flush()
            
            savepoint.commit()
        except Exception as e:
            savepoint.rollback()
            logger.debug(f"Mutation insert skipped: {e}")
    
    logger.debug(f"Mutation data inserted for {uid}")



def build_database(output_file: str = "data/database.json") -> bool:
    """Build and populate GPCR database in SQLite and JSON formats."""
    # Create ONE session for the entire build; use same session throughout
    engine = init_db()
    session = get_session()
    
    if not GPCR_LIST:
        logger.error("GPCR list empty")
        session.close()
        return False

    db = {
        "receptors": {},
        "ligands": {},
        "genes": {},
        "pathways": {},
        "edges": {
            "receptor_ligand": [],
            "receptor_gene": [],
            "receptor_pathway": [],
            "ligand_ligand": [],
            "receptor_receptor": []
        },
        "metadata": {
            "total_gpcrs": len(GPCR_LIST),
            "source": "Multi-source aggregation (UniProt, GPCRdb, ChEMBL, Reactome, PDB, AlphaFold, GTEx, TCGA)"
        }
    }

    processed_count = 0
    failed_count = 0

    print(f"Building database with {len(GPCR_LIST)} GPCRs...")
    
    for idx, uid in enumerate(GPCR_LIST, 1):
        # Update progress display
        progress = f"\r[{idx}/{len(GPCR_LIST)}] Processing {uid}..."
        print(progress, end="", flush=True)
        
        try:
            # Temporarily suppress logger for cleaner progress display
            import logging
            original_level = logger.level
            logger.setLevel(logging.WARNING)  # Only show warnings/errors during processing
            
            entry = build_full_entry(uid)
            
            # Restore logger level
            logger.setLevel(original_level)
            
            if not entry:
                logger.warning(f"No data for {uid}, skipping")
                failed_count += 1
                continue

            # Insert into SQLite using SAME session
            if insert_receptor_to_sqlite(session, uid, entry):
                logger.debug(f"Receptor {uid} inserted to SQLite successfully")
            else:
                logger.warning(f"Failed to insert {uid} to SQLite")
            
            # Add receptor to JSON output (legacy format)
            db["receptors"][uid] = entry
            logger.debug(f"Receptor added to JSON: {uid}")

            # Associate gene with receptor
          
            gene_symbol = entry.get("gene_symbol", None)
            if gene_symbol:
                db["genes"][gene_symbol] = {
                    "gene_id": gene_symbol,
                    "symbol": gene_symbol
                }

                db["edges"]["receptor_gene"].append({
                    "receptor_id": uid,
                    "gene_id": gene_symbol,
                    "relation": "encodes"
                })
                logger.debug(f"Gene associated: {gene_symbol}")
            
            # Link pathways to receptor
            
            pathways = entry.get("pathways", [])
            for p in pathways:
                try:
                    pid = p.get("pathway_id")
                    if pid:
                        db["pathways"][pid] = p
                        db["edges"]["receptor_pathway"].append({
                            "receptor_id": uid,
                            "pathway_id": pid,
                            "role": "participation"
                        })
                except Exception as e:
                    logger.warning(f"Error adding pathway: {e}")
                    continue
            
            if pathways:
                logger.debug(f"{len(pathways)} pathway(s) added for {uid}")

            
            # Link ligands to receptor
            
            ligands = entry.get("ligands", [])
            for lig in ligands:
                try:
                    lid = lig.get("ligand_id")
                    if lid:
                        db["ligands"][lid] = lig
                        db["edges"]["receptor_ligand"].append({
                            "receptor_id": uid,
                            "ligand_id": lid,
                            "interaction_type": lig.get("type"),
                            "affinity": lig.get("affinity")
                        })
                except Exception as e:
                    logger.warning(f"Error adding ligand: {e}")
                    continue
            
            if ligands:
                logger.debug(f"{len(ligands)} ligand(s) added for {uid}")

            # Link STRING PPI interactions
            ppi_interactions = entry.get("ppi_interactions", [])
            for ppi in ppi_interactions:
                try:
                    target = ppi.get("target_gene")
                    score = ppi.get("score")
                    if target and score:
                        # Adding edge: source gene -> target gene
                        db["edges"]["receptor_receptor"].append({
                            "source_gene": gene_symbol,
                            "target_gene": target,
                            "score": score,
                            "interaction_type": ppi.get("interaction_type", "ppi")
                        })
                        
                        if target not in db["genes"]:
                            db["genes"][target] = {
                                "gene_id": target,
                                "symbol": target
                            }
                except Exception as e:
                    logger.warning(f"Error adding PPI interaction: {e}")
                    continue
                    
            if ppi_interactions:
                logger.debug(f"{len(ppi_interactions)} PPI interactions added for {gene_symbol}")

            processed_count += 1
            logger.info(f"Receptor {uid} processed successfully")

        except Exception as e:
            logger.error(f"Error processing GPCR {uid}: {e}")
            failed_count += 1
            continue

    # End progress display with newline
    print()
    
    # Final save phase
    
    try:
        # Commit SQLite transactions
        print(f"   committing {processed_count} records to SQLite...")
        try:
            session.commit()
            logger.info("SQLite database committed successfully")
            print(f"   commit successful")
            
            # Verify data was written
            count = RepositoryReceptor.count(session)
            logger.info(f"Verification: {count} receptors in SQLite")
            print(f"   verification: {count} receptors in database")
            
            # Print extended stats
            from sources.db.models import Structure, GProtein, Expression, Mutation
            struct_count = session.query(Structure).count()
            gp_count = session.query(GProtein).count()
            expr_count = session.query(Expression).count()
            mut_count = session.query(Mutation).count()
            print(f"   structures: {struct_count}, g-proteins: {gp_count}, expression: {expr_count}, mutations: {mut_count}")
        except Exception as e:
            logger.error(f"SQLite commit error: {e}")
            print(f"   commit failed: {e}")
            session.rollback()
        
        db["metadata"]["processed"] = processed_count
        db["metadata"]["failed"] = failed_count
        db["metadata"]["total_ligands"] = len(db["ligands"])
        db["metadata"]["total_genes"] = len(db["genes"])
        db["metadata"]["total_pathways"] = len(db["pathways"])
        
        # --- Phase 3: GBM Context Integration ---
        try:
            from sources.analysis.contexte_gbm import process_gbm_context
            db = process_gbm_context(db)
            print(f"   GBM context analysis: {db['metadata'].get('gbm_analysis', {}).get('ligands_flagged', 0)} ligands flagged")
        except Exception as e:
            logger.error(f"GBM context processing failed: {e}")
            print(f"   GBM context processing skipped: {e}")
        
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(db, f, indent=4, ensure_ascii=False)
        
        logger.info(f"Database saved: {output_file}")
        print(f"   SQLite database updated with {processed_count} receptors")
        logger.info("Summary:")
        logger.info(f"  Receptors processed: {processed_count}/{len(GPCR_LIST)}")
        logger.info(f"  Failures: {failed_count}")
        logger.info(f"  Unique ligands: {len(db['ligands'])}")
        logger.info(f"  Unique genes: {len(db['genes'])}")
        logger.info(f"  Unique pathways: {len(db['pathways'])}")
        
        # Close SQLite session
        try:
            session.close()
        except Exception:
            pass
        return True
    
    except Exception as e:
        logger.error(f"Save error: {e}")
        try:
            session.rollback()
            session.close()
        except Exception:
            pass
        return False
