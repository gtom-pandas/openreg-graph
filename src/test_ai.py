import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import ollama
from config import OLLAMA_MODEL

# Sample regulatory text for entity extraction test
texte_loi = "Le Cadmium est strictement limité à 0.05 mg/kg dans le chocolat noir."

print(f"Sending text to LLM: '{texte_loi}'...")

try:
    response = ollama.chat(model=OLLAMA_MODEL, messages=[
      {
        'role': 'system',
        'content': 'Tu es un expert en extraction de données. Tu ne réponds qu\'en JSON strict.',
      },
      {
        'role': 'user',
        'content': f'Extrais les entités (Contaminant, FoodMatrix, Threshold) de ce texte : "{texte_loi}"',
      },
    ])

    print("\nMistral response:")
    print(response['message']['content'])

except Exception as e:
    print(f"\nError: {e}")
    print("Verify Ollama is running.")