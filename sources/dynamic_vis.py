"""
GPCR Network Visualization - Scientific Edition
Optimized for performance and scientific accuracy
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, jsonify, render_template_string, request
import json
from utils.logging_config import get_logger

logger = get_logger(__name__)
app = Flask(__name__)

# Global cache - loaded once at startup
ALL_NODES = []
ALL_EDGES = []

# Get the database path dynamically
def get_database_path():
    """Locate the database.json file."""
    # Try common locations
    possible_paths = [
        "data/database.json",           # From main.py
        os.path.join(os.getcwd(), "data/database.json"),
        os.path.join(os.path.dirname(__file__), "data/database.json"),
        os.path.join(os.path.dirname(__file__), "..", "data/database.json"),
    ]
    
    for path in possible_paths:
        if os.path.exists(path):
            logger.info(f"Database found at: {os.path.abspath(path)}")
            return path
    
    # If not found, log all checked paths
    logger.warning(f"Database not found. Checked paths: {possible_paths}")
    logger.warning(f"Current working directory: {os.getcwd()}")
    return None


def load_data(database_file: str = None) -> bool:
    """Load and cache nodes/edges from JSON."""
    global ALL_NODES, ALL_EDGES
    
    # If no path provided, find it automatically
    if database_file is None:
        database_file = get_database_path()
        if database_file is None:
            logger.error("Database file not found")
            return False
    
    try:
        logger.info(f"Loading database: {database_file}")
        with open(database_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        nodes_data = []
        nodes_data.extend(_process_receptors(data.get("receptors", {})))
        nodes_data.extend(_process_ligands(data.get("ligands", {})))
        nodes_data.extend(_process_genes(data.get("genes", {})))
        nodes_data.extend(_process_pathways(data.get("pathways", {})))
        
        ALL_NODES = nodes_data

        edges_data = []
        edges_data.extend(_process_receptor_ligand_edges(data.get("edges", {}).get("receptor_ligand", [])))
        edges_data.extend(_process_receptor_gene_edges(data.get("edges", {}).get("receptor_gene", [])))
        edges_data.extend(_process_receptor_pathway_edges(data.get("edges", {}).get("receptor_pathway", [])))
        edges_data.extend(_process_ligand_ligand_edges(data.get("edges", {}).get("ligand_ligand", [])))
        edges_data.extend(_process_receptor_receptor_edges(data.get("edges", {}).get("receptor_receptor", [])))
        
        ALL_EDGES = edges_data
        logger.info(f"Loaded {len(ALL_NODES)} nodes and {len(ALL_EDGES)} edges")
        return True

    except Exception as e:
        logger.error(f"Error loading data: {e}")
        return False


def _process_receptors(receptors: dict) -> list:
    """Extract GPCR receptor nodes."""
    nodes = []
    for r_id, r_data in receptors.items():
        nodes.append({
            'id': r_id,
            'label': r_data.get("name", r_id),
            'title': f"Class: {r_data.get('class', 'N/A')}\nFamily: {r_data.get('family', 'N/A')}",
            'color': {"background": "#1f6feb", "border": "#1458d5", "highlight": {"background": "#4184f3", "border": "#4184f3"}},
            'shape': "dot",
            'size': 25,
            'group': "GPCR",
            'class_gpcr': r_data.get("class"),
            'family_gpcr': r_data.get("family")
        })
    return nodes


def _process_ligands(ligands: dict) -> list:
    """Extract ligand nodes."""
    nodes = []
    for l_id, l_data in ligands.items():
        nodes.append({
            'id': l_id,
            'label': l_data.get("name", l_id),
            'title': f"Type: {l_data.get('type', 'N/A')}",
            'color': {"background": "#d97706", "border": "#b45309", "highlight": {"background": "#f59e0b", "border": "#f59e0b"}},
            'shape': "triangle",
            'size': 20,
            'group': "LIGAND"
        })
    return nodes


def _process_genes(genes: dict) -> list:
    """Extract gene nodes."""
    nodes = []
    for g_id, g_data in genes.items():
        nodes.append({
            'id': g_id,
            'label': g_data.get("symbol", g_id),
            'title': "Gene",
            'color': {"background": "#1a7f37", "border": "#165e3a", "highlight": {"background": "#22c55e", "border": "#22c55e"}},
            'shape': "square",
            'size': 18,
            'group': "GENE"
        })
    return nodes


def _process_pathways(pathways: dict) -> list:
    """Extract pathway nodes."""
    nodes = []
    for p_id, p_data in pathways.items():
        nodes.append({
            'id': p_id,
            'label': p_data.get("name", p_id),
            'title': "Pathway",
            'color': {"background": "#6f42c1", "border": "#553399", "highlight": {"background": "#8b5cf6", "border": "#8b5cf6"}},
            'shape': "diamond",
            'size': 22,
            'group': "PATHWAY"
        })
    return nodes


def _process_receptor_ligand_edges(edges_list: list) -> list:
    """Extract receptor-ligand edges."""
    edges = []
    for edge in edges_list:
        aff = edge.get("affinity", {})
        edges.append({
            'from': edge["receptor_id"],
            'to': edge["ligand_id"],
            'title': f"{edge.get('interaction_type', 'N/A')} ({aff.get('type', 'N/A')}={aff.get('value', 'N/A')} {aff.get('unit', '')})",
            'color': {"color": "#d97706", "highlight": "#f59e0b"},
            'label': f"{aff.get('type', '')}={aff.get('value', '')}",
            'width': 2
        })
    return edges


def _process_receptor_gene_edges(edges_list: list) -> list:
    """Extract receptor-gene edges."""
    edges = []
    for edge in edges_list:
        edges.append({
            'from': edge["receptor_id"],
            'to': edge["gene_id"],
            'color': {"color": "#1a7f37", "highlight": "#22c55e"},
            'width': 1.5
        })
    return edges


def _process_receptor_pathway_edges(edges_list: list) -> list:
    """Extract receptor-pathway edges."""
    edges = []
    for edge in edges_list:
        edges.append({
            'from': edge["receptor_id"],
            'to': edge["pathway_id"],
            'color': {"color": "#6f42c1", "highlight": "#8b5cf6"},
            'width': 1.5
        })
    return edges


def _process_ligand_ligand_edges(edges_list: list) -> list:
    """Extract ligand-ligand edges."""
    edges = []
    for edge in edges_list:
        edges.append({
            'from': edge["ligand_id_1"],
            'to': edge["ligand_id_2"],
            'color': {"color": "#94a3b8", "highlight": "#cbd5e1"},
            'width': 1
        })
    return edges


def _process_receptor_receptor_edges(edges_list: list) -> list:
    """Extract receptor-receptor edges."""
    edges = []
    for edge in edges_list:
        from_node = edge.get("receptor_id_1") or edge.get("source_gene")
        to_node = edge.get("receptor_id_2") or edge.get("target_gene")
        if from_node and to_node:
            edges.append({
                'from': from_node,
                'to': to_node,
                'color': {"color": "#94a3b8", "highlight": "#cbd5e1"},
                'width': 1
            })
    return edges


@app.route('/')
def index():
    """Serve the visualization page."""
    return render_template_string(build_html())


def build_html() -> str:
    """Build the HTML page."""
    return """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>GPCR Network - Scientific Visualization</title>
    <script type="text/javascript" src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
    <link href="https://fonts.googleapis.com/css2?family=Source+Sans+Pro:wght@400;600&family=Source+Code+Pro:wght@400&display=swap" rel="stylesheet">
    <style type="text/css">
        /* ========== VARIABLES ========== */
        :root {
            --color-primary: #1f6feb;
            --color-secondary: #d1453b;
            --color-accent-1: #1a7f37;
            --color-accent-2: #6f42c1;
            --color-accent-warm: #d97706;
            --color-accent-teal: #0891b2;
            --color-neutral: #757575;
            
            --bg-main: #fafbfc;
            --bg-panel: #ffffff;
            --border-color: #d0d7de;
            --text-primary: #0d1117;
            --text-secondary: #57606a;
            
            --font-body: 'Source Sans Pro', sans-serif;
            --font-mono: 'Source Code Pro', monospace;
            
            --shadow-light: 0 1px 3px 0 rgba(0, 0, 0, 0.08);
            --shadow-md: 0 3px 12px rgba(0, 0, 0, 0.12);
        }
        
        /* ========== RESET ========== */
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        html, body {
            width: 100%;
            height: 100%;
            overflow: hidden;
        }
        
        body {
            font-family: var(--font-body);
            color: var(--text-primary);
            background: var(--bg-main);
        }
        
        /* ========== LAYOUT ========== */
        #network {
            width: 100%;
            height: 100%;
            background: #ffffff;
        }
        
        .panel {
            position: fixed;
            top: 0;
            left: 0;
            width: 380px;
            height: 100%;
            background: var(--bg-panel);
            border-right: 1px solid var(--border-color);
            overflow-y: auto;
            z-index: 10000;
            box-shadow: var(--shadow-md);
        }
        
        /* ========== HEADER ========== */
        .panel-header {
            padding: 20px;
            border-bottom: 1px solid var(--border-color);
            background: var(--bg-panel);
            position: sticky;
            top: 0;
        }
        
        .panel-title {
            font-size: 18px;
            font-weight: 600;
            color: var(--text-primary);
            margin-bottom: 4px;
        }
        
        .panel-subtitle {
            font-size: 12px;
            color: var(--text-secondary);
            font-weight: 400;
        }
        
        /* ========== SECTIONS ========== */
        .section {
            padding: 20px;
            border-bottom: 1px solid var(--border-color);
        }
        
        .section-title {
            font-size: 12px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            color: var(--text-primary);
            margin-bottom: 12px;
        }
        
        /* ========== CONTROLS ========== */
        .control-group {
            margin-bottom: 16px;
        }
        
        .control-label {
            font-size: 12px;
            font-weight: 600;
            color: var(--text-primary);
            margin-bottom: 6px;
            display: block;
        }
        
        input[type="text"],
        input[type="range"],
        select {
            width: 100%;
            padding: 8px 10px;
            border: 1px solid var(--border-color);
            border-radius: 4px;
            font-family: var(--font-body);
            font-size: 12px;
            color: var(--text-primary);
            transition: border-color 0.2s;
        }
        
        input[type="text"]:focus,
        select:focus {
            outline: none;
            border-color: var(--color-primary);
            box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.1);
        }
        
        input[type="range"] {
            padding: 0;
            cursor: pointer;
            accent-color: var(--color-primary);
        }
        
        select {
            cursor: pointer;
            appearance: none;
            background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12'%3E%3Cpath fill='%232563eb' d='M6 9L1 4h10z'/%3E%3C/svg%3E");
            background-repeat: no-repeat;
            background-position: right 10px center;
            padding-right: 28px;
        }
        
        select option {
            background: var(--bg-panel);
            color: var(--text-primary);
        }
        
        /* ========== BUTTONS ========== */
        .btn {
            padding: 8px 12px;
            background: var(--color-primary);
            color: white;
            border: none;
            border-radius: 4px;
            font-family: var(--font-body);
            font-size: 12px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s;
            text-transform: uppercase;
            letter-spacing: 0.3px;
        }
        
        .btn:hover {
            background: #1d4ed8;
            box-shadow: var(--shadow-light);
        }
        
        .btn:active {
            transform: translateY(1px);
        }
        
        .btn.secondary {
            background: var(--color-secondary);
        }
        
        .btn.secondary:hover {
            background: #b91c1c;
        }
        
        .btn-group {
            display: flex;
            gap: 8px;
        }
        
        .btn-group .btn {
            flex: 1;
        }
        
        /* ========== FILTER BUTTONS ========== */
        .filter-buttons {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 8px;
        }
        
        .filter-btn {
            padding: 8px;
            background: var(--bg-main);
            border: 1px solid var(--border-color);
            border-radius: 4px;
            color: var(--text-primary);
            font-size: 11px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s;
            text-transform: uppercase;
            letter-spacing: 0.3px;
        }
        
        .filter-btn.active {
            border-color: var(--color-primary);
            background: rgba(37, 99, 235, 0.05);
            color: var(--color-primary);
        }
        
        /* ========== STATS ========== */
        .stats-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 8px;
        }
        
        .stat-card {
            background: var(--bg-main);
            border: 1px solid var(--border-color);
            border-radius: 4px;
            padding: 12px;
            text-align: center;
        }
        
        .stat-label {
            font-size: 10px;
            font-weight: 600;
            text-transform: uppercase;
            color: var(--text-secondary);
            margin-bottom: 4px;
        }
        
        .stat-value {
            font-size: 18px;
            font-weight: 600;
            color: var(--color-primary);
            font-family: var(--font-mono);
        }
        
        /* ========== SCROLLBAR ========== */
        .panel::-webkit-scrollbar {
            width: 6px;
        }
        
        .panel::-webkit-scrollbar-track {
            background: var(--bg-main);
        }
        
        .panel::-webkit-scrollbar-thumb {
            background: var(--border-color);
            border-radius: 3px;
        }
        
        .panel::-webkit-scrollbar-thumb:hover {
            background: var(--text-secondary);
        }
        
        /* ========== UTILITIES ========== */
        .checkbox-group {
            display: flex;
            flex-direction: column;
            gap: 8px;
        }
        
        .checkbox-item {
            display: flex;
            align-items: center;
            gap: 8px;
        }
        
        .checkbox-item input[type="checkbox"] {
            width: auto;
            cursor: pointer;
            accent-color: var(--color-primary);
        }
        
        .checkbox-item label {
            cursor: pointer;
            font-size: 12px;
        }
        
        .divider {
            height: 1px;
            background: var(--border-color);
            margin: 16px 0;
        }
        
        .text-muted {
            color: var(--text-secondary);
            font-size: 11px;
        }
    </style>
