# Mechanical Drawing Data Extractor

## 1. Project Overview
This tool automates the extraction of structured metadata (Part Name, Material, Finish, Scale, etc.) from mechanical engineering drawings in PDF format. It uses a **Vector Extraction approach** rather than traditional OCR (Image Recognition) to ensure high accuracy on digital PDFs exported from CAD software.

## 2. Approach & Workflow

### The Problem
Engineering drawings contain mixed data: geometry (lines/shapes) and metadata (text).
* **Traditional OCR (Tesseract)** failed because grid lines, geometry, and low resolution confused the text reader.
* **Simple Text Dump** failed because it mixed up fields (e.g., reading "Finish Zinc Apx Mass" as one single string).

### The Solution: "Crop & Surgical Extraction"
We moved to a **coordinate-based vector extraction** method using the `pdfplumber` library.

**The Workflow Steps:**
1.  **Input:** The script accepts a folder (`input_pdfs`) containing PDF drawings.
2.  **Crop Logic:**
    * The script ignores the geometry and vertical sidebar text by physically "cropping" the PDF page in memory.
    * **Target Area:** Bottom 25% height, Right 60% width (Standard Title Block location).
3.  **Surgical Regex (Regular Expressions):**
    * Instead of reading line-by-line, the script hunts for specific "Label -> Value" patterns.
    * **Stop-Words:** It knows to stop reading a value when it hits a new label (e.g., stops reading "Zinc" when it sees "Apx Mass").
4.  **Noise Filtering:**
    * **Name vs. Code:** It distinguishes between the Part Name (`Saddle Plate`) and Project Codes (`0008-0004`) by calculating the density of numbers vs. letters in the string.
5.  **Output:** Generates a clean JSON file (`final_clean_data.json`) ready for database entry.

---

## 3. Known Limitations & "Unknown" Fields

If a field appears as `"Unknown"` in your JSON output, it is due to one of the following reasons:

### A. The "Scanned Image" Limitation
* **Issue:** If the PDF is a **scan** (a photo of a paper drawing) rather than a digital export from CAD, `pdfplumber` will see **zero text**. It cannot select text on an image.
* **Fix:** You must switch back to the **OCR Method (Tesseract)** for these specific files. The current script is optimized for **Vector PDFs** (CAD exports).

### B. Non-Standard Templates
* **Issue:** The script currently hard-codes a crop of the **Bottom-Right** corner.
* **Scenario:** If a vendor sends a drawing where the Title Block is in the **Top-Right** or runs along the **Bottom-Left**, the crop will miss the text entirely.
* **Fix:** The `extract_title_block_text` function in `main.py` needs adjustable coordinates or logic to detect where the text density is highest.

### C. Missing Labels
* **Issue:** The Regex expects labels like "Matl", "Material", or "Finish".
* **Scenario:** If a drawing just says `"MS"` without the label `"Matl:"` next to it, the script won't know that "MS" is the material. It will ignore it to avoid guessing incorrectly.

---

## 4. Setup & Usage

### Prerequisites
* Python 3.x
* pdfplumber library

### Setup
1. Clone this repository or download the script.

2. Install the dependency:
    ```bash
    pip install pdfplumber
    ```
3. Place your PDF drawings in a folder named input_pdfs.

#### Running the Tool
Execute the main script:
```bash
python main.py
```
The script will process each file and generate `final_clean_data.json` in the root directory.