from neo4j import GraphDatabase
import os

# --- CONFIGURATION ---
URI = "bolt://localhost:7687"
AUTH = ("neo4j", "password123") 

def seed_database():
    print("Connecting to Neo4j...")
    
    # 1. Initialize connection
    try:
        driver = GraphDatabase.driver(URI, auth=AUTH)
        driver.verify_connectivity()
        print("Connection successful.")

        # 2. Execute within session scope
        with driver.session() as session:
            
            # Clear existing data for idempotent seeding
            print("Clearing database...")
            session.run("MATCH (n) DETACH DELETE n")
            
            # Insert test data
            print("Injection des données de test")
            
            # Cypher syntax: (variable:Label {property: value})
            cypher_query = """
            CREATE (reg:Regulation {id: "UE 2023/915", title: "Règlement Contaminants"})
            CREATE (plomb:Contaminant {name: "Plomb", toxicity: "High"})
            CREATE (lait:FoodMatrix {name: "Lait de vache"})
            
            // Create relationships with limit properties
            CREATE (reg)-[:DEFINES_LIMIT {max_value: 0.02, unit: "mg/kg"}]->(plomb)
            
            // Link contaminant to food matrix
            CREATE (plomb)-[:FOUND_IN]->(lait)
            """
            
            session.run(cypher_query)
            print("Test data injected. Database now contains 3 nodes.")

    except Exception as e:
        print(f"Critical error: {e}")
        print("Verify Docker is running with 'docker compose ps'")
    
    finally:
        # 3. Cleanup: always close driver to release resources
        if 'driver' in locals():
            driver.close()
            print("Connection closed.")

if __name__ == "__main__":
    seed_database()