</head>
<body>
    <div id="network"></div>
    
    <div class="panel">
        <!-- Header -->
        <div class="panel-header">
            <div class="panel-title">GPCR Network</div>
            <div class="panel-subtitle">Scientific Visualization</div>
        </div>
        
        <!-- Load Section -->
        <div class="section">
            <div class="section-title">Load Entities</div>
            <div class="control-group">
                <label class="control-label">Entity Type</label>
                <select id="selectType" onchange="updateSelectOptions()">
                    <option value="GPCR">GPCR</option>
                    <option value="LIGAND">Ligand</option>
                    <option value="GENE">Gene</option>
                    <option value="PATHWAY">Pathway</option>
                </select>
            </div>
            <div class="control-group">
                <label class="control-label">Select Item</label>
                <input list="gpcrOptions" id="selectInput" placeholder="Search or select...">
            </div>
            <div class="btn-group">
                <button class="btn" onclick="showSelected()">Add to Network</button>
            </div>
            
            <datalist id="gpcrOptions"></datalist>
            <datalist id="ligandOptions"></datalist>
            <datalist id="geneOptions"></datalist>
            <datalist id="pathwayOptions"></datalist>
            
            <div style="margin-top: 12px;">
                <span class="text-muted">💡 Click "Add to Network" to add nodes cumulatively. Start with 0 nodes and build your analysis.</span>
            </div>
        </div>
        
        <!-- Quick Actions -->
        <div class="section">
            <div class="section-title">Quick Actions</div>
            <div class="btn-group">
                <button class="btn" onclick="selectAllGPCR()">Load All GPCRs</button>
                <button class="btn secondary" onclick="clearAll()">Clear Network</button>
            </div>
        </div>
        
        <!-- Filter Section -->
        <div class="section">
            <div class="section-title">Display Options</div>
            
            <div class="control-group">
                <label class="control-label">Node Types</label>
                <div class="filter-buttons">
                    <button class="filter-btn active" onclick="toggleNodeType('GPCR', this)">GPCR</button>
                    <button class="filter-btn active" onclick="toggleNodeType('LIGAND', this)">Ligand</button>
                    <button class="filter-btn active" onclick="toggleNodeType('GENE', this)">Gene</button>
                    <button class="filter-btn active" onclick="toggleNodeType('PATHWAY', this)">Pathway</button>
                </div>
            </div>
            
            <div class="divider"></div>
            
            <div class="control-group">
                <label class="control-label">GPCR Class</label>
                <select id="classFilter" onchange="applyFilters()">
                    <option value="">All Classes</option>
                    <option value="A">Class A</option>
                    <option value="B">Class B</option>
                    <option value="C">Class C</option>
                    <option value="F">Class F</option>
                </select>
            </div>
            
            <div class="control-group">
                <label class="control-label">Family</label>
                <input type="text" id="familyFilter" placeholder="e.g., Adrenergic" onkeyup="applyFilters()">
            </div>
        </div>
        
        <!-- Search Section -->
        <div class="section">
            <div class="section-title">Search</div>
            <div class="control-group">
                <input type="text" id="searchInput" placeholder="Search by name or ID..." onkeyup="searchNode()">
            </div>
            <button class="btn secondary" onclick="clearSearch()" style="width: 100%;">Clear Search</button>
        </div>
        
        <!-- Statistics -->
        <div class="section">
            <div class="section-title">Network Statistics</div>
            <div class="stats-grid">
                <div class="stat-card">
                    <div class="stat-label">Nodes</div>
                    <div class="stat-value" id="nodeCount">0</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Edges</div>
                    <div class="stat-value" id="edgeCount">0</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">GPCRs</div>
                    <div class="stat-value" id="gpcrCount">0</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Ligands</div>
                    <div class="stat-value" id="ligandCount">0</div>
                </div>
            </div>
        </div>
        
        <!-- Physics & Layout -->
        <div class="section">
            <div class="section-title">Physics & Layout</div>
            
            <div class="control-group">
                <div class="checkbox-item">
                    <input type="checkbox" id="physicsToggle" checked onchange="togglePhysics()">
                    <label for="physicsToggle">Enable Physics</label>
                </div>
            </div>
            
            <div class="control-group">
                <label class="control-label">Physics Strength</label>
                <input type="range" id="physicsSlider" min="0" max="100" value="30" onchange="adjustPhysics()">
                <div style="font-size: 11px; color: var(--text-secondary); margin-top: 4px;" id="physicsValue">30%</div>
            </div>
            
            <div class="control-group">
                <label class="control-label">Layout Algorithm</label>
                <select id="layoutSelect" onchange="changeLayout()">
                    <option value="force">Force-Directed</option>
                    <option value="hierarchical">Hierarchical</option>
                    <option value="radial">Radial</option>
                </select>
            </div>
        </div>
        
        <!-- View Controls -->
        <div class="section">
            <div class="section-title">View</div>
            <div class="btn-group">
                <button class="btn" onclick="zoomFit()">Fit View</button>
                <button class="btn" onclick="resetZoom()">Reset</button>
            </div>
        </div>
    </div>
    
    <script type="text/javascript">
        // State management
        let network = null;
        let nodes = new vis.DataSet();
        let edges = new vis.DataSet();
        let allNodes = [];
        let allEdges = [];
        
        let selectedGPCRIds = new Set();
        let visibleNodeTypes = {
            'GPCR': true,
            'LIGAND': true,
            'GENE': true,
            'PATHWAY': true
        };
        
        let physicsEnabled = true;
        let currentLayout = 'force';
        
        function initNetwork() {
            const container = document.getElementById('network');
            
            const options = {
                physics: {
                    enabled: true,
                    forceAtlas2Based: {
                        gravitationalConstant: -50,
                        centralGravity: 0.01,
                        springLength: 250,
                        springConstant: 0.08,
                        damping: 0.4
                    },
                    maxVelocity: 50,
                    stabilization: { iterations: 200 },
                    solver: 'forceAtlas2Based'
                },
                nodes: {
                    font: {
                        size: 13,
                        color: '#111827',
                        face: 'Source Sans Pro'
                    },
                    borderWidth: 1,
                    borderWidthSelected: 2
                },
                edges: {
                    font: { size: 10, color: '#6b7280' },
                    arrows: { to: {enabled: true, scaleFactor: 0.5} },
                    smooth: { type: 'continuous', roundness: 0.5 }
                },
                interaction: {
                    navigationButtons: true,
                    keyboard: true,
                    zoomView: true,
                    dragView: true,
                    hideEdgesOnDrag: false
                }
            };
            
            network = new vis.Network(container, {nodes: nodes, edges: edges}, options);
            loadData();
        }
        
        async function loadData() {
            try {
                const nodesResponse = await fetch('/api/nodes');
                allNodes = await nodesResponse.json();
                
                const edgesResponse = await fetch('/api/edges');
                allEdges = await edgesResponse.json();
                
                populateDatalists();
                updateStats();
                
            } catch (error) {
                console.error('Error loading data:', error);
            }
        }
        
        function populateDatalists() {
            const selectors = {
                'GPCR': document.getElementById('gpcrOptions'),
                'LIGAND': document.getElementById('ligandOptions'),
                'GENE': document.getElementById('geneOptions'),
                'PATHWAY': document.getElementById('pathwayOptions')
            };
            
            Object.keys(selectors).forEach(type => {
                const typeNodes = allNodes.filter(n => n.group === type).slice(0, 100);
                selectors[type].innerHTML = typeNodes
                    .map(n => `<option value="${n.id} | ${n.label}">${n.label}</option>`)
                    .join('');
            });
        }
        
        function showSelected() {
            const entityType = document.getElementById('selectType').value;
            const inputValue = document.getElementById('selectInput').value;
            
            if (!inputValue) return;
            
            const entityId = inputValue.split('|')[0].trim();
            
            const matching = allNodes.filter(n => n.group === entityType &&
                (n.id === entityId || n.label === inputValue));
            
            if (matching.length === 0) return;
            
            // Keep existing selection, add new ones
            const connectedGPCRs = new Set(selectedGPCRIds);
            
            matching.forEach(entity => {
                allEdges.forEach(edge => {
                    if (edge.from === entity.id) {
                        const toNode = allNodes.find(n => n.id === edge.to);
                        if (toNode?.group === 'GPCR') connectedGPCRs.add(edge.to);
                    }
                    if (edge.to === entity.id) {
                        const fromNode = allNodes.find(n => n.id === edge.from);
                        if (fromNode?.group === 'GPCR') connectedGPCRs.add(edge.from);
                    }
                });
                
                if (entity.group === 'GPCR') connectedGPCRs.add(entity.id);
            });
            
            selectedGPCRIds = connectedGPCRs;
            document.getElementById('selectInput').value = '';
            applyFilters();
        }
        
        function applyFilters() {
            const classFilter = document.getElementById('classFilter').value;
            const familyFilter = document.getElementById('familyFilter').value.toLowerCase();
            const searchQuery = document.getElementById('searchInput').value.toLowerCase();
            
            if (selectedGPCRIds.size === 0) {
                nodes.clear();
                edges.clear();
                updateStats();
                return;
            }
            
            let filteredNodes = [...allNodes];
            let filteredEdges = [...allEdges];
            
            // Find all neighbors of selected GPCRs
            const neighborIds = new Set(selectedGPCRIds);
            allEdges.forEach(edge => {
                if (selectedGPCRIds.has(edge.from)) neighborIds.add(edge.to);
                if (selectedGPCRIds.has(edge.to)) neighborIds.add(edge.from);
            });
            
            filteredNodes = filteredNodes.filter(n => neighborIds.has(n.id));
            filteredEdges = filteredEdges.filter(e => 
                neighborIds.has(e.from) && neighborIds.has(e.to)
            );
            
            // Apply visibility settings
            filteredNodes = filteredNodes.filter(n => visibleNodeTypes[n.group]);
            
            // Class/family filtering for GPCRs
            if (classFilter || familyFilter) {
                filteredNodes = filteredNodes.filter(node => {
                    if (node.group !== 'GPCR') return true;
                    if (classFilter && node.class_gpcr !== classFilter) return false;
                    if (familyFilter && !node.family_gpcr?.toLowerCase().includes(familyFilter)) return false;
                    return true;
                });
                
                const visibleNodeIds = new Set(filteredNodes.map(n => n.id));
                filteredEdges = filteredEdges.filter(e => 
                    visibleNodeIds.has(e.from) && visibleNodeIds.has(e.to)
                );
            }
            
            // Search filter
            if (searchQuery) {
                filteredNodes = filteredNodes.filter(node => {
                    return node.id.toLowerCase().includes(searchQuery) || 
                           (node.label && node.label.toLowerCase().includes(searchQuery));
                });
                
                const visibleNodeIds = new Set(filteredNodes.map(n => n.id));
                filteredEdges = filteredEdges.filter(e => 
                    visibleNodeIds.has(e.from) && visibleNodeIds.has(e.to)
                );
            }
            
            nodes.clear();
            edges.clear();
            nodes.add(filteredNodes);
            edges.add(filteredEdges);
            
            updateStats();
        }
        
        function selectAllGPCR() {
            const gpcrNodes = allNodes.filter(n => n.group === 'GPCR');
            selectedGPCRIds = new Set(gpcrNodes.map(n => n.id));
            applyFilters();
        }
        
        function clearAll() {
            selectedGPCRIds.clear();
            nodes.clear();
            edges.clear();
            updateStats();
        }
        
        function updateSelectOptions() {
            const type = document.getElementById('selectType').value.toLowerCase();
            document.getElementById('selectInput').setAttribute('list', type + 'Options');
            document.getElementById('selectInput').value = '';
        }
        
        function searchNode() {
            applyFilters();
        }
        
        function clearSearch() {
            document.getElementById('searchInput').value = '';
            applyFilters();
        }
        
        function toggleNodeType(type, button) {
            visibleNodeTypes[type] = !visibleNodeTypes[type];
            button.classList.toggle('active');
            applyFilters();
        }
        
        function togglePhysics() {
            physicsEnabled = document.getElementById('physicsToggle').checked;
            network.setOptions({ physics: { enabled: physicsEnabled } });
        }
        
        function adjustPhysics() {
            const strength = document.getElementById('physicsSlider').value / 100;
            document.getElementById('physicsValue').textContent = document.getElementById('physicsSlider').value + '%';
            
            network.setOptions({
                physics: {
                    enabled: true,
                    forceAtlas2Based: {
                        gravitationalConstant: -50 * strength
                    }
                }
            });
        }
        
        function changeLayout() {
            const layout = document.getElementById('layoutSelect').value;
            currentLayout = layout;
            
            const options = {
                hierarchical: {
                    physics: { enabled: true, hierarchicalRepulsion: { enabled: true } }
                },
                force: {
                    physics: { enabled: true, forceAtlas2Based: { enabled: true } }
                },
                radial: {
                    physics: { enabled: false }
                }
            };
            
            if (options[layout]) {
                network.setOptions(options[layout]);
            }
        }
        
        function zoomFit() {
            if (nodes.length > 0) {
                network.fit({ animation: { duration: 500 } });
            }
        }
        
        function resetZoom() {
            if (nodes.length > 0) {
                network.fit({ animation: { duration: 500 } });
            }
        }
        
        function updateStats() {
            const visibleNodes = nodes.length;
            const visibleEdges = edges.length;
            const gpcrCount = nodes.get({filter: n => n.group === 'GPCR'}).length;
            const ligandCount = nodes.get({filter: n => n.group === 'LIGAND'}).length;
            
            document.getElementById('nodeCount').textContent = visibleNodes;
            document.getElementById('edgeCount').textContent = visibleEdges;
            document.getElementById('gpcrCount').textContent = gpcrCount;
            document.getElementById('ligandCount').textContent = ligandCount;
        }
        
        window.addEventListener('load', initNetwork);
    </script>
