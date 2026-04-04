import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st
import ollama
from neo4j import GraphDatabase
from config import NEO4J_URI as URI, NEO4J_AUTH as AUTH, OLLAMA_MODEL

# --- CONFIGURATION ---
st.set_page_config(page_title="OpenReg Graph", page_icon="🥗")

# --- BACKEND FUNCTIONS ---
def get_driver():
    return GraphDatabase.driver(URI, auth=AUTH)

def extract_search_term(question):
    # Disambiguation-optimized prompt: prioritize food products over contaminants.
    system_prompt = """
    Tu es un extracteur d'entités pour un moteur de recherche.
    Ton objectif : Identifier l'élément le plus précis pour filtrer la base de données.
    
    RÈGLES DE PRIORITÉ :
    1. Si la question mentionne un PRODUIT ALIMENTAIRE (ex: Épinards, Café, Riz), c'est TA PRIORITÉ ABSOLUE. Extrais-le.
    2. Si aucun produit n'est cité, alors extrais le CONTAMINANT (ex: Plomb, Nitrates).
    3. Réponds par UN SEUL mot ou groupe nominal. Pas de phrase.
    
    Exemple 1 : "Quelle limite de nitrates pour les épinards ?" -> Réponse : épinards
    Exemple 2 : "Parle-moi du plomb" -> Réponse : plomb
    """
    
    response = ollama.chat(model=OLLAMA_MODEL, messages=[
        {'role': 'system', 'content': system_prompt},
        {'role': 'user', 'content': question}
    ])
    
    # Sanitize: remove parenthetical content, quotes, and extra whitespace
    clean_term = response['message']['content'].split('(')[0].replace('"', '').strip()
    return clean_term

def query_graph(driver, term):
    # Fuzzy search using APOC text normalization
    cypher_query = """
    MATCH (n) 
    WHERE (n:FoodMatrix OR n:Contaminant) 
    AND apoc.text.clean(n.name) CONTAINS apoc.text.clean($term)
    
    OPTIONAL MATCH path = (r:Regulation)-[rel:DEFINES_LIMIT]->(c:Contaminant)-[:FOUND_IN]->(f:FoodMatrix)
    WHERE n = c OR n = f
    
    RETURN c.name as contaminant, f.name as food, rel.value as limit, rel.unit as unit, r.id as regulation
    """
    with driver.session() as session:
        result = session.run(cypher_query, term=term)
        return [record.data() for record in result]

def generate_answer(question, context):
    if not context:
        return "Je n'ai pas trouvé d'information spécifique dans la base de données."
    
    system_prompt = f"""
    Tu es un assistant QHSE précis. Utilise UNIQUEMENT le contexte ci-dessous.
    Attention : Il peut y avoir plusieurs règles pour différents produits. Associe bien la bonne limite au bon produit.
    
    CONTEXTE : {str(context)}
    """
    response = ollama.chat(model=OLLAMA_MODEL, messages=[
        {'role': 'system', 'content': system_prompt},
        {'role': 'user', 'content': question}
    ])
    return response['message']['content']

# --- USER INTERFACE ---
st.title("🥗 OpenReg-Graph Assistant")
st.markdown("Posez vos questions sur la réglementation alimentaire (UE 2023/915).")

# Chat history state management
if "messages" not in st.session_state:
    st.session_state.messages = []

# Render previous messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# User input handler
if prompt := st.chat_input("Ex: Quelle est la limite pour le café ?"):
    # 1. Display user query
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # 2. Process query with loading indicator
    with st.spinner("Analyse du graphe en cours..."):
        driver = get_driver()
        try:
            # A. Extract search term
            term = extract_search_term(prompt)
            
            # B. Query knowledge graph
            context_data = query_graph(driver, term)
            
            # C. Generate response
            response_text = generate_answer(prompt, context_data)
            
            # D. Display response
            st.session_state.messages.append({"role": "assistant", "content": response_text})
            with st.chat_message("assistant"):
                st.markdown(response_text)
            
            # E. Debug sidebar
            with st.sidebar:
                st.header("🔍 Sous le capot")
                st.write(f"**Mot-clé extrait :** `{term}`")
                st.write("**Données brutes du Graphe :**")
                st.json(context_data)
                
        except Exception as e:
            st.error(f"Technical error: {e}")
        finally:
            driver.close()