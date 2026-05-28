import os
import shutil

SOURCE_DIR = r"d:\coding\project deposite v2.0"
DEST_DIR = r"d:\coding\project deposite v2.0\deposit_whatsapp"

# Files to copy (Source Code & Configs)
FILES_TO_COPY = [
    "main_integrated.py",
    "transaction_extractor.py",
    "splash_screen.py",
    "cashbook_generator.py",
    "sadarsiha_generator.py",
    "villagewari_generator.py",
    "final_correct_iform.py",
    "credentials.json",
    "deposit_config.json",
    "village_mappings.json",
    "theme_config.json",
    "requirements.txt",
    "step by step guide.pdf" 
]

def copy_files():
    if not os.path.exists(DEST_DIR):
        os.makedirs(DEST_DIR)
        print(f"Created directory: {DEST_DIR}")

    count = 0
    for filename in FILES_TO_COPY:
        src = os.path.join(SOURCE_DIR, filename)
        dst = os.path.join(DEST_DIR, filename)
        
        if os.path.exists(src):
            try:
                shutil.copy2(src, dst)
                print(f"Copied: {filename}")
                count += 1
            except Exception as e:
                print(f"Error copying {filename}: {e}")
        else:
            print(f"Skipped (not found): {filename}")
            
    print(f"\nSuccessfully copied {count} files to '{DEST_DIR}'")

if __name__ == "__main__":
    copy_files()
