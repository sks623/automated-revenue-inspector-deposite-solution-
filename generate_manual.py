import os
import sys
from PIL import Image
from fpdf import FPDF

# Install fpdf if not present
try:
    import fpdf
except ImportError:
    os.system(f"{sys.executable} -m pip install fpdf")
    from fpdf import FPDF

# Configuration
ARTIFACTS_DIR = r"C:\Users\hp\.gemini\antigravity\brain\99acd47b-590a-413c-a32e-2799964504bd"
OUTPUT_DIR = r"d:\coding\project deposite v2.0"
OUTPUT_FILENAME = "step by step guide.pdf"

# Image Mapping
IMAGES = {
    "login": "uploaded_image_0_1764304173497.png",
    "extraction": "uploaded_image_3_1764304173497.png",
    "processing": "uploaded_image_2_1764304173497.png",
    "mapping": "uploaded_image_4_1764304173497.png",
    "deposit": "uploaded_image_1_1764304173497.png"
}

def crop_taskbar(image_path):
    """Crop the bottom 40 pixels (taskbar) from the image"""
    try:
        img = Image.open(image_path)
        width, height = img.size
        # Crop bottom 40 pixels (adjust if needed)
        cropped = img.crop((0, 0, width, height - 40))
        
        # Save to temp path
        temp_path = image_path.replace(".png", "_cropped.png")
        cropped.save(temp_path)
        return temp_path
    except Exception as e:
        print(f"Error cropping {image_path}: {e}")
        return image_path

class PDF(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 15)
        self.cell(0, 10, 'Revenue Collection Management System - User Manual', 0, 1, 'C')
        self.ln(10)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

    def chapter_title(self, title):
        self.set_font('Arial', 'B', 12)
        self.set_fill_color(200, 220, 255)
        self.cell(0, 6, title, 0, 1, 'L', 1)
        self.ln(4)

    def chapter_body(self, body):
        self.set_font('Arial', '', 11)
        self.multi_cell(0, 5, body)
        self.ln()

    def add_image(self, image_path):
        if os.path.exists(image_path):
            # Scale image to fit width
            self.image(image_path, w=190)
            self.ln()
        else:
            self.cell(0, 10, f"[Image missing: {os.path.basename(image_path)}]", 0, 1)

def create_manual():
    pdf = PDF()
    pdf.add_page()
    
    # 1. Introduction
    pdf.chapter_title("1. Introduction")
    pdf.chapter_body(
        "Welcome to the Revenue Collection Management System. This application automates the process of "
        "extracting village data, standardizing names and dates, and generating financial reports "
        "(Cashbook, Sadarsiha, Villagewari) for revenue collection."
    )
    
    # 2. Login & Parameters
    pdf.chapter_title("2. Login & Configuration")
    pdf.chapter_body(
        "1. Select your User Profile from the dropdown.\n"
        "2. The Username and Password will be auto-filled.\n"
        "3. Enter the Captcha manually in the browser window.\n"
        "4. Click Login on the website.\n"
        "5. Set Financial Year, Date Range, and Deposit Mode."
    )
    
    # Crop and add Login Image
    login_img = os.path.join(ARTIFACTS_DIR, IMAGES["login"])
    cropped_login = crop_taskbar(login_img)
    pdf.add_image(cropped_login)
    
    pdf.add_page()
    
    # 3. Extraction
    pdf.chapter_title("3. Extract & Download")
    pdf.chapter_body(
        "1. Click 'Start Extraction' to navigate to the register.\n"
        "2. Click 'Start Download' to fetch Excel files for all villages.\n"
        "3. Monitor progress in the status panel."
    )
    
    # Crop and add Extraction Image
    ext_img = os.path.join(ARTIFACTS_DIR, IMAGES["extraction"])
    cropped_ext = crop_taskbar(ext_img)
    pdf.add_image(cropped_ext)
    
    pdf.add_page()

    # 4. Data Processing
    pdf.chapter_title("4. Data Processing")
    pdf.chapter_body(
        "This phase organizes your data. You can upload offline files or use downloaded data."
    )
    proc_img = os.path.join(ARTIFACTS_DIR, IMAGES["processing"])
    cropped_proc = crop_taskbar(proc_img)
    pdf.add_image(cropped_proc)
    
    pdf.chapter_title("4.1 Village Mapping")
    pdf.chapter_body(
        "Standardize village names:\n"
        "1. Select variations of a village from the left list.\n"
        "2. Enter the standard name.\n"
        "3. Click 'Create Group'.\n"
        "4. Use 'Saved Configurations' to load previous mappings."
    )
    map_img = os.path.join(ARTIFACTS_DIR, IMAGES["mapping"])
    cropped_map = crop_taskbar(map_img)
    pdf.add_image(cropped_map)
    
    pdf.add_page()
    
    # 5. Deposits & Outputs
    pdf.chapter_title("5. Deposits & Outputs")
    pdf.chapter_body(
        "1. Click 'Configure Deposits' to set deposit dates.\n"
        "2. Click 'Generate All Outputs' to create reports.\n"
        "Generated Files: CASHBOOK.xlsx, SADARSIHA.xlsx, VILLAGEWARI.xlsx, I-FORM.xlsx"
    )
    dep_img = os.path.join(ARTIFACTS_DIR, IMAGES["deposit"])
    cropped_dep = crop_taskbar(dep_img)
    pdf.add_image(cropped_dep)
    
    # Save
    output_path = os.path.join(OUTPUT_DIR, OUTPUT_FILENAME)
    pdf.output(output_path, 'F')
    print(f"PDF generated successfully: {output_path}")

if __name__ == "__main__":
    create_manual()
