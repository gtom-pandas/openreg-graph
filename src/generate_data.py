# DEPRECATED: This file generated fake/dummy data for early POC testing.
# Use src/seed_db.py instead, which seeds real EU 2023/915 regulatory data.
# Kept for reference only.
import fitz  # PyMuPDF
import os

def generate_test_pdf():
    # 1. Create output directory if it doesn't exist
    folder_path = "data"
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)
        print(f"Directory '{folder_path}' created.")

    # 2. Sample regulatory content (mock regulation)
    contenu_page_1 = """
    RÈGLEMENT (UE) 2023/915 DE LA COMMISSION
    Concernant les limites maximales pour certains contaminants dans les denrées alimentaires.

    Section 1 : Nitrates
    Pour les épinards frais, la limite est fixée à 3500 mg/kg.
    Pour la laitue cultivée sous abri, la limite est de 4000 mg/kg.
    """
    
    contenu_page_2 = """
    Section 2 : Ochratoxine A
    Dans le café torréfié, la teneur ne doit pas dépasser 5,0 µg/kg.
    Pour le jus de raisin, la limite est de 2,0 µg/kg.
    """

    # 3. Generate PDF document with PyMuPDF
    doc = fitz.open()  # Nouveau PDF vide
    
    # Page 1: insert text at coordinates (50, 50)
    page1 = doc.new_page()
    page1.insert_text((50, 50), contenu_page_1, fontsize=12)
    
    # Page 2: insert second section
    page2 = doc.new_page()
    page2.insert_text((50, 50), contenu_page_2, fontsize=12)

    # 4. Save PDF to disk
    output_path = os.path.join(folder_path, "reglement_test.pdf")
    doc.save(output_path)
    print(f"PDF generated successfully: {output_path}")

if __name__ == "__main__":
    generate_test_pdf()