# OpenReg Graph: Local-First GraphRAG for Food Safety

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![Neo4j](https://img.shields.io/badge/Neo4j-5.15-green.svg)
![Ollama](https://img.shields.io/badge/AI-Ollama%20Local-orange.svg)
![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-red.svg)

**OpenReg Graph** is a Retrieval-Augmented Generation (RAG) system specialized in structured regulatory data. Unlike traditional vector-based RAGs, it builds a **Knowledge Graph** to understand hierarchical relationships (e.g., *Regulation -> defines limit -> Contaminant -> found in -> Food Matrix*).

Built to run **100% locally** for privacy and compliance (using Ollama and Docker).
I did this POC for fun because i work in quality and I often interract with contaminants and need all regulatory data for technology watch and updating some processes.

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

## License

MIT License.
