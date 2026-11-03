"""
Generates sample soil reports (Text and PDF) for testing the soil report parser.
"""

import os
from pypdf import PdfWriter
from pypdf.generic import NameObject, DictionaryObject, ArrayObject, NumberObject, DecodedStreamObject

def create_sample_text_report(output_path, state="Punjab", sample_id="PB-LUD-2026-904"):
    content = f"""
======================================================================
               SOIL HEALTH AND AGRO-TESTING LABORATORY
                   DEPARTMENT OF AGRICULTURE
======================================================================
Report Reference ID : {sample_id}
Farmer Name         : Sardar Harpreet Singh
Region / District   : Ludhiana, {state}
Test Date           : 28-October-2026
Soil Classification : Alluvial Loam (Inceptisols)
======================================================================
                     LABORATORY TEST READINGS
======================================================================
Parameter                   Observed Value      Standard Rating
----------------------------------------------------------------------
Available Nitrogen (N)    : 85.0 kg/ha          Medium
Available Phosphorus (P)  : 52.0 kg/ha          High
Available Potassium (K)   : 42.0 kg/ha          Medium
Soil Reaction (pH)        : 6.45                Slightly Acidic
Organic Carbon (OC)       : 0.82 %              Medium
----------------------------------------------------------------------
                     LOCAL AGRO-CLIMATIC METRICS
----------------------------------------------------------------------
Ambient Temperature       : 24.5 °C
Relative Humidity         : 80.0 %
Annual Rainfall           : 220.0 mm
======================================================================
Remarks: Recommended for cereal and paddy-wheat cropping systems.
Authorized Signatory: Soil Chemist, Ludhiana Ag-Lab
======================================================================
"""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Created text report: {output_path}")

def create_sample_pdf_report(output_path, text_content):
    """
    Creates a simple valid PDF containing text using pypdf.
    """
    writer = PdfWriter()
    # Create a blank page
    page = writer.add_blank_page(width=612, height=792) # Standard Letter size
    
    # We can inject text content stream into the PDF page
    lines = text_content.strip().split("\n")
    stream_lines = ["BT", "/F1 10 Tf", "50 750 Td", "14 TL"]
    for line in lines:
        # Escape parenthesis
        safe_line = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        stream_lines.append(f"({safe_line}) '")
    stream_lines.append("ET")
    
    stream_data = "\n".join(stream_lines).encode("latin1", "replace")
    
    stream_obj = DecodedStreamObject()
    stream_obj.set_data(stream_data)
    page[NameObject("/Contents")] = stream_obj
    
    # Add Font resource
    font_dict = DictionaryObject()
    f1_dict = DictionaryObject()
    f1_dict[NameObject("/Type")] = NameObject("/Font")
    f1_dict[NameObject("/Subtype")] = NameObject("/Type1")
    f1_dict[NameObject("/BaseFont")] = NameObject("/Helvetica")
    font_dict[NameObject("/F1")] = f1_dict
    
    res_dict = DictionaryObject()
    res_dict[NameObject("/Font")] = font_dict
    page[NameObject("/Resources")] = res_dict
    
    with open(output_path, "wb") as f:
        writer.write(f)
    print(f"Created PDF report: {output_path}")

if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    samples_dir = os.path.join(base_dir, "sample_reports")
    os.makedirs(samples_dir, exist_ok=True)
    
    # 1. Punjab Report (Rice/Wheat profile)
    txt1 = os.path.join(samples_dir, "sample_soil_report_punjab.txt")
    pdf1 = os.path.join(samples_dir, "sample_soil_report_punjab.pdf")
    create_sample_text_report(txt1, "Punjab", "PB-LUD-2026-904")
    with open(txt1, "r", encoding="utf-8") as f:
        create_sample_pdf_report(pdf1, f.read())
        
    # 2. Karnataka Report (Coffee/Maize profile)
    txt2 = os.path.join(samples_dir, "sample_soil_report_karnataka.txt")
    pdf2 = os.path.join(samples_dir, "sample_soil_report_karnataka.pdf")
    content_karnataka = """
======================================================================
               SOIL HEALTH AND AGRO-TESTING LABORATORY
                   GOVERNMENT OF KARNATAKA
======================================================================
Report Reference ID : KA-CKM-2026-442
Farmer Name         : Mr. Ramesh Gowda
Region / District   : Chikmagalur, Karnataka
Test Date           : 30-October-2026
Soil Classification : Red Laterite Soil
======================================================================
                     LABORATORY TEST READINGS
======================================================================
Available Nitrogen (N)    : 98.0 kg/ha
Available Phosphorus (P)  : 30.0 kg/ha
Available Potassium (K)   : 32.0 kg/ha
Soil Reaction (pH)        : 6.70
Organic Carbon (OC)       : 1.25 %
----------------------------------------------------------------------
                     LOCAL AGRO-CLIMATIC METRICS
----------------------------------------------------------------------
Ambient Temperature       : 25.0 °C
Relative Humidity         : 60.0 %
Annual Rainfall           : 160.0 mm
======================================================================
Remarks: Plantation and hill agro-climate test.
======================================================================
"""
    with open(txt2, "w", encoding="utf-8") as f:
        f.write(content_karnataka)
    create_sample_pdf_report(pdf2, content_karnataka)
    
    # 3. Anomalous Report for anomaly testing
    txt3 = os.path.join(samples_dir, "sample_report_anomalous.txt")
    content_anom = """
======================================================================
               SOIL TEST REPORT - CORRUPTED READINGS
======================================================================
Report Reference ID : ANOMALY-TEST-009
Available Nitrogen (N)    : 850.0 kg/ha
Available Phosphorus (P)  : 45.0 kg/ha
Available Potassium (K)   : 40.0 kg/ha
Soil Reaction (pH)        : 13.5
Organic Carbon (OC)       : 9.8 %
Ambient Temperature       : 55.0 °C
Relative Humidity         : 80.0 %
Annual Rainfall           : 200.0 mm
======================================================================
"""
    with open(txt3, "w", encoding="utf-8") as f:
        f.write(content_anom)
    print(f"Created anomalous sample: {txt3}")

