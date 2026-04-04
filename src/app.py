import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st
import pandas as pd
import plotly.express as px
from neo4j import GraphDatabase
from streamlit_agraph import agraph, Node, Edge, Config

from config import NEO4J_URI as URI, NEO4J_AUTH as AUTH, OLLAMA_MODEL
from chat import extract_search_term, query_graph, generate_answer

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="OpenReg Graph",
    page_icon="🥗",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- HELPER FUNCTIONS ---

@st.cache_resource
def get_driver():
    return GraphDatabase.driver(URI, auth=AUTH)

@st.cache_data(ttl=300)
def load_all_rules(_driver):
    cypher = """
    MATCH (r:Regulation)-[rel:DEFINES_LIMIT]->(c:Contaminant)-[:FOUND_IN]->(f:FoodMatrix)
    RETURN c.name as contaminant, f.name as matrix, rel.value as value, rel.unit as unit, r.id as regulation
    """
    with _driver.session() as session:
        result = session.run(cypher)
        rows = [record.data() for record in result]
    return pd.DataFrame(rows) if rows else pd.DataFrame(
        columns=["contaminant", "matrix", "value", "unit", "regulation"]
    )

def load_graph_data(_driver):
    cypher = """
    MATCH (r:Regulation)-[rel:DEFINES_LIMIT]->(c:Contaminant)-[:FOUND_IN]->(f:FoodMatrix)
    RETURN r, c, f, rel
    """
    nodes = []
    edges = []
    seen_ids = set()

    with _driver.session() as session:
        result = session.run(cypher)
        for record in result:
            r = record["r"]
            c = record["c"]
            f = record["f"]
            rel = record["rel"]

            r_id = f"reg_{r['id']}"
            c_id = f"cnt_{c['name']}"
            f_id = f"fmd_{f['name']}"

            if r_id not in seen_ids:
                nodes.append(Node(id=r_id, label=r["id"], color="#2196F3", size=25))
                seen_ids.add(r_id)
            if c_id not in seen_ids:
                nodes.append(Node(id=c_id, label=c["name"], color="#F44336", size=20))
                seen_ids.add(c_id)
            if f_id not in seen_ids:
                nodes.append(Node(id=f_id, label=f["name"], color="#4CAF50", size=15))
                seen_ids.add(f_id)

            edges.append(Edge(
                source=r_id,
                target=c_id,
                label=f"{rel['value']} {rel['unit']}",
                color="#9E9E9E"
            ))
            edges.append(Edge(
                source=c_id,
                target=f_id,
                label="found in",
                color="#BDBDBD"
            ))

    return nodes, edges

# --- STARTUP: NEO4J CONNECTIVITY CHECK ---
try:
    driver = get_driver()
    driver.verify_connectivity()
except Exception as e:
    st.error(f"Cannot connect to Neo4j: {e}. Make sure Docker is running: docker compose up -d")
    st.stop()

# --- HEADER ---
st.title("🥗 OpenReg Graph")
st.markdown("AI-powered regulatory intelligence for food safety — EU 2023/915")
st.caption("Knowledge base: EU Regulation 2023/915 · 19 rules · 9 contaminants")

# --- TABS ---
tab1, tab2, tab3 = st.tabs(["🔍 Search & Q&A", "🕸️ Graph Explorer", "⚠️ Risk Dashboard"])

# =========================================================
# TAB 1 — SEARCH & Q&A
# =========================================================
with tab1:
    # Session state initialisation
    _defaults = {"search_query": "", "search_results": [], "search_term_extracted": "", "ai_answer": ""}
    for key, default in _defaults.items():
        if key not in st.session_state:
            st.session_state[key] = default

    # Quick example buttons
    st.markdown("**Quick examples:**")
    col_ex1, col_ex2, col_ex3, col_ex4, _ = st.columns([1, 1, 1.5, 1, 4])
    if col_ex1.button("Plomb"):
        st.session_state.search_query = "Plomb"
    if col_ex2.button("Nitrates"):
        st.session_state.search_query = "Nitrates"
    if col_ex3.button("Aflatoxine B1"):
        st.session_state.search_query = "Aflatoxine B1"
    if col_ex4.button("Mercure"):
        st.session_state.search_query = "Mercure"

    # Search input + button
    col_input, col_btn = st.columns([4, 1])
    with col_input:
        query = st.text_input(
            "Search",
            value=st.session_state.search_query,
            placeholder="Ex: nitrates in spinach, lead limits, aflatoxin...",
            label_visibility="collapsed"
        )
    with col_btn:
        search_clicked = st.button("Search", use_container_width=True)

    # Trigger search on button click
    if search_clicked and query:
        st.session_state.search_query = query
        with st.spinner("Querying the knowledge graph..."):
            try:
                term = extract_search_term(query)
                st.session_state.search_term_extracted = term
                results = query_graph(driver, term)
                st.session_state.search_results = results

                if results:
                    try:
                        answer = generate_answer(query, results)
                        st.session_state.ai_answer = answer
                    except Exception as ollama_err:
                        st.session_state.ai_answer = ""
                        st.warning(f"AI model unavailable ({ollama_err}) — showing graph results only.")
                else:
                    st.session_state.ai_answer = ""
            except Exception as e:
                st.error(f"Search error: {e}")

    # Display results
    if st.session_state.search_results:
        results = st.session_state.search_results
        st.success(f"✅ {len(results)} rule(s) found")

        df_results = pd.DataFrame(results)
        df_results = df_results.rename(columns={
            "contaminant": "Contaminant",
            "food": "Food Matrix",
            "limit": "Max Limit",
            "unit": "Unit",
            "regulation": "Regulation"
        })
        st.dataframe(df_results, use_container_width=True)

        if st.session_state.ai_answer:
            st.info(f"🤖 {st.session_state.ai_answer}")

    elif st.session_state.search_query and not st.session_state.search_results and search_clicked:
        st.warning("No data found for this query. Try a different term.")

    # Sidebar — under the hood
    with st.sidebar:
        st.header("🔍 Under the hood")
        if st.session_state.search_term_extracted:
            st.write(f"**Extracted term:** `{st.session_state.search_term_extracted}`")
        if st.session_state.search_results:
            st.write("**Raw graph data:**")
            st.json(st.session_state.search_results)

