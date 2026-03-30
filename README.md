# OpenReg Graph: Local-First GraphRAG for Food Safety

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![Neo4j](https://img.shields.io/badge/Neo4j-5.15-green.svg)
![Ollama](https://img.shields.io/badge/AI-Ollama%20Local-orange.svg)
![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-red.svg)
![Neo4j AuraDB](https://img.shields.io/badge/Neo4j-AuraDB%20Cloud-green.svg)
![Claude](https://img.shields.io/badge/AI-Claude%20(Anthropic)-purple.svg)
![Zerve](https://img.shields.io/badge/Platform-Zerve%20AI-blue.svg)
![Live](https://img.shields.io/badge/Status-Live%20Demo-brightgreen.svg)

**OpenReg Graph** is a Retrieval-Augmented Generation (RAG) system specialized in structured regulatory data. Unlike traditional vector-based RAGs, it builds a **Knowledge Graph** to understand hierarchical relationships (e.g., *Regulation -> defines limit -> Contaminant -> found in -> Food Matrix*).

Built to run **100% locally** for privacy and compliance (using Ollama and Docker).
I did this POC for fun because i work in quality and I often interract with contaminants and need all regulatory data for technology watch and updating some processes.

> **New:** This project now has a [live cloud deployment](#cloud-evolution-foodreggraph-production-deployment) with an interactive dashboard, RASFF alert integration, and AI-powered compliance reports.

## Architecture

The system follows an ETL (Extract, Transform, Load) pipeline:

1.  **Ingestion:** Parses PDF Regulations (e.g., EU 2023/915).
2.  **Extraction (LLM):** Uses a local LLM (Mistral via Ollama) to extract entities (Contaminants, Thresholds, Foods).
3.  **Storage:** Stores structured triples in **Neo4j** (Graph Database).
4.  **Retrieval & Chat:** A Streamlit interface queries the graph using Cypher to answer user questions precisely.

## Prerequisites

* **Docker Desktop** (for the Neo4j database).
* **Python 3.10+**.
* **Ollama** (installed locally) with the `mistral` model pulled.

## Installation & Setup

### 1. Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/openreg-graph.git
cd openreg-graph
```

### 2. Setup Python Environment
```bash
python -m venv venv
# Windows:
.\venv\Scripts\Activate
# Mac/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Start Infrastructure (Neo4j)
```bash
docker compose up -d
```
Wait 10-20 seconds for the database to be fully healthy.

### 4. Setup AI Model
Ensure Ollama is running, then pull the model:

```bash
ollama pull mistral
```

## Usage

### Step 1: Generate & Ingest Data
Create dummy data (Regulation EU 2023/915 sample) and inject it into the Graph.

```bash
# 1. Generate the PDF
python src/generate_data.py

# 2. Analyze PDF with AI and populate Neo4j
python src/ingest_pdf.py
```

### Step 2: Launch the Web Assistant
Start the Chatbot interface to query the regulations.

```bash
streamlit run src/app.py
```
Open your browser at http://localhost:8501.

## Why GraphRAG?

Vector search (classic RAG) struggles with specific numerical values attached to precise entities (e.g., distinguishing the nitrate limit for Spinach vs. Lettuce). By using a Knowledge Graph, we enforce strict relationships: `(Spinach)-[:HAS_LIMIT {val: 3500}]->(Nitrates)` This drastically reduces hallucinations in compliance contexts.

I also wanted to explore GraphRAG as an opening to my diploma thesis around classic RAG for quality data analysis

## Project Structure

- `src/pipeline.py`: Core logic for Text-to-Graph extraction.
- `src/ingest_pdf.py`: PDF parsing and batch ingestion.
- `src/app.py`: Streamlit frontend with "Chain of Thought" debugging sidebar.
- `docker-compose.yml`: Neo4j infrastructure definition.

---

## Cloud Evolution: FoodRegGraph (Production Deployment)

The original local POC was evolved into a **production-grade cloud application** called **FoodRegGraph**, deployed as a live interactive dashboard.

### What changed

| Aspect | Original (Local) | Cloud Evolution |
|--------|------------------|-----------------|
| **Infrastructure** | Docker + local Neo4j | Neo4j AuraDB (cloud) |
| **AI Model** | Mistral via Ollama (local) | Claude (Anthropic) via Zerve GenAI blocks |
| **Data Pipeline** | Manual PDF parsing + local ingestion | Automated canvas pipeline: PDF + CSV ingestion |
| **Data Sources** | Single PDF (EU 2023/915 sample) | EU Regulation 2023/915 (PDF) + RASFF historical alerts (CSV, 500 notifications) |
| **Frontend** | Local Streamlit chatbot | Deployed Streamlit dashboard with 6 interactive tabs |
| **Deployment** | `localhost:8501` | Live cloud app via Zerve Hub |

### Cloud Architecture

The cloud version follows a **canvas-based pipeline** on Zerve AI:

1. **`neo4j_regulatory_graph`** — Ingests regulatory data (EU 2023/915) and RASFF CSV alerts into Neo4j AuraDB. Extracts all variables for the dashboard.
2. **`neo4j_retriever`** — Queries the Knowledge Graph for a specific food product (e.g. peanuts/arachides), builds a structured JSON context with regulations + historical alerts.
3. **`foodreggraph_conformit_arachides`** (GenAI block) — Claude generates a professional compliance report based on the graph context (GraphRAG pattern).
4. **`main.py`** (Streamlit deploy) — Interactive dashboard with: regulatory search, analytics, knowledge graph explorer, risk assessment, AI compliance report, and database enrichment via document upload.

### Dashboard Features

- **Global search** with multilingual aliases (EN/FR: peanut ↔ arachide, spinach ↔ épinard, etc.)
- **Regulatory Obligations** — Limits per contaminant from EU 2023/915
- **RASFF Historical Alerts** — Filtered by product, country, risk level
- **Interactive Knowledge Graph** — Visual exploration with node highlighting and filtering
- **AI Risk Assessment** — Automated scoring based on regulatory density and alert severity
- **AI Compliance Report** — Pre-generated by Claude via GraphRAG
- **Database Enrichment** — Upload new regulatory PDFs or RASFF CSVs to expand the knowledge base

### Knowledge Graph Schema

```
(Regulation) --[DEFINES_LIMIT {value, unit}]--> (Contaminant) --[FOUND_IN]--> (FoodMatrix)
(Notification) --[CONCERNE_PRODUIT]--> (FoodMatrix)
(Notification) --[SIGNALE_DANGER]--> (Contaminant)
```

### Live Demo

- **Dashboard**: [foodreggraph.hub.zerve.cloud](https://foodreggraph.hub.zerve.cloud)
- **Zerve Project**: [app.zerve.ai/notebook/82bc4946-3ef3-41e2-93ff-e233701e0d7b](https://app.zerve.ai/notebook/82bc4946-3ef3-41e2-93ff-e233701e0d7b)

### Tech Stack (Cloud Version)

- **Platform**: Zerve AI Canvas
- **Database**: Neo4j AuraDB (cloud)
- **GenAI**: Claude (Anthropic) via Zerve GenAI blocks
- **Frontend**: Streamlit (deployed via Zerve Hub)
- **Data**: EU Regulation 2023/915 (PDF), RASFF open data (CSV)
- **Visualization**: Plotly, streamlit-agraph

## License

MIT License.
