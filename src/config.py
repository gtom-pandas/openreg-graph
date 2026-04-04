"""
config.py — Centralized configuration for OpenReg Graph.
Reads from .env file. Copy .env.example to .env to get started.
"""
import os
from dotenv import load_dotenv

load_dotenv()

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password123")
NEO4J_AUTH = (NEO4J_USER, NEO4J_PASSWORD)

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral")
