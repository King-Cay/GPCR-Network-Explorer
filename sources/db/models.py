"""SQLite database schema definition using SQLAlchemy ORM"""

from sqlalchemy import create_engine, Column, String, Integer, Float, Text, DateTime, ForeignKey, Table, UniqueConstraint, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class Receptor(Base):
    __tablename__ = "receptors"
    
    uniprot_id = Column(String(10), primary_key=True)
    name = Column(String(255), nullable=False, index=True)
    gene_symbol = Column(String(50), nullable=True, index=True)
    class_name = Column(String(20), nullable=True, index=True)
    family = Column(String(100), index=True)
    sequence = Column(Text)
    length = Column(Integer)
    species = Column(String(50), default="Human", index=True)
    
    # Relationships (with cascade delete for data integrity)
    genes = relationship("Gene", secondary="receptor_gene", back_populates="receptors")
    ligands = relationship("Ligand", secondary="receptor_ligand", back_populates="receptors")
    pathways = relationship("Pathway", secondary="receptor_pathway", back_populates="receptors")
    structures = relationship("Structure", back_populates="receptor", cascade="all, delete-orphan")
    g_proteins = relationship("GProtein", secondary="receptor_gprotein", back_populates="receptors")
    expression = relationship("Expression", back_populates="receptor", cascade="all, delete-orphan")
    mutations = relationship("Mutation", back_populates="receptor", cascade="all, delete-orphan")
    interactions = relationship("ReceptorLigandInteraction", back_populates="receptor", cascade="all, delete-orphan")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    schema_version = Column(Integer, default=1)  # For versioning/migrations
    
    __table_args__ = (
        Index('idx_receptor_name', 'name'),
        Index('idx_receptor_class', 'class_name'),
        Index('idx_receptor_family', 'family'),
        Index('idx_receptor_gene_class', 'gene_symbol', 'class_name'),
        Index('idx_receptor_class_family', 'class_name', 'family'),
    )


class Gene(Base):
    __tablename__ = "genes"
    
    gene_id = Column(String(50), primary_key=True)
    symbol = Column(String(50), nullable=False, unique=True, index=True)
    entrez_id = Column(String(50), unique=True, index=True)
    ensembl_id = Column(String(50), unique=True, index=True)
    description = Column(Text)
    chromosome = Column(String(10), index=True)
    
    receptors = relationship("Receptor", secondary="receptor_gene", back_populates="genes")
    expression = relationship("Expression", back_populates="gene", cascade="all, delete-orphan")
    mutations = relationship("Mutation", back_populates="gene", cascade="all, delete-orphan")
    
    created_at = Column(DateTime, default=datetime.utcnow)


class Ligand(Base):
    __tablename__ = "ligands"
    
    ligand_id = Column(String(50), primary_key=True)
    name = Column(String(255), nullable=True, index=True)
    ligand_type = Column(String(50), nullable=True, index=True)
    molecular_weight = Column(Float, index=True)
    smiles = Column(Text)
    chembl_id = Column(String(50), unique=True, index=True)
    drugbank_id = Column(String(50), unique=True, index=True)
    
    receptors = relationship("Receptor", secondary="receptor_ligand", back_populates="ligands")
    interactions = relationship("ReceptorLigandInteraction", back_populates="ligand", cascade="all, delete-orphan")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        UniqueConstraint('name', 'ligand_type', name='unique_ligand_name_type'),
        Index('idx_ligand_name', 'name'),
        Index('idx_ligand_type', 'ligand_type'),
        Index('idx_ligand_weight', 'molecular_weight'),
    )


class ReceptorLigandInteraction(Base):
    __tablename__ = "receptor_ligand_interactions"
    
    interaction_id = Column(Integer, primary_key=True, autoincrement=True)
    receptor_uniprot_id = Column(String(10), ForeignKey("receptors.uniprot_id", ondelete="CASCADE"), nullable=False, index=True)
    ligand_id = Column(String(50), ForeignKey("ligands.ligand_id", ondelete="CASCADE"), nullable=False, index=True)
    
    interaction_type = Column(String(50), nullable=False, index=True)
    affinity_type = Column(String(20))  # Ki, Kd, EC50, IC50
    affinity_value = Column(Float, index=True)  # Index for range queries
    affinity_unit = Column(String(20))  # nM, uM, pM
    source_database = Column(String(50), index=True)  # ChEMBL, DrugBank
    pubmed_id = Column(String(50))
    
    receptor = relationship("Receptor", back_populates="interactions")
    ligand = relationship("Ligand", back_populates="interactions")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        UniqueConstraint('receptor_uniprot_id', 'ligand_id', 'interaction_type', 'affinity_type', name='unique_interaction'),
        Index('idx_interaction_affinity', 'affinity_value'),
        Index('idx_interaction_receptor_ligand', 'receptor_uniprot_id', 'ligand_id'),
        Index('idx_interaction_type', 'interaction_type'),
        Index('idx_interaction_source', 'source_database'),
    )


class Pathway(Base):
    __tablename__ = "pathways"
    
    pathway_id = Column(String(50), primary_key=True)
    name = Column(String(255), nullable=False, index=True)
    database = Column(String(50), nullable=False, index=True)  # Reactome
    description = Column(Text)
    reactome_url = Column(Text)
    
    receptors = relationship("Receptor", secondary="receptor_pathway", back_populates="pathways")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_pathway_database', 'database'),
    )


class GProtein(Base):
    __tablename__ = "g_proteins"
    
    gprotein_id = Column(String(50), primary_key=True)
    subtype = Column(String(50), nullable=False, unique=True, index=True)
    family = Column(String(50), nullable=False, index=True)  # Gs, Gi/o, Gq/11, G12/13
    description = Column(Text)
    alpha_subunit = Column(String(50))
    
    receptors = relationship("Receptor", secondary="receptor_gprotein", back_populates="g_proteins")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_gprotein_family', 'family'),
    )


class Structure(Base):
    __tablename__ = "structures"
    
    structure_id = Column(Integer, primary_key=True, autoincrement=True)
    receptor_uniprot_id = Column(String(10), ForeignKey("receptors.uniprot_id", ondelete="CASCADE"), nullable=False, index=True)
    
    pdb_id = Column(String(10), unique=True, index=True)
    alphafold_url = Column(Text)
    structure_type = Column(String(50), nullable=False, index=True)  # PDB, AlphaFold, Cryo-EM
    resolution = Column(Float, index=True)
    ligand_name = Column(String(255))
    release_date = Column(DateTime)
    
    receptor = relationship("Receptor", back_populates="structures")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        UniqueConstraint('receptor_uniprot_id', 'pdb_id', name='unique_receptor_structure'),
        Index('idx_structure_type', 'structure_type'),
        Index('idx_structure_resolution', 'resolution'),
    )


class Expression(Base):
    __tablename__ = "expression_data"
    
    expression_id = Column(Integer, primary_key=True, autoincrement=True)
    receptor_uniprot_id = Column(String(10), ForeignKey("receptors.uniprot_id", ondelete="CASCADE"), nullable=False, index=True)
    gene_id = Column(String(50), ForeignKey("genes.gene_id", ondelete="CASCADE"), nullable=False, index=True)
    
    tissue = Column(String(100), nullable=False, index=True)
    expression_level = Column(Float, index=True)
    expression_type = Column(String(50), nullable=False, index=True)  # GTEx, TCGA, etc
    gtex_data = Column(Text)  # JSON with detailed expression
    
    receptor = relationship("Receptor", back_populates="expression")
    gene = relationship("Gene", back_populates="expression")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        UniqueConstraint('receptor_uniprot_id', 'tissue', 'expression_type', name='unique_tissue_expression'),
        Index('idx_expression_tissue', 'tissue'),
        Index('idx_expression_level', 'expression_level'),
        Index('idx_expression_receptor_tissue', 'receptor_uniprot_id', 'tissue'),
    )


class Mutation(Base):
    __tablename__ = "mutations"
    
    mutation_id = Column(Integer, primary_key=True, autoincrement=True)
    receptor_uniprot_id = Column(String(10), ForeignKey("receptors.uniprot_id", ondelete="CASCADE"), nullable=False, index=True)
    gene_id = Column(String(50), ForeignKey("genes.gene_id", ondelete="CASCADE"), nullable=False, index=True)
    
    mutation_type = Column(String(50), nullable=False, index=True)  # SNP, Indel, etc
    position = Column(Integer, nullable=False, index=True)
    reference_allele = Column(String(10))
    alternate_allele = Column(String(10))
    consequence = Column(String(100))  # missense_variant, frameshift, etc
    tcga_samples = Column(Integer)  # Number with mutation
    cancer_types = Column(Text)  # JSON array
    
    receptor = relationship("Receptor", back_populates="mutations")
    gene = relationship("Gene", back_populates="mutations")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        UniqueConstraint('receptor_uniprot_id', 'gene_id', 'position', 'mutation_type', name='unique_mutation'),
        Index('idx_mutation_type', 'mutation_type'),
        Index('idx_mutation_receptor_gene', 'receptor_uniprot_id', 'gene_id'),
        Index('idx_mutation_consequence', 'consequence'),
    )


# Association tables (many-to-many)
receptor_gene = Table(
    'receptor_gene',
    Base.metadata,
    Column('receptor_uniprot_id', String(10), ForeignKey('receptors.uniprot_id', ondelete='CASCADE'), primary_key=True),
    Column('gene_id', String(50), ForeignKey('genes.gene_id', ondelete='CASCADE'), primary_key=True),
    Index('idx_receptor_gene_receptor', 'receptor_uniprot_id'),
    Index('idx_receptor_gene_gene', 'gene_id'),
)

receptor_ligand = Table(
    'receptor_ligand',
    Base.metadata,
    Column('receptor_uniprot_id', String(10), ForeignKey('receptors.uniprot_id', ondelete='CASCADE'), primary_key=True),
    Column('ligand_id', String(50), ForeignKey('ligands.ligand_id', ondelete='CASCADE'), primary_key=True),
    Index('idx_receptor_ligand_receptor', 'receptor_uniprot_id'),
    Index('idx_receptor_ligand_ligand', 'ligand_id'),
)

receptor_pathway = Table(
    'receptor_pathway',
    Base.metadata,
    Column('receptor_uniprot_id', String(10), ForeignKey('receptors.uniprot_id', ondelete='CASCADE'), primary_key=True),
    Column('pathway_id', String(50), ForeignKey('pathways.pathway_id', ondelete='CASCADE'), primary_key=True),
    Index('idx_receptor_pathway_receptor', 'receptor_uniprot_id'),
    Index('idx_receptor_pathway_pathway', 'pathway_id'),
)

receptor_gprotein = Table(
    'receptor_gprotein',
    Base.metadata,
    Column('receptor_uniprot_id', String(10), ForeignKey('receptors.uniprot_id', ondelete='CASCADE'), primary_key=True),
    Column('gprotein_id', String(50), ForeignKey('g_proteins.gprotein_id', ondelete='CASCADE'), primary_key=True),
    Index('idx_receptor_gprotein_receptor', 'receptor_uniprot_id'),
    Index('idx_receptor_gprotein_gprotein', 'gprotein_id'),
)
