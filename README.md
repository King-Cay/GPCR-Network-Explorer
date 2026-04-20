# Explorateur de Réseau GPCR

**Une plateforme bioinformatique complète pour explorer les réseaux de récepteurs couplés aux protéines G (GPCR) avec des données intégrées de 11+ bases de données scientifiques.**

## 📋 Table des Matières

- [Aperçu](#aperçu)
- [Fonctionnalités](#fonctionnalités)
- [Démarrage Rapide](#démarrage-rapide)
- [Installation](#installation)
- [Utilisation](#utilisation)
- [Architecture](#architecture)
- [Sources de Données](#sources-de-données)
- [Configuration](#configuration)
- [Développement](#développement)

---

## Aperçu

**Explorateur de Réseau GPCR** est un outil bioinformatique sophistiqué conçu pour les chercheurs étudiant les récepteurs couplés aux protéines G (GPCR), particulièrement dans le contexte de la recherche sur le glioblastome.

### Applications Principales

- 🔬 **Découverte de Médicaments**: Identifier de nouvelles cibles médicamenteuses
- 🧬 **Biologie Structurale**: Explorer les structures protéiques et mutations
- 🔗 **Analyse de Voies**: Analyser les cascades de signalisation
- 📊 **Profilage d'Expression**: Examiner les modèles d'expression aux tissus
- 💊 **Cartographie Ligand-Récepteur**: Découvrir les interactions

---

## Fonctionnalités

### 🎯 Visualisation de Réseau Interactive
- **Système Dynamique Nœud-Arête**: Visualiser les GPCR, ligands, gènes et pathways
- **Recherche et Filtrage Intelligents**: Rechercher par UniProt ID, ChEMBL ID ou nom
- **Intégration Complète**: 11+ bases de données scientifiques

### 📚 Intégration de Données  
- **UniProt, GPCRdb, Reactome, AlphaFold, PDB, GTEx, TCGA, ChEMBL, STRING, IUPHAR, KEGG**
- **Annotations Multi-niveaux**: Séquences, structures, expression, mutations

### ⚡ Haute Performance
- **Moteur SQLite**: Optimisé avec mode WAL et cache
- **Gestion Robuste**: Logique de retry et journalisation
- **Serveur Flask**: API RESTful complète

---

## Démarrage Rapide

### Prérequis
- Python 3.8+
- pip
- ~500 Mo d'espace disque

### Configuration en 30 Secondes

\\\bash
pip install -r requirements.txt
python main.py
\\\

Le pipeline fera:
1. ✓ Récupérer les IDs UniProt (mis en cache)
2. ✓ Interroger toutes les bases de données
3. ✓ Construire la BD SQLite
4. ✓ Lancer le serveur de visualisation

Ouvrez: http://localhost:5000

---

## Installation

\\\bash
cd GPCR-Network-Explorer
python -m venv venv
source venv/bin/activate  # Windows: venv\\Scripts\\activate
pip install -r requirements.txt
\\\

### Dépendances

- **Calcul scientifique**: numpy, pandas, networkx, matplotlib, seaborn
- **Web**: Flask, requests, jsonpickle
- **Base de données**: SQLAlchemy, sqlite3
- **Utilities**: IPython, pyvis

---

## Utilisation

### Lancer le Pipeline Complet

\\\bash
python main.py
\\\

**Étapes:**

1. **Récupérer les IDs UniProt** - Télécharge tous les GPCR (mis en cache)
2. **Construire la BD** - Interroge toutes les API et crée SQLite
3. **Générer la visualisation** - Crée le graphe HTML interactif
4. **Lancer le serveur** - Flask sur http://localhost:5000

### Démarrer Uniquement le Serveur

\\\bash
from sources.dynamic_vis import app
app.run(debug=True, host='0.0.0.0', port=5000)
\\\

### Guide d'Utilisation

**Panneau de Contrôle (Gauche)**
- Sélecteur de type: GPCR, Ligand, Gène, Voie
- Recherche: nom, ID UniProt ou ID ChEMBL
- Filtres: type, classe, famille GPCR
- Contrôles: physique, zoom, statistiques

**Affichage du Réseau (Centre)**
- Code couleur par type d'entité
- Survoler pour détails
- Glisser pour repositionner
- Clic pour focus
- Faire défiler pour zoomer

### Exemples de Flux

**Découvrir les Ligands des Récepteurs Adrénergiques**
1. Type: GPCR | Famille: Adrénergique
2. Choisir ADRB2
3. Les ligands apparaissent

**Trouver les Mutations du Cancer**
1. Type: Gène
2. Voir données TCGA
3. Comparer avec GTEx

---

## Architecture

### Vue d'ensemble

\\\
┌─────────────────────────┐
│   Interface utilisateur │
│  (HTML5/JS interactive) │
└────────────┬────────────┘
             │
    ┌────────▼────────┐
    │  Flask Server   │ (5000)
    └────────┬────────┘
             │
    ┌────────▼────────┐
    │ SQLite Database │
    └────────┬────────┘
             │
    ┌────────┴────────────────┐
    │   Bases de Données      │
    │ (UniProt, KEGG, TCGA...) │
\\\

### Structure du Répertoire

\\\
GPCR-Network-Explorer/
├── main.py                  # Orchestration du pipeline
├── requirements.txt         # Dépendances Python
├── README.md               # Ce fichier
│
├── sources/                # Code principal
│   ├── config.py          # Configuration
│   ├── data_fetcher.py    # Agrégation multi-API
│   ├── database_builder.py # Population SQLite
│   ├── dynamic_vis.py     # Flask et visualisation
│   │
│   ├── apis/              # Adaptateurs de données
│   │   ├── uniprot.py
│   │   ├── gpcrdb.py
│   │   ├── chembl.py
│   │   ├── alphafold.py
│   │   ├── pdb_fetch.py
│   │   ├── string_api.py
│   │   ├── reactome.py
│   │   ├── tcga.py
│   │   ├── gtex.py
│   │   ├── iuphar_api.py
│   │   ├── kegg_api.py
│   │   ├── drugbank.py
│   │   ├── fetch_uniprot_id.py
│   │
│   ├── db/              # Modèles et CRUD
│   │   ├── models.py
│   │   ├── connection.py
│   │   ├── crud.py
│   │
│   └── analysis/        # Modules spécialisés
│       └── contexte_gbm.py
│
├── utils/               # Utilitaires
│   ├── logging_config.py
│   ├── http.py
│   ├── json_builder.py
│
├── data/               # Stockage
│   ├── biomed.db      # BD SQLite
│   ├── database.json
│   ├── all_uniprot_id.json
│   └── dynamic_graph.html
│
└── lib/               # Bibliothèques JS
    ├── vis-9.0.4/
    ├── vis-9.1.2/
    ├── tom-select/
    └── bindings/
\\\

### Modèles de Données

**Entités Principales**
- \Receptor\: Protéines GPCR
- \Gene\: Gènes codants et interagissants
- \Ligand\: Molécules et protéines se liant
- \Pathway\: Voies biologiques
- \Interaction\: Interactions protéine-protéine
- \GProtein\: Couplage protéine G

**Relations**
- Receptor → Ligand (liaison, Ki)
- Receptor → Gene (expression, mutations)
- Gene → Pathway (participation)
- Protein → Protein (interactions STRING)
- Receptor → Structure (AlphaFold, PDB)

---

## Sources de Données

### Bases Intégrées

| Source | Type | Contenu | Mise à jour |
|--------|------|---------|------------|
| **UniProt** | Protéines | Séquences, fonctions, modifications | Hebdom. |
| **GPCRdb** | Spécialisé | Classifications, structures, mutations | Mensuel |
| **ChEMBL** | Chimique | Ligands, liaisons, structures | Mensuel |
| **STRING** | Interactions | Protéine-protéine | Trimestriel |
| **Reactome** | Voies | Voies biologiques, réactions | Mensuel |
| **KEGG** | Voies | Voies métaboliques | Mensuel |
| **AlphaFold** | Structure | Structures IA prédites | Continu |
| **PDB** | Structure | Structures résolues | Continu |
| **TCGA** | Cancer | Mutations, résultats | Finalisé |
| **GTEx** | Expression | Expression par tissu | Final |
| **IUPHAR** | Pharmacologie | Puissance, mécanisme | Continu |
| **DrugBank** | Médicaments | FDA, pharmacocinétique | Hebdom. |

### Stratégie d'Intégration

- Unification par UniProt ID (GPCRdb conservé)
- Ligands par ChEMBL ID, PubChem CID, SMILES
- Gènes par Entrez ID, HGNC, Ensembl
- Retry automatique avec backoff exponentiel
- Détection et fusion de doublons
- Scores de confiance

---

## Configuration

### Variables d'Environnement

\\\bash
MAX_GPCR=100              # Nombre de GPCR
DATABASE_URL=sqlite:///data/biomed.db
SQLITE_CACHE_SIZE=-64000  # KB
SQLITE_WAL_MODE=1         # WAL ou normal
LOG_LEVEL=INFO            # DEBUG, INFO, WARNING, ERROR
API_TIMEOUT=30            # Secondes
API_RETRIES=3             # Tentatives
API_BACKOFF=1.0           # Multiplicateur
\\\

### Drapeaux

Éditer \sources/config.py\:

\\\python
FEATURES = {
    "use_sqlite": True,
    "enable_migration": True,
    "validate_on_startup": True,
    "cache_queries": False,
}
\\\

---

## Développement

### Ajouter une Nouvelle Source

1. Créer \sources/apis/nouvelle_source.py\:
\\\python
def get_data_for_protein(uniprot_id: str) -> Optional[Dict]:
    """Récupérer les données."""
\\\

2. Importer dans \sources/data_fetcher.py\
3. Ajouter à \build_full_entry()\
4. Tester: \MAX_GPCR=1 python main.py\

### Mode Test

\\\bash
MAX_GPCR=10 python main.py
LOG_LEVEL=DEBUG python main.py
\\\

### Débogage

- **Logs**: \logs/biomed_*.log\
- **BD**: \sqlite3 data/biomed.db ".tables"\
- **API**: \LOG_LEVEL=DEBUG\
- **Mémoire**: Réduire \MAX_GPCR\

### Problèmes Courants

| Problème | Solution |
|----------|----------|
| FileNotFoundError | Supprimer \data/\ |
| Timeouts API | Augmenter \API_TIMEOUT\ |
| Port 5000 en utilisation | Modifier port |
| BD verrouillée | Arrêter serveur |
| Mémoire insuffisante | Réduire \MAX_GPCR\ |

---

## Performance

### Optimisations

- **Première exécution**: 5-10 min (API)
- **Exécutions en cache**: 10 sec
- **Rendu réseau**: <1 sec
- **Recherche 10K**: <10ms

### Scalabilité

- **Jusqu'à**: 1000+ GPCR
- **Taille BD**: 20-50 Mo / 100 GPCR
- **Visualisation**: 5000+ nœuds

---

## Licence et Attribution

Ce projet intègre les données de plusieurs bases open-access.

Veuillez citer:
- UniProt Consortium
- GPCRdb
- PDB/RCSB
- Reactome Collaboration
- TCGA/GDC
- GTEx Consortium

---

## Contributeurs

Ce projet a été réalisé par :
- Saidou Abdou Yacine (github : https://github.com/King-Cay)
- Laplace Timothé (github : https://github.com/tim-laplace)

---

## Contact et Support

Pour les problèmes, questions ou contributions:
- Vérifier les problèmes GitHub
- Consulter la documentation des APIs
- Consulter la documentation des bases scientifiques

---

**Dernière Mise à Jour**: 2026  
**Version Python**: 3.8+  
**Statut**: Développement Actif
