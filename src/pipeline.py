import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import ollama
import json
import re  # Text sanitization
from neo4j import GraphDatabase
from config import NEO4J_URI as URI, NEO4J_AUTH as AUTH, OLLAMA_MODEL

# --- LLM EXTRACTION ENGINE ---
def extract_data_with_llm(text_chunk):
    print(f"Analyzing text with Mistral...")
    
    # System prompt with one-shot example for consistent output formatting
    system_prompt = """
    Tu es un assistant expert en structuration de données réglementaires.
    Ton unique but est d'extraire les entités du texte fourni.
    Tu DOIS répondre uniquement au format JSON valide. Pas de phrase d'intro, pas de markdown.
    
    Format attendu :
    {
        "regulation_id": "Code du règlement (ex: UE 2023/915)",
        "contaminant": "Nom du contaminant",
        "food_matrix": "Produit alimentaire concerné",
        "threshold_value": "Valeur numérique (ex: 0.02)",
        "unit": "Unité (ex: mg/kg)"
    }
    """

    response = ollama.chat(model=OLLAMA_MODEL, messages=[
        {'role': 'system', 'content': system_prompt},
        {'role': 'user', 'content': f"Analyse ce texte : {text_chunk}"}
    ])

    raw_content = response['message']['content']
    
    # JSON sanitization: strip markdown code block syntax
    clean_json = raw_content.replace("```json", "").replace("```", "").strip()
    
    try:
        data = json.loads(clean_json)
        return data
    except json.JSONDecodeError:
        print(f"WARNING: LLM generated invalid JSON: {clean_json}")
        return None

# --- GRAPH DATABASE PERSISTENCE ---
def insert_into_graph(driver, data):
    if not data:
        return

    print(f"Saving to Neo4j: {data['contaminant']} -> {data['food_matrix']}")
    
    # MERGE prevents duplicate nodes (idempotent upsert)
    query = """
    MERGE (r:Regulation {id: $reg_id})
    MERGE (c:Contaminant {name: $contaminant})
    MERGE (f:FoodMatrix {name: $matrix})
    
    // Create relationships with threshold properties
    MERGE (r)-[:DEFINES_LIMIT {value: $val, unit: $unit}]->(c)
    MERGE (c)-[:FOUND_IN]->(f)
    """
    
    with driver.session() as session:
        session.run(query, 
                    reg_id=data.get('regulation_id', 'Inconnu'),
                    contaminant=data.get('contaminant', 'Inconnu'),
                    matrix=data.get('food_matrix', 'Inconnu'),
                    val=float(data.get('threshold_value', 0.0)),
                    unit=data.get('unit', 'N/A')
                   )

# --- ORCHESTRATION ---
def run_pipeline():
    # 1. Sample regulatory text (EU Regulation 2023/915 excerpt)
    raw_text = """
    En vertu du Règlement (UE) 2023/915, la teneur maximale en arsenic inorganique 
    dans le riz usiné non étuvé (riz blanc poli) est fixée à 0,20 mg/kg.
    """
    
    # 2. Initialize database connection
    driver = GraphDatabase.driver(URI, auth=AUTH)
    
    try:
        # 3. Extract entities via LLM
        extracted_data = extract_data_with_llm(raw_text)
        
        # 4. Persist to graph
        if extracted_data:
            print("Extracted data:", extracted_data)
            insert_into_graph(driver, extracted_data)
            print("Success. Data integrated into graph.")
        else:
            print("Extraction failed.")
            
    finally:
        driver.close()

if __name__ == "__main__":
    run_pipeline()