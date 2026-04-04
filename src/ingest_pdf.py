import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import fitz  # PyMuPDF
import ollama
import json
from neo4j import GraphDatabase
from config import NEO4J_URI as URI, NEO4J_AUTH as AUTH, OLLAMA_MODEL

# --- CONFIGURATION ---
PDF_PATH = "data/reglement_test.pdf"

# --- 1. PDF PARSING ---
def read_pdf(file_path):
    print(f"Reading file: {file_path}")
    doc = fitz.open(file_path)
    text_chunks = []
    
    # Process each page
    for page_num, page in enumerate(doc):
        text = page.get_text()
        # Normalize whitespace
        clean_text = text.replace('\n', ' ').strip()
        if len(clean_text) > 50:  # Skip empty or minimal pages
            text_chunks.append(clean_text)
            
    print(f"Document split into {len(text_chunks)} chunks (pages).")
    return text_chunks

# --- 2. LLM-BASED ENTITY EXTRACTION ---
def analyze_chunk_with_llm(text):
    # Prompt designed to extract MULTIPLE rules per page
    system_prompt = """
    Tu es un expert QHSE. Ta tâche est d'extraire TOUTES les limites de contaminants présentes dans le texte.
    Réponds UNIQUEMENT avec un objet JSON contenant une liste "rules".
    
    Exemple de format attendu :
    {
      "rules": [
        {
          "regulation": "UE 2023/915",
          "contaminant": "Plomb",
          "matrix": "Lait",
          "value": 0.02,
          "unit": "mg/kg"
        },
        {
          "regulation": "UE 2023/915",
          "contaminant": "Cadmium",
          "matrix": "Chocolat",
          "value": 0.1,
          "unit": "mg/kg"
        }
      ]
    }
    """
    
    try:
        response = ollama.chat(model=OLLAMA_MODEL, messages=[
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': f"Extrais les données de ce texte : {text}"}
        ])
        
        # Strip markdown formatting from LLM response
        content = response['message']['content']
        content = content.replace("```json", "").replace("```", "").strip()
        
        return json.loads(content)
    except Exception as e:
        print(f"LLM error on chunk: {e}")
        return None

# --- 3. GRAPH PERSISTENCE ---
def save_rules_to_graph(driver, rules_list):
    query = """
    UNWIND $rules AS row
    MERGE (r:Regulation {id: COALESCE(row.regulation, "Règlement Inconnu")})
    MERGE (c:Contaminant {name: row.contaminant})
    MERGE (f:FoodMatrix {name: row.matrix})
    MERGE (r)-[:DEFINES_LIMIT {value: row.value, unit: row.unit}]->(c)
    MERGE (c)-[:FOUND_IN]->(f)
    """
    with driver.session() as session:
        session.run(query, rules=rules_list)
        print(f"{len(rules_list)} rules saved to graph.")

# --- MAIN ---
def main():
    # A. Validate prerequisites
    if not os.path.exists(PDF_PATH):
        print(f"ERROR: File {PDF_PATH} does not exist. Generate it first.")
        return

    driver = GraphDatabase.driver(URI, auth=AUTH)

    # B. Traitement
    chunks = read_pdf(PDF_PATH)
    
    all_rules = []
    print("Starting LLM analysis...")
    
    for i, chunk in enumerate(chunks):
        print(f"--- Analyse page {i+1}/{len(chunks)} ---")
        result = analyze_chunk_with_llm(chunk)
        
        if result and "rules" in result:
            print(f"Found {len(result['rules'])} rules.")
            all_rules.extend(result['rules'])
        else:
            print("No relevant data found on this page.")

    # C. Sauvegarde finale
    if all_rules:
        save_rules_to_graph(driver, all_rules)
        print("Done. Check Neo4j.")
    
    driver.close()

if __name__ == "__main__":
    main()