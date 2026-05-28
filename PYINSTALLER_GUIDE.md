# 📦 PYINSTALLER GUIDE - CREATE WINDOWS .EXE

**Last Updated:** 2025-11-07
**For:** Odisha Revenue Collection Management System
**Designer:** Sushant

---

## 🎯 WHAT THIS GUIDE DOES

This guide teaches you how to convert the Python application into a standalone Windows `.exe` file that can run on any computer **without requiring Python installation**.

**What you'll create:**
- Single `.exe` file (or folder with .exe + dependencies)
- Distribution package (ZIP file)
- Ready-to-share application

**Time needed:** 30-45 minutes

---

## 📋 TABLE OF CONTENTS

1. [Prerequisites](#prerequisites)
2. [Install PyInstaller](#install-pyinstaller)
3. [Prepare Application](#prepare-application)
4. [Create .exe File](#create-exe-file)
5. [Test the .exe](#test-the-exe)
6. [Create Distribution Package](#create-distribution-package)
7. [Troubleshooting](#troubleshooting)
8. [Advanced Configuration](#advanced-configuration)

---

## ✅ PREREQUISITES

**Before starting, you need:**
- [x] Python installed (3.8 or higher)
- [x] Project downloaded and working
- [x] All dependencies installed (`pip install -r requirements.txt`)
- [x] Application tested and working correctly
- [x] About 1 GB free disk space (for build files)

**Verify your setup:**
```cmd
cd /d "D:\coding\project deposite"
python main_integrated.py
```

**If application doesn't run, fix it first before creating .exe!**

---

## 🛠️ INSTALL PYINSTALLER

### Step 1: Open Command Prompt

- Press `Windows Key + R`
- Type: `cmd`
- Press `Enter`

### Step 2: Navigate to Project Folder

```cmd
cd /d "D:\coding\project deposite"
```

### Step 3: Install PyInstaller

```cmd
pip install pyinstaller
```

**What this does:** Installs PyInstaller package

**Expected output:**
```
Collecting pyinstaller
Downloading pyinstaller-6.x.x...
Installing collected packages: pyinstaller
Successfully installed pyinstaller-6.x.x
```

**⏱️ Takes 1-2 minutes**

### Step 4: Verify Installation

```cmd
pyinstaller --version
```

**Expected output:**
```
6.x.x
```

---

## 📝 PREPARE APPLICATION

### Step 1: Create Icon File (Optional)

**If you have an icon image:**

1. Convert your logo to `.ico` format
   - Use online tool: https://convertio.co/png-ico/
   - Recommended size: 256x256 pixels
   - Save as: `app_icon.ico`
   - Place in project folder

**If you don't have an icon:**
- Skip this step
- .exe will use default Python icon

### Step 2: Check File Structure

**Make sure you have:**
```
project deposite/
├── main_integrated.py (main file)
├── splash_screen.py
├── final_correct_iform.py
├── transaction_extractor.py
├── sadarsiha_generator.py
├── cashbook_generator.py
├── villagewari_generator.py
├── animation logo.mp4 (REQUIRED)
├── logo desgin.jpg (REQUIRED)
├── SAMPLE_INPUT_TEMPLATE.xlsx (REQUIRED)
├── step by step guide.pdf (REQUIRED)
├── welcome 2.wav (REQUIRED)
├── villagedownload.wav (REQUIRED)
├── output2.wav (REQUIRED)
└── requirements.txt
```

**⚠️ Missing any of these will cause .exe to fail!**

---

## 🚀 CREATE .EXE FILE

### Method 1: Simple One-File Build (Recommended for Distribution)

**This creates a single .exe file with everything bundled inside.**

```cmd
pyinstaller --onefile --windowed --name="SKS_Deposit" ^
  --add-data="animation logo.mp4;." ^
  --add-data="logo desgin.jpg;." ^
  --add-data="SAMPLE_INPUT_TEMPLATE.xlsx;." ^
  --add-data="step by step guide.pdf;." ^
  --add-data="welcome 2.wav;." ^
  --add-data="villagedownload.wav;." ^
  --add-data="output2.wav;." ^
  --hidden-import="PIL._tkinter_finder" ^
  --hidden-import="openpyxl" ^
  --hidden-import="selenium" ^
  --collect-all="customtkinter" ^
  main_integrated.py
```

**Command Explanation:**

| Flag | What It Does |
|------|-------------|
| `--onefile` | Creates single .exe (not a folder) |
| `--windowed` | No console window (GUI only) |
| `--name="SKS_Deposit"` | Names the .exe file |
| `--add-data="file;."` | Includes non-Python files |
| `^` | Line continuation (Windows CMD) |
| `--hidden-import` | Includes modules PyInstaller might miss |
| `--collect-all="customtkinter"` | Includes all CustomTkinter files |
| `main_integrated.py` | Main Python file to convert |

**⏱️ This takes 5-10 minutes**

**Expected output:**
```
INFO: PyInstaller: 6.x.x
INFO: Python: 3.12.x
INFO: Platform: Windows-10-10.0.xxxxx-SP0
INFO: UPX is not available
INFO: Extending PYTHONPATH with paths
INFO: checking Analysis
INFO: Building Analysis because Analysis-00.toc is non existent
INFO: Initializing module dependency graph...
INFO: Caching module graph hooks...
...
INFO: Building EXE from EXE-00.toc
INFO: Building EXE from EXE-00.toc completed successfully.
```

**Output location:**
- ✅ Executable: `dist\SKS_Deposit.exe`
- Build files: `build\` folder (can be deleted)
- Spec file: `SKS_Deposit.spec` (configuration file)

---

### Method 2: Folder Build (Faster startup, larger size)

**This creates a folder with .exe + DLL files.**

```cmd
pyinstaller --windowed --name="SKS_Deposit" ^
  --add-data="animation logo.mp4;." ^
  --add-data="logo desgin.jpg;." ^
  --add-data="SAMPLE_INPUT_TEMPLATE.xlsx;." ^
  --add-data="step by step guide.pdf;." ^
  --add-data="welcome 2.wav;." ^
  --add-data="villagedownload.wav;." ^
  --add-data="output2.wav;." ^
  --hidden-import="PIL._tkinter_finder" ^
  --hidden-import="openpyxl" ^
  --hidden-import="selenium" ^
  --collect-all="customtkinter" ^
  main_integrated.py
```

**Difference:** Removed `--onefile` flag

**Output location:**
- ✅ Folder: `dist\SKS_Deposit\`
- ✅ Executable inside: `dist\SKS_Deposit\SKS_Deposit.exe`
- Many DLL files alongside .exe

**Pros of Method 2:**
- Faster startup time
- Easier to debug
- Antivirus less suspicious

**Cons of Method 2:**
- Larger folder size
- Must share entire folder (not just .exe)

---

## 🧪 TEST THE .EXE

### Step 1: Navigate to dist Folder

```cmd
cd dist
```

### Step 2: Run the .exe

**Method 1 (one-file):**
```cmd
SKS_Deposit.exe
```

**Method 2 (folder):**
```cmd
cd SKS_Deposit
SKS_Deposit.exe
```

### Step 3: Check Functionality

**Test these features:**
- [x] Splash screen animation plays
- [x] Main window opens
- [x] Logo appears in header
- [x] All buttons visible
- [x] Theme picker works
- [x] Template download button works
- [x] User manual download button works
- [x] Can select financial year
- [x] Can enter dates
- [x] Upload file dialog opens

**Don't test portal automation yet - we'll do full test in Step 4**

### Step 4: Full Workflow Test

**On your computer (where Python is installed):**

1. Create test folder: `C:\TestRun`
2. Copy .exe to test folder
3. Run .exe
4. Try complete workflow:
   - Upload sample portal files
   - Map village names
   - Configure deposits
   - Generate outputs
5. Verify all 4 Excel files generate correctly

**If anything fails, see [Troubleshooting](#troubleshooting)**

### Step 5: Test on Different Computer (Optional but Recommended)

**If you have access to another Windows computer:**

1. Copy .exe to USB drive
2. Plug into different computer (no Python needed!)
3. Copy .exe to that computer's Desktop
4. Double-click to run
5. Test basic functionality

**This ensures .exe is truly standalone!**

---

## 📦 CREATE DISTRIBUTION PACKAGE

### Step 1: Create Distribution Folder

```cmd
cd /d "D:\coding\project deposite"
mkdir SKS_Revenue_System_v3.0
```

### Step 2: Copy Required Files

**Method 1 (one-file .exe):**
```cmd
copy dist\SKS_Deposit.exe "SKS_Revenue_System_v3.0\"
copy "animation logo.mp4" "SKS_Revenue_System_v3.0\"
copy "logo desgin.jpg" "SKS_Revenue_System_v3.0\"
copy "SAMPLE_INPUT_TEMPLATE.xlsx" "SKS_Revenue_System_v3.0\"
copy "step by step guide.pdf" "SKS_Revenue_System_v3.0\"
copy "welcome 2.wav" "SKS_Revenue_System_v3.0\"
copy "villagedownload.wav" "SKS_Revenue_System_v3.0\"
copy "output2.wav" "SKS_Revenue_System_v3.0\"
```

**Wait, aren't media files already inside .exe?**
- Yes, BUT the .exe expects them in the same folder when running
- This is how PyInstaller works with `--add-data`

**Method 2 (folder build):**
```cmd
xcopy dist\SKS_Deposit "SKS_Revenue_System_v3.0\" /E /I
copy "SAMPLE_INPUT_TEMPLATE.xlsx" "SKS_Revenue_System_v3.0\"
copy "step by step guide.pdf" "SKS_Revenue_System_v3.0\"
```

### Step 3: Create README.txt

Create a simple text file users will see first:

```cmd
notepad SKS_Revenue_System_v3.0\README.txt
```

**Type this content:**
```
ODISHA REVENUE COLLECTION MANAGEMENT SYSTEM
Version 3.0 - Phase 3B Complete
Designed by: Sushant
Date: 2025-11-07

===========================================
QUICK START GUIDE
===========================================

1. DOUBLE-CLICK: SKS_Deposit.exe

2. First time running:
   - Windows may show security warning
   - Click "More info" → "Run anyway"
   - This is normal for new software

3. For detailed instructions:
   - Open "step by step guide.pdf"

4. For sample template:
   - Click "Download Template" button in application
   - OR use included "SAMPLE_INPUT_TEMPLATE.xlsx"

===========================================
SYSTEM REQUIREMENTS
===========================================

- Windows 10 or 11 (64-bit)
- 4 GB RAM minimum
- 500 MB free disk space
- Google Chrome (for portal automation)
- Internet connection

===========================================
SUPPORT
===========================================

GitHub: https://github.com/YOUR-USERNAME/odisha-revenue-collection
Issues: Report bugs on GitHub Issues page
Email: your.email@example.com

===========================================
FEATURES
===========================================

✓ Automated portal downloads
✓ Offline collection processing
✓ 4 report types (I-Form, Sadarsiha, Cashbook, Villagewari)
✓ Deposit reset logic
✓ Village name mapping
✓ Date standardization
✓ PDF exports with Odia alphabet support
✓ Audio alerts
✓ Sleep prevention during downloads

===========================================
```

**Save and close Notepad**

### Step 4: Create ZIP File

**Option A: Using Windows Explorer**
1. Navigate to `D:\coding\project deposite`
2. Right-click on `SKS_Revenue_System_v3.0` folder
3. Select: `Send to` → `Compressed (zipped) folder`
4. Rename to: `SKS_Revenue_System_v3.0.zip`

**Option B: Using 7-Zip (if installed)**
1. Right-click folder
2. Select: `7-Zip` → `Add to "SKS_Revenue_System_v3.0.zip"`

**Option C: Using Command Line**
```cmd
powershell Compress-Archive -Path "SKS_Revenue_System_v3.0" -DestinationPath "SKS_Revenue_System_v3.0.zip"
```

### Step 5: Test the Distribution Package

1. Copy ZIP to different folder (e.g., Desktop)
2. Extract ZIP
3. Double-click `SKS_Deposit.exe`
4. Verify it works

**✅ Distribution package is ready!**

---

## 🔧 TROUBLESHOOTING

### Error 1: "Failed to execute script main_integrated"

**Cause:** Missing dependency or file

**Solution:**
1. Check if all media files are in the same folder as .exe:
   - animation logo.mp4
   - logo desgin.jpg
   - welcome 2.wav
   - villagedownload.wav
   - output2.wav

2. Try running with console to see error:
   ```cmd
   pyinstaller --onefile --name="SKS_Deposit_Debug" ^
     --add-data="animation logo.mp4;." ^
     (... same flags but remove --windowed ...)
   ```
   Run `dist\SKS_Deposit_Debug.exe` and read error message

---

### Error 2: "FileNotFoundError: [Errno 2] No such file or directory"

**Cause:** .exe can't find media files

**Solution:**
Update code to use PyInstaller's temp folder:

**Edit main_integrated.py (lines ~50-60):**
```python
import sys
import os

# Determine if running as .exe or .py
if getattr(sys, 'frozen', False):
    # Running as .exe
    application_path = sys._MEIPASS
else:
    # Running as .py
    application_path = os.path.dirname(os.path.abspath(__file__))

# Use application_path for media files
video_path = os.path.join(application_path, "animation logo.mp4")
logo_path = os.path.join(application_path, "logo desgin.jpg")
```

**Then rebuild:**
```cmd
pyinstaller SKS_Deposit.spec
```

---

### Error 3: "Module not found: customtkinter"

**Cause:** PyInstaller didn't include CustomTkinter properly

**Solution:**
Add to command:
```cmd
--collect-all="customtkinter" ^
--copy-metadata="customtkinter"
```

---

### Error 4: .exe is too large (over 200 MB)

**Cause:** PyInstaller includes many unused modules

**Solution:**
1. **Use UPX compression:**
   - Download UPX: https://upx.github.io/
   - Extract to `C:\UPX`
   - Add to PATH
   - Rebuild with: `--upx-dir=C:\UPX`

2. **Exclude unused modules:**
   ```cmd
   --exclude-module=matplotlib ^
   --exclude-module=scipy ^
   --exclude-module=numpy
   ```

---

### Error 5: Antivirus blocks .exe

**Cause:** New .exe files trigger false positives

**Solution:**
1. **Code signing (professional solution):**
   - Purchase code signing certificate ($50-300/year)
   - Sign .exe with certificate
   - Windows will trust it

2. **Upload to VirusTotal:**
   - Go to: https://www.virustotal.com
   - Upload .exe
   - Share VirusTotal link with users (proves it's safe)

3. **Instruct users:**
   - Add to Windows Defender exclusions
   - Right-click .exe → Properties → Unblock

---

### Error 6: Splash video doesn't play

**Cause:** OpenCV not properly included

**Solution:**
```cmd
--hidden-import=cv2 ^
--collect-all=cv2
```

---

### Error 7: "DLL load failed"

**Cause:** Missing Visual C++ runtime

**Solution:**
- Users must install VC++ Redistributable
- Download: https://aka.ms/vs/17/release/vc_redist.x64.exe
- Include this link in your README.txt

---

## ⚙️ ADVANCED CONFIGURATION

### Using .spec File (For Repeated Builds)

**After first build, PyInstaller creates `SKS_Deposit.spec` file.**

**Edit this file for future builds:**

```python
# SKS_Deposit.spec
a = Analysis(
    ['main_integrated.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('animation logo.mp4', '.'),
        ('logo desgin.jpg', '.'),
        ('SAMPLE_INPUT_TEMPLATE.xlsx', '.'),
        ('step by step guide.pdf', '.'),
        ('welcome 2.wav', '.'),
        ('villagedownload.wav', '.'),
        ('output2.wav', '.'),
    ],
    hiddenimports=[
        'PIL._tkinter_finder',
        'openpyxl',
        'selenium',
        'cv2',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib',
        'scipy',
        'numpy',  # If you don't use these
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='SKS_Deposit',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,  # Enable UPX compression
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # Set to True for debugging
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='app_icon.ico',  # If you have icon
)
```

**To rebuild using .spec file:**
```cmd
pyinstaller SKS_Deposit.spec
```

**This is MUCH faster than running full command again!**

---

### Adding Application Icon

**1. Create/obtain .ico file:**
- Size: 256x256 pixels
- Format: .ico
- Name: `app_icon.ico`
- Place in project folder

**2. Add to command:**
```cmd
pyinstaller --onefile --windowed --name="SKS_Deposit" ^
  --icon="app_icon.ico" ^
  (... rest of flags ...)
```

---

### Creating Console Debug Version

**For troubleshooting, create a version that shows console:**

```cmd
pyinstaller --onefile --name="SKS_Deposit_Debug" ^
  (... same flags but remove --windowed ...)
```

**Console will show:**
- Print statements
- Error messages
- Exception tracebacks

**Useful for debugging on user's computer!**

---

## 📊 BUILD COMPARISON

| Feature | One-File | Folder | Python Script |
|---------|----------|--------|---------------|
| **Distribution** | Single .exe | Folder with many files | Many .py files |
| **Size** | ~150 MB | ~200 MB | 2 MB |
| **Startup Speed** | Slower (extracts first) | Faster | Fastest |
| **Ease of Sharing** | Easy (one file) | Medium (zip folder) | Requires Python |
| **Debugging** | Hard | Medium | Easy |
| **Antivirus** | More suspicious | Less suspicious | Least suspicious |
| **User Requirements** | None | None | Python + packages |

**Recommendation:** Use One-File for end users, Folder for internal testing

---

## 🎯 DISTRIBUTION CHECKLIST

Before sharing .exe with users:

- [ ] Tested on your computer
- [ ] Tested on different computer (no Python)
- [ ] All 4 reports generate correctly
- [ ] Portal automation works
- [ ] Audio alerts work
- [ ] Splash animation plays
- [ ] Theme picker works
- [ ] Village mapping works
- [ ] Deposit configuration works
- [ ] PDFs export with Odia alphabet
- [ ] README.txt created
- [ ] User manual included
- [ ] Sample template included
- [ ] ZIP file created
- [ ] ZIP file tested (extract and run)
- [ ] File size reasonable (<250 MB)
- [ ] Uploaded to VirusTotal (for legitimacy proof)

---

## 🏆 SUCCESS!

**You've successfully created a Windows .exe!**

**What you've accomplished:**
- ✅ Converted Python app to standalone .exe
- ✅ Bundled all dependencies
- ✅ Created distribution package
- ✅ Made application portable (no Python needed)
- ✅ Ready to share with non-technical users

**Your .exe location:**
```
D:\coding\project deposite\dist\SKS_Deposit.exe
```

**Distribution package:**
```
D:\coding\project deposite\SKS_Revenue_System_v3.0.zip
```

**File sizes (approximate):**
- .exe: 120-150 MB (one-file)
- ZIP: 100-120 MB (compressed)

**Next steps:**
1. Upload ZIP to GitHub Releases
2. Share with users
3. Collect feedback
4. Fix bugs
5. Release updates

**Happy distributing! 🚀**

---

**END OF PYINSTALLER GUIDE**
