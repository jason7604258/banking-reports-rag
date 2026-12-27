import json

target_year = 2025
found = False

with open("data/processed/phase2_pilot/chunks.jsonl", encoding="utf-8") as file:
    for line in file:
        chunk = json.loads(line)
        
        if chunk["entity_scope"] == "Chase_UK" and chunk["report_year"] == target_year:
            print(chunk["passage_id"], chunk["pdf_page_number"])
            print(chunk["chunk_text"]) 
            found = True

    if not found:
        print(f"No chunks found for Chase_UK in {target_year}.")