# =========================================================
# TAB 2 — GRAPH EXPLORER
# =========================================================
with tab2:
    nodes, edges = load_graph_data(driver)

    total_nodes = len(nodes)
    contaminants = sum(1 for n in nodes if n.id.startswith("cnt_"))
    food_matrices = sum(1 for n in nodes if n.id.startswith("fmd_"))
    regulations = sum(1 for n in nodes if n.id.startswith("reg_"))
    regulatory_rules = sum(1 for e in edges if e.label != "found in")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Nodes", total_nodes)
    m2.metric("Contaminants", contaminants)
    m3.metric("Food Matrices", food_matrices)
    m4.metric("Regulatory Rules", regulatory_rules)

    config = Config(
        width=900,
        height=600,
        directed=True,
        physics=True,
        hierarchical=False,
        nodeHighlightBehavior=True,
        highlightColor="#FFC107"
    )

    if nodes:
        agraph(nodes=nodes, edges=edges, config=config)
    else:
        st.info("No graph data available. Make sure the database is seeded.")

    # Legend
    leg1, leg2, leg3 = st.columns(3)
    with leg1:
        st.markdown("🔵 **Regulation** — EU regulatory document")
    with leg2:
        st.markdown("🔴 **Contaminant** — Hazardous substance")
    with leg3:
        st.markdown("🟢 **Food Matrix** — Food product category")

# =========================================================
# TAB 3 — RISK DASHBOARD
# =========================================================
with tab3:
    df = load_all_rules(driver)

    total_rules = len(df)
    contaminants_count = df["contaminant"].nunique() if not df.empty else 0
    matrices_count = df["matrix"].nunique() if not df.empty else 0
    regulations_count = df["regulation"].nunique() if not df.empty else 0

    r1, r2, r3, r4 = st.columns(4)
    r1.metric("Total Rules", total_rules)
    r2.metric("Contaminants monitored", contaminants_count)
    r3.metric("Food matrices covered", matrices_count)
    r4.metric("Regulations loaded", regulations_count)

    if df.empty:
        st.info("No data available. Make sure the database is seeded: python src/seed_db.py")
    else:
        col_left, col_right = st.columns(2)

        with col_left:
            # Bar chart — contaminants by number of food matrices
            cnt_by_matrix = (
                df.groupby("contaminant")["matrix"]
                .nunique()
                .reset_index()
                .rename(columns={"matrix": "count"})
                .sort_values("count", ascending=False)
            )
            fig_cnt = px.bar(
                cnt_by_matrix,
                x="contaminant",
                y="count",
                title="Contaminants by number of food matrices covered",
                color_discrete_sequence=["#F44336"],
                labels={"contaminant": "Contaminant", "count": "Food matrices"}
            )
            fig_cnt.update_layout(xaxis_tickangle=-30)
            st.plotly_chart(fig_cnt, use_container_width=True)

            # Table — Top 5 strictest limits in mg/kg
            st.markdown("**Top 5 strictest limits (mg/kg)**")
            df_mgkg = df[df["unit"].str.lower(na=False) == "mg/kg"].copy()
            if not df_mgkg.empty:
                top5 = (
                    df_mgkg.nsmallest(5, "value")[["contaminant", "matrix", "value", "unit", "regulation"]]
                    .rename(columns={
                        "contaminant": "Contaminant",
                        "matrix": "Food Matrix",
                        "value": "Max Limit",
                        "unit": "Unit",
                        "regulation": "Regulation"
                    })
                )
                st.dataframe(top5, use_container_width=True)
            else:
                st.info("No mg/kg limits found.")

        with col_right:
            # Horizontal bar chart — food matrices by number of contaminants (top 10)
            matrix_by_cnt = (
                df.groupby("matrix")["contaminant"]
                .nunique()
                .reset_index()
                .rename(columns={"contaminant": "count"})
                .sort_values("count", ascending=False)
                .head(10)
            )
            fig_mat = px.bar(
                matrix_by_cnt,
                x="count",
                y="matrix",
                orientation="h",
                title="Food matrices by number of contaminants (top 10)",
                color_discrete_sequence=["#4CAF50"],
                labels={"matrix": "Food Matrix", "count": "Contaminants"}
            )
            st.plotly_chart(fig_mat, use_container_width=True)

            # Risk scores
            st.markdown("**Risk score by contaminant** (based on number of matrices affected)")
            risk_scores = (
                df.groupby("contaminant")["matrix"]
                .nunique()
                .reset_index()
                .rename(columns={"matrix": "score"})
                .sort_values("score", ascending=False)
            )
            max_score = int(risk_scores["score"].max()) if not risk_scores.empty else 1
            for _, row in risk_scores.iterrows():
                score = int(row["score"])
                st.markdown(f"**{row['contaminant']}** ({score} matrices)")
                st.progress(score / max_score)