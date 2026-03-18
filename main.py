import pdfplumber
import os
import json
import re

FOLDER_PATH = "input_pdfs"
OUTPUT_FILE = "final_clean_data.json"

def clean_value(text):
    if not text: return "Unknown"
    # Remove leading separators like : . - or spaces
    return re.sub(r'^[:\.\-\s]+', '', text).strip()

def extract_title_block_text(page):
    """
    Crops the bottom-right corner to avoid reading vertical sidebar text.
    """
    width = page.width
    height = page.height
    # Crop to the bottom 25% and right 60% of the page
    crop_box = (width * 0.40, height * 0.75, width, height)
    return page.within_bbox(crop_box).extract_text()

def parse_data(text_blob):
    data = {
        "part_name": "Unknown",
        "drawing_number": "Unknown",
        "mass": "Unknown",
        "scale": "Unknown",
        "material": "Unknown",
        "finish": "Unknown",
        "company": "Unknown"
    }

    # Normalize text (remove newlines for easier regex)
    text = text_blob.replace('\n', ' ')

    # --- 1. DRAWING NUMBER ---
    # Looks for 60900... pattern
    drg_match = re.search(r'\b(609[0-9]{5,}[A-Z0-9]*)\b', text)
    if drg_match:
        data['drawing_number'] = drg_match.group(1)

    # --- 2. FINISH (Fixed: Stops at 'Apx' or 'Matl') ---
    # Finds "Finish", grabs text, stops BEFORE it sees Matl, Scale, Apx, or Mass
    fin_match = re.search(r'(?i)Finish\W+(.*?)(?=\s*(?:Matl|Material|Scale|Apx|Mass|Name|Date))', text)
    if fin_match:
        data['finish'] = clean_value(fin_match.group(1))

    # --- 3. MATERIAL (Fixed for 'Matl:MS') ---
    # Finds "Matl" or "Material", grabs text, stops BEFORE Scale, Date, Finish, etc.
    mat_match = re.search(r'(?i)(?:Matl|Material)\W+(.*?)(?=\s*(?:Scale|Date|Finish|Apx|Mass|Name))', text)
    if mat_match:
        data['material'] = clean_value(mat_match.group(1))

    # --- 4. SCALE (Fixed for 1:2.5) ---
    scale_match = re.search(r'(?i)Scale\W+([0-9]+\s*[:/]\s*[0-9.]+(?:\.[0-9]+)?)', text)
    if scale_match:
        data['scale'] = scale_match.group(1).replace(" ", "")

    # --- 5. MASS ---
    mass_match = re.search(r'([0-9.]+\s*kg)', text, re.IGNORECASE)
    if mass_match:
        data['mass'] = mass_match.group(1)

    # --- 6. COMPANY ---
    if "LTD" in text:
        comp_match = re.search(r'([A-Z\s\(\)]+LTD\.?)', text)
        if comp_match:
             # Clean preceding garbage like "Description"
             raw_comp = comp_match.group(1)
             clean_comp = re.sub(r'.*(Description|Model|Details)\s+', '', raw_comp)
             data['company'] = clean_comp.strip()

    # --- 7. PART NAME (Fixed: Ignores 0008-0004) ---
    # Strategy: Split original blob into lines.
    # The name is the line that is NOT a keyword and NOT a numeric code.
    lines = text_blob.split('\n')
    
    garbage = ["scale", "date", "drawn", "checked", "mass", "kg", "ltd", "pvt", "matl", "finish", "rev", "sheet", "projection", "model", "description", "file", "name", "apx"]
    
    candidates = []
    for line in lines:
        t = line.strip()
        if len(t) < 3: continue
        
        # Skip if it contains the drawing number
        if data['drawing_number'] != "Unknown" and data['drawing_number'] in t: continue
        
        # Skip known keywords
        if any(kw in t.lower() for kw in garbage): continue
        
        # --- CRITICAL FIX: Skip numeric codes like "0008-0004" ---
        # If the line is mostly numbers or dashes, it's not the name.
        if re.match(r'^[\d\-]+$', t): continue
        if sum(c.isdigit() for c in t) > len(t) * 0.5: continue # Skip if >50% numbers

        candidates.append(t)

    if candidates:
        data['part_name'] = candidates[0]

    return data

def main():
    if not os.path.exists(FOLDER_PATH):
        print(f"Folder '{FOLDER_PATH}' not found.")
        return

    results = []
    files = [f for f in os.listdir(FOLDER_PATH) if f.lower().endswith(".pdf")]
    print(f"Processing {len(files)} files...")

    for filename in files:
        try:
            with pdfplumber.open(os.path.join(FOLDER_PATH, filename)) as pdf:
                # Crop first to avoid noise
                block_text = extract_title_block_text(pdf.pages[0])
                
                if block_text:
                    structured = parse_data(block_text)
                    structured['filename'] = filename
                    results.append(structured)
                    # Print preview to console so you can see immediately
                    print(f"File: {filename} -> Finish: {structured['finish']} | Name: {structured['part_name']}")
                else:
                    results.append({"filename": filename, "error": "Empty crop"})
        except Exception as e:
            print(f"Error {filename}: {e}")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=4)
    print(f"\nSaved to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()