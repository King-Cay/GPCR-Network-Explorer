"""CRUD operations for SQLite database"""

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from sources.db.models import (
    Receptor, Gene, Ligand, Pathway, GProtein, Structure,
    Expression, Mutation, ReceptorLigandInteraction
)
from utils import get_logger

logger = get_logger(__name__)


class RepositoryReceptor:
    """Receptor CRUD operations"""
    
    @staticmethod
    def create(session: Session, uniprot_id: str, name: str, **kwargs) -> Receptor:
        receptor = Receptor(uniprot_id=uniprot_id, name=name, **kwargs)
        session.add(receptor)
        return receptor
    
    @staticmethod
    def get_by_id(session: Session, uniprot_id: str) -> Receptor:
        return session.query(Receptor).filter(Receptor.uniprot_id == uniprot_id).first()
    
    @staticmethod
    def get_by_class(session: Session, class_name: str) -> list:
        return session.query(Receptor).filter(Receptor.class_name == class_name).all()
    
    @staticmethod
    def get_by_family(session: Session, family: str) -> list:
        return session.query(Receptor).filter(Receptor.family == family).all()
    
    @staticmethod
    def search_by_name(session: Session, name: str) -> list:
        return session.query(Receptor).filter(Receptor.name.ilike(f"%{name}%")).all()
    
    @staticmethod
    def get_all(session: Session, limit: int = None) -> list:
        query = session.query(Receptor)
        if limit:
            query = query.limit(limit)
        return query.all()
    
    @staticmethod
    def count(session: Session) -> int:
        return session.query(Receptor).count()


class RepositoryLigand:
    """Ligand CRUD operations"""
    
    @staticmethod
    def create(session: Session, ligand_id: str, name: str, **kwargs) -> Ligand:
        ligand = Ligand(ligand_id=ligand_id, name=name, **kwargs)
        session.add(ligand)
        return ligand
    
    @staticmethod
    def get_by_id(session: Session, ligand_id: str) -> Ligand:
        return session.query(Ligand).filter(Ligand.ligand_id == ligand_id).first()
    
    @staticmethod
    def search_by_name(session: Session, name: str) -> list:
        return session.query(Ligand).filter(Ligand.name.ilike(f"%{name}%")).all()
    
    @staticmethod
    def get_all(session: Session, limit: int = None) -> list:
        query = session.query(Ligand)
        if limit:
            query = query.limit(limit)
        return query.all()


class RepositoryInteraction:
    """Receptor-Ligand interaction CRUD"""
    
    @staticmethod
    def create(session: Session, receptor_uniprot_id: str, ligand_id: str, **kwargs) -> ReceptorLigandInteraction:
        interaction = ReceptorLigandInteraction(
            receptor_uniprot_id=receptor_uniprot_id,
            ligand_id=ligand_id,
            **kwargs
        )
        session.add(interaction)
        return interaction
    
    @staticmethod
    def get_by_receptor(session: Session, receptor_uniprot_id: str) -> list:
        return session.query(ReceptorLigandInteraction).filter(
            ReceptorLigandInteraction.receptor_uniprot_id == receptor_uniprot_id
        ).all()
    
    @staticmethod
    def get_by_ligand(session: Session, ligand_id: str) -> list:
        return session.query(ReceptorLigandInteraction).filter(
            ReceptorLigandInteraction.ligand_id == ligand_id
        ).all()
    
    @staticmethod
    def get_by_type(session: Session, interaction_type: str) -> list:
        return session.query(ReceptorLigandInteraction).filter(
            ReceptorLigandInteraction.interaction_type == interaction_type
        ).all()


class RepositoryGene:
    """Gene CRUD operations"""
    
    @staticmethod
    def create(session: Session, gene_id: str, symbol: str, **kwargs) -> Gene:
        gene = Gene(gene_id=gene_id, symbol=symbol, **kwargs)
        session.add(gene)
        return gene
    
    @staticmethod
    def get_by_symbol(session: Session, symbol: str) -> Gene:
        return session.query(Gene).filter(Gene.symbol == symbol).first()
    
    @staticmethod
    def get_by_id(session: Session, gene_id: str) -> Gene:
        return session.query(Gene).filter(Gene.gene_id == gene_id).first()


class RepositoryPathway:
    """Pathway CRUD operations"""
    
    @staticmethod
    def create(session: Session, pathway_id: str, name: str, **kwargs) -> Pathway:
        pathway = Pathway(pathway_id=pathway_id, name=name, **kwargs)
        session.add(pathway)
        return pathway
    
    @staticmethod
    def get_by_id(session: Session, pathway_id: str) -> Pathway:
        return session.query(Pathway).filter(Pathway.pathway_id == pathway_id).first()


class RepositoryGProtein:
    """G Protein CRUD operations"""
    
    @staticmethod
    def create(session: Session, gprotein_id: str, subtype: str, family: str, **kwargs) -> GProtein:
        gprotein = GProtein(gprotein_id=gprotein_id, subtype=subtype, family=family, **kwargs)
        session.add(gprotein)
        return gprotein
    
    @staticmethod
    def get_by_id(session: Session, gprotein_id: str) -> GProtein:
        return session.query(GProtein).filter(GProtein.gprotein_id == gprotein_id).first()
    
    @staticmethod
    def get_by_subtype(session: Session, subtype: str) -> GProtein:
        return session.query(GProtein).filter(GProtein.subtype == subtype).first()
    
    @staticmethod
    def get_by_family(session: Session, family: str) -> list:
        return session.query(GProtein).filter(GProtein.family == family).all()
    
    @staticmethod
    def get_all(session: Session) -> list:
        return session.query(GProtein).all()


class Query:
    """High-level query interface"""
    
    @staticmethod
    def get_receptors_with_ligand(session: Session, ligand_id: str) -> list:
        """Get all receptors that bind to a specific ligand"""
        interactions = session.query(ReceptorLigandInteraction).filter(
            ReceptorLigandInteraction.ligand_id == ligand_id
        ).all()
        receptor_ids = [i.receptor_uniprot_id for i in interactions]
        return session.query(Receptor).filter(Receptor.uniprot_id.in_(receptor_ids)).all()
    
    @staticmethod
    def get_ligands_for_receptor(session: Session, receptor_uniprot_id: str) -> list:
        """Get all ligands for a specific receptor"""
        interactions = session.query(ReceptorLigandInteraction).filter(
            ReceptorLigandInteraction.receptor_uniprot_id == receptor_uniprot_id
        ).all()
        ligand_ids = [i.ligand_id for i in interactions]
        return session.query(Ligand).filter(Ligand.ligand_id.in_(ligand_ids)).all()
    
    @staticmethod
    def get_high_affinity_ligands(session: Session, receptor_uniprot_id: str, affinity_threshold: float = 100) -> list:
        """Get high affinity ligands for receptor (Kd/Ki < threshold)"""
        interactions = session.query(ReceptorLigandInteraction).filter(
            and_(
                ReceptorLigandInteraction.receptor_uniprot_id == receptor_uniprot_id,
                ReceptorLigandInteraction.affinity_value < affinity_threshold
            )
        ).all()
        return interactions
    
    @staticmethod
    def get_receptors_by_pathway_and_class(session: Session, pathway_id: str, class_name: str) -> list:
        """Get receptors from a pathway of a specific class"""
        receptors_in_pathway = session.query(Receptor).join(
            session.query(Receptor.uniprot_id).filter(Pathway.pathway_id == pathway_id)
        ).all()
        return [r for r in receptors_in_pathway if r.class_name == class_name]
    
    @staticmethod
    def get_stats(session: Session) -> dict:
        """Get database statistics"""
        return {
            "total_receptors": session.query(Receptor).count(),
            "total_ligands": session.query(Ligand).count(),
            "total_genes": session.query(Gene).count(),
            "total_pathways": session.query(Pathway).count(),
            "total_interactions": session.query(ReceptorLigandInteraction).count(),
        }
