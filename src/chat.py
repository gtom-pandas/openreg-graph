import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import ollama
from neo4j import GraphDatabase
from config import NEO4J_URI as URI, NEO4J_AUTH as AUTH, OLLAMA_MODEL

# --- 1. NATURAL LANGUAGE UNDERSTANDING ---
def extract_search_term(question):
    print("Analyzing question...")
    
    # Strict entity extraction: no translation, no added context
    system_prompt = """
    Tu es un extracteur d'entités strict.
    Ta mission : Identifier le produit alimentaire ou le contaminant principal dans la phrase.
    Règles :
    1. Réponds UNIQUEMENT par le mot ou le groupe nominal exact (en français).
    2. PAS de traduction, PAS d'explications, PAS de parenthèses.
    3. Si le mot est au pluriel, garde-le au pluriel.
    
    Exemple User: "C'est quoi la limite pour les pommes ?"
    Réponse Assistant: pommes
    """

    response = ollama.chat(model=OLLAMA_MODEL, messages=[
        {'role': 'system', 'content': system_prompt},
        {'role': 'user', 'content': question}
    ])
    
    # Post-processing: remove parenthetical content, quotes, punctuation
    term = response['message']['content']
    term = term.split('(')[0] # Garde ce qu'il y a avant la parenthèse
    term = term.replace('"', '').replace("'", "").replace(".", "").strip()
    
    print(f"Extracted keyword: '{term}'")
    return term

# --- 2. KNOWLEDGE GRAPH RETRIEVAL ---
def query_graph(driver, term):
    print(f"Searching Neo4j for: {term}...")
    
    # APOC text normalization for accent/case-insensitive matching
    cypher_query = """
    MATCH (n) 
    WHERE (n:FoodMatrix OR n:Contaminant) 
    AND apoc.text.clean(n.name) CONTAINS apoc.text.clean($term)
    
    OPTIONAL MATCH path = (r:Regulation)-[rel:DEFINES_LIMIT]->(c:Contaminant)-[:FOUND_IN]->(f:FoodMatrix)
    WHERE n = c OR n = f
    
    RETURN 
        c.name as contaminant, 
        f.name as food, 
        rel.value as limit, 
        rel.unit as unit,
        r.id as regulation
    """
    
    with driver.session() as session:
        result = session.run(cypher_query, term=term)
        data = [record.data() for record in result]
        return data

# --- 3. RESPONSE GENERATION ---
def generate_answer(question, context_data):
    if not context_data:
        return "Désolé, je n'ai trouvé aucune information correspondante dans la base réglementaire."

    print("Generating response...")
    # Serialize graph data for LLM context
    context_text = str(context_data)
    
    system_prompt = f"""
    Tu es un assistant expert en sécurité alimentaire.
    Utilise UNIQUEMENT les données de contexte suivantes pour répondre à la question de l'utilisateur.
    Si la réponse n'est pas dans le contexte, dis que tu ne sais pas.
    
    DONNÉES DE CONTEXTE (Issues du Graphe) :
    {context_text}
    """
    
    response = ollama.chat(model=OLLAMA_MODEL, messages=[
        {'role': 'system', 'content': system_prompt},
        {'role': 'user', 'content': question}
    ])
    
    return response['message']['content']

# --- MAIN ---
def main():
    driver = GraphDatabase.driver(URI, auth=AUTH)
    
    print("\n--- FOOD SAFETY ASSISTANT (Type 'exit' to quit) ---")
    
    while True:
        question = input("\nYour question: ")
        if question.lower() in ['exit', 'quit', 'q']:
            break
            
        try:
            # Step A: Extract entity from question
            keyword = extract_search_term(question)
            
            # Step B: Retrieve data from graph
            graph_data = query_graph(driver, keyword)
            
            if graph_data:
                print(f"{len(graph_data)} facts found in graph.")
                
                # Step C: Generate final answer
                answer = generate_answer(question, graph_data)
                print(f"\nAssistant: {answer}")
            else:
                print("\nAssistant: No matching information found.")
                
        except Exception as e:
            print(f"Error: {e}")

    driver.close()

if __name__ == "__main__":
    main()