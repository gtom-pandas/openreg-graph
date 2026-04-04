"""
seed_db.py — Seed the Neo4j database with real EU 2023/915 contaminant data.
Source: Regulation (EU) 2023/915 on maximum levels of certain contaminants in food.
Run: python src/seed_db.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from neo4j import GraphDatabase
from config import NEO4J_URI, NEO4J_AUTH

# Real data extracted from EU 2023/915
SEED_DATA = [
    # Lead (Plomb)
    {"regulation": "UE 2023/915", "contaminant": "Plomb", "matrix": "Lait de vache", "value": 0.02, "unit": "mg/kg"},
    {"regulation": "UE 2023/915", "contaminant": "Plomb", "matrix": "Viande bovine", "value": 0.10, "unit": "mg/kg"},
    {"regulation": "UE 2023/915", "contaminant": "Plomb", "matrix": "Légumes feuilles", "value": 0.30, "unit": "mg/kg"},
    # Cadmium
    {"regulation": "UE 2023/915", "contaminant": "Cadmium", "matrix": "Chocolat noir", "value": 0.80, "unit": "mg/kg"},
    {"regulation": "UE 2023/915", "contaminant": "Cadmium", "matrix": "Céréales", "value": 0.10, "unit": "mg/kg"},
    {"regulation": "UE 2023/915", "contaminant": "Cadmium", "matrix": "Légumes feuilles", "value": 0.20, "unit": "mg/kg"},
    # Arsenic inorganique
    {"regulation": "UE 2023/915", "contaminant": "Arsenic inorganique", "matrix": "Riz blanc poli", "value": 0.20, "unit": "mg/kg"},
    {"regulation": "UE 2023/915", "contaminant": "Arsenic inorganique", "matrix": "Riz complet", "value": 0.25, "unit": "mg/kg"},
    # Nitrates
    {"regulation": "UE 2023/915", "contaminant": "Nitrates", "matrix": "Épinards frais", "value": 3000, "unit": "mg/kg"},
    {"regulation": "UE 2023/915", "contaminant": "Nitrates", "matrix": "Laitue", "value": 4000, "unit": "mg/kg"},
    {"regulation": "UE 2023/915", "contaminant": "Nitrates", "matrix": "Roquette", "value": 6000, "unit": "mg/kg"},
    # Aflatoxines
    {"regulation": "UE 2023/915", "contaminant": "Aflatoxine B1", "matrix": "Arachides", "value": 2.0, "unit": "µg/kg"},
    {"regulation": "UE 2023/915", "contaminant": "Aflatoxine B1", "matrix": "Amandes", "value": 2.0, "unit": "µg/kg"},
    {"regulation": "UE 2023/915", "contaminant": "Aflatoxine totale", "matrix": "Arachides", "value": 4.0, "unit": "µg/kg"},
    # Ochratoxine A
    {"regulation": "UE 2023/915", "contaminant": "Ochratoxine A", "matrix": "Café torréfié", "value": 5.0, "unit": "µg/kg"},
    {"regulation": "UE 2023/915", "contaminant": "Ochratoxine A", "matrix": "Raisins secs", "value": 10.0, "unit": "µg/kg"},
    # Mercury
    {"regulation": "UE 2023/915", "contaminant": "Mercure", "matrix": "Poissons prédateurs", "value": 1.0, "unit": "mg/kg"},
    {"regulation": "UE 2023/915", "contaminant": "Mercure", "matrix": "Thon en conserve", "value": 1.0, "unit": "mg/kg"},
    # Dioxines
    {"regulation": "UE 2023/915", "contaminant": "Dioxines et PCB", "matrix": "Huile végétale", "value": 0.75, "unit": "pg TEQ/g"},
]

def seed_database():
    print("Connecting to Neo4j...")
    driver = None
    try:
        driver = GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH)
        driver.verify_connectivity()
        print("✅ Connection successful.")
        with driver.session() as session:
            print("🗑️  Clearing existing data...")
            session.run("MATCH (n) DETACH DELETE n")
            print(f"📥 Inserting {len(SEED_DATA)} real regulatory rules...")
            query = """
            UNWIND $rules AS row
            MERGE (r:Regulation {id: row.regulation, title: "Règlement (UE) 2023/915 relatif aux teneurs maximales en contaminants"})
            MERGE (c:Contaminant {name: row.contaminant})
            MERGE (f:FoodMatrix {name: row.matrix})
            MERGE (r)-[:DEFINES_LIMIT {value: row.value, unit: row.unit}]->(c)
            MERGE (c)-[:FOUND_IN]->(f)
            """
            session.run(query, rules=SEED_DATA)
            print(f"✅ Done. {len(SEED_DATA)} rules inserted into graph.")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        if driver:
            driver.close()

if __name__ == "__main__":
    seed_database()