</body>
</html>
"""


# API endpoints

@app.route('/api/nodes')
def get_nodes():
    # Load data if not loaded yet
    if not ALL_NODES:
        load_data()
    return jsonify(ALL_NODES)

@app.route('/api/edges')
def get_edges():
    # Load data if not loaded yet
    if not ALL_EDGES:
        load_data()
    return jsonify(ALL_EDGES)

@app.route('/api/nodes/filter')
def get_filtered_nodes():
    # Load data if not loaded yet
    if not ALL_NODES:
        load_data()
    
    group = request.args.get('group')
    if group:
        filtered = [n for n in ALL_NODES if n['group'] == group]
    else:
        filtered = ALL_NODES
    return jsonify(filtered)

@app.route('/api/subgraph')
def get_subgraph():
    # Load data if not loaded yet
    if not ALL_NODES:
        load_data()
    
    selected_gpcrs = request.args.getlist('selected_gpcrs')
    visible_types = request.args.getlist('visible_types')
    class_filter = request.args.get('class_filter')
    family_filter = request.args.get('family_filter', '').lower()

    if not selected_gpcrs:
        return jsonify({'nodes': [], 'edges': []})

    visible_nodes = []
    for node in ALL_NODES:
        if node['group'] not in visible_types:
            continue
        if node['group'] == 'GPCR':
            if node['id'] not in selected_gpcrs:
                continue
            if class_filter and node.get('class_gpcr') != class_filter:
                continue
            if family_filter and family_filter not in (node.get('family_gpcr') or '').lower():
                continue
        visible_nodes.append(node)

    neighbor_ids = set()
    for edge in ALL_EDGES:
        if edge['from'] in selected_gpcrs:
            neighbor_ids.add(edge['to'])
        if edge['to'] in selected_gpcrs:
            neighbor_ids.add(edge['from'])

    visible_nodes = [n for n in visible_nodes if n['group'] == 'GPCR' or n['id'] in neighbor_ids]
    visible_node_ids = {n['id'] for n in visible_nodes}
    visible_edges = [e for e in ALL_EDGES if e['from'] in visible_node_ids and e['to'] in visible_node_ids]

    return jsonify({'nodes': visible_nodes, 'edges': visible_edges})


# ========== MAIN ==========

if __name__ == '__main__':
    database_file = "data/database.json"
    if os.path.exists(database_file):
        load_data(database_file)
        logger.info("Starting GPCR Network Visualization on http://localhost:5000")
        app.run(debug=True, host='0.0.0.0', port=5000)
    else:
        logger.error(f"Database file {database_file} not found. Run the main pipeline first.")