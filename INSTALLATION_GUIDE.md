# 💻 COMPLETE INSTALLATION GUIDE FOR NEW LAPTOP

**Last Updated:** 2025-11-07
**For:** Odisha Revenue Collection Management System
**Designer:** Sushant

---

## 🎯 WHAT THIS GUIDE DOES

This guide will teach you how to install and run the Revenue Collection System on a brand new laptop.

**Two Installation Methods:**
1. **Method A:** Download from GitHub + Install Python (Developers, more control)
2. **Method B:** Download .exe file (Users, simpler, no coding needed)

**Time needed:**
- Method A: 20-30 minutes
- Method B: 5-10 minutes

---

## 📋 TABLE OF CONTENTS

1. [System Requirements](#system-requirements)
2. [Method A: Install from GitHub](#method-a-install-from-github-developers)
3. [Method B: Install .exe File](#method-b-install-exe-file-users)
4. [First Run Setup](#first-run-setup)
5. [Troubleshooting](#troubleshooting)
6. [Uninstallation](#uninstallation)

---

## ✅ SYSTEM REQUIREMENTS

**Minimum Requirements:**
- Windows 10 or Windows 11 (64-bit)
- 4 GB RAM (8 GB recommended)
- 500 MB free disk space
- Internet connection (for initial setup)
- Google Chrome browser (for portal automation)

**What you don't need:**
- ❌ Programming knowledge (for Method B)
- ❌ Expensive computer
- ❌ Server or special hardware

---

## 🔧 METHOD A: INSTALL FROM GITHUB (DEVELOPERS)

**Choose this method if:**
- You want to see or modify the source code
- You want to understand how it works
- You want to contribute or customize

### STEP 1: Install Python

#### 1.1 Download Python

1. Open browser and go to: **https://www.python.org/downloads/**
2. Click the big yellow button: **"Download Python 3.12.x"**
3. Wait for download to complete (about 25 MB)

#### 1.2 Install Python

1. **Find the downloaded file** (usually in `Downloads` folder)
   - File name: `python-3.12.x-amd64.exe`

2. **Double-click to start installation**

3. **⚠️ IMPORTANT: Before clicking anything:**
   - ✅ **CHECK the box:** "Add Python 3.12 to PATH"
   - This is at the BOTTOM of the window
   - **This step is CRITICAL!**

4. **Click:** `Install Now`

5. **Wait for installation** (2-3 minutes)

6. **Click:** `Close`

#### 1.3 Verify Python Installation

1. **Open Command Prompt:**
   - Press `Windows Key + R`
   - Type: `cmd`
   - Press `Enter`

2. **Test Python:**
   ```cmd
   python --version
   ```
   **What this does:** Checks if Python is installed

   **Expected output:**
   ```
   Python 3.12.x
   ```

   **If you see an error:**
   - Close Command Prompt
   - Restart your computer
   - Try `python --version` again
   - If still fails, reinstall Python and CHECK "Add to PATH"

### STEP 2: Install Git

#### 2.1 Download Git

1. Go to: **https://git-scm.com/download/win**
2. Click **"64-bit Git for Windows Setup"**
3. Wait for download (about 50 MB)

#### 2.2 Install Git

1. **Double-click** the downloaded file
2. **Click `Next`** on all screens (accept all defaults)
3. **Click `Finish`**

#### 2.3 Verify Git Installation

```cmd
git --version
```

**Expected output:**
```
git version 2.xx.x.windows.1
```

### STEP 3: Download Project from GitHub

#### 3.1 Create Project Folder

1. **Open Command Prompt**
2. **Create a folder for your projects:**
   ```cmd
   mkdir C:\RevenueSystems
   ```
   **What this does:** Creates a new folder called `RevenueSystems`

3. **Navigate to that folder:**
   ```cmd
   cd C:\RevenueSystems
   ```
   **What this does:** Changes directory to your new folder

#### 3.2 Clone Repository

```cmd
git clone https://github.com/YOUR-USERNAME/odisha-revenue-collection.git
```

**⚠️ REPLACE `YOUR-USERNAME` with the actual GitHub username**

**Example:**
```cmd
git clone https://github.com/sushant-revenue/odisha-revenue-collection.git
```

**What this does:**
- Downloads all project files from GitHub
- Creates a folder called `odisha-revenue-collection`
- Puts all files inside that folder

**Expected output:**
```
Cloning into 'odisha-revenue-collection'...
remote: Enumerating objects: XX, done.
remote: Counting objects: 100% (XX/XX), done.
remote: Compressing objects: 100% (XX/XX), done.
Receiving objects: 100% (XX/XX), X.XX MiB | X.XX MiB/s, done.
Resolving deltas: 100% (XX/XX), done.
```

**⏱️ This takes 1-2 minutes**

#### 3.3 Navigate to Project Folder

```cmd
cd odisha-revenue-collection
```

**What this does:** Enters the downloaded project folder

**Verify files are there:**
```cmd
dir
```

**You should see:**
- main_integrated.py
- requirements.txt
- CLAUDE.md
- (and many other files)

### STEP 4: Install Python Dependencies

#### 4.1 Install Required Packages

```cmd
pip install -r requirements.txt
```

**What this does:**
- Reads `requirements.txt` file
- Downloads and installs all required Python packages
- About 11 packages will be installed

**Expected output:**
```
Collecting customtkinter>=5.2.0
Downloading customtkinter-5.2.0...
Installing collected packages: customtkinter, selenium, pandas, ...
Successfully installed customtkinter-5.2.0 selenium-4.15.0 pandas-2.1.0 ...
```

**⏱️ This takes 3-5 minutes**

**If you see "WARNING: pip is out of date":**
```cmd
python -m pip install --upgrade pip
```

### STEP 5: Run the Application

```cmd
python main_integrated.py
```

**What this does:** Starts the Revenue Collection System

**Expected result:**
- A window appears showing the splash screen animation (3.5 seconds)
- Main application window opens
- You see the Revenue Collection Management System interface

**✅ Installation Complete!**

**Your project is now at:** `C:\RevenueSystems\odisha-revenue-collection`

---

## 📦 METHOD B: INSTALL .EXE FILE (USERS)

**Choose this method if:**
- You just want to use the software
- You don't need to see the code
- You want the simplest installation

### STEP 1: Download the .exe Package

#### Option A: Download from GitHub Releases

1. Go to: `https://github.com/YOUR-USERNAME/odisha-revenue-collection/releases`
2. Click on the latest release (top of the page)
3. Under "Assets", click: **`SKS_Revenue_System_v3.0.zip`**
4. Wait for download (about 100 MB)

#### Option B: Get from USB/CD

1. Copy `SKS_Revenue_System_v3.0.zip` from USB/CD to your computer
2. Paste it on Desktop or `Downloads` folder

### STEP 2: Extract the Package

1. **Locate the downloaded ZIP file**
2. **Right-click on the ZIP file**
3. **Select:** `Extract All...`
4. **Click:** `Extract`

**You will now have a folder:** `SKS_Revenue_System_v3.0`

### STEP 3: Move to Program Files (Optional)

**For cleaner organization:**

1. **Cut** the extracted folder (Ctrl+X)
2. **Navigate to:** `C:\Program Files`
3. **Paste** the folder there (Ctrl+V)
   - If prompted for admin permission, click `Continue`

**Final location:** `C:\Program Files\SKS_Revenue_System_v3.0`

### STEP 4: Create Desktop Shortcut

1. **Open the folder:** `SKS_Revenue_System_v3.0`
2. **Find the file:** `SKS_Deposit.exe`
3. **Right-click** on `SKS_Deposit.exe`
4. **Select:** `Send to` → `Desktop (create shortcut)`

**✅ You now have a shortcut on your desktop!**

### STEP 5: Run the Application

**Method 1: From Desktop**
- Double-click the desktop shortcut

**Method 2: From Folder**
- Navigate to: `C:\Program Files\SKS_Revenue_System_v3.0`
- Double-click: `SKS_Deposit.exe`

**First time running:**
- Windows might show "Windows protected your PC" warning
- Click **"More info"**
- Click **"Run anyway"**
- This is normal for new .exe files

**Expected result:**
- Splash screen animation plays (3.5 seconds)
- Main application window opens

**✅ Installation Complete!**

---

## 🚀 FIRST RUN SETUP

**After installation, follow these steps:**

### STEP 1: Install Chrome (if not installed)

The system uses Chrome for portal automation.

1. Go to: https://www.google.com/chrome/
2. Download and install Chrome
3. No special configuration needed

### STEP 2: Prepare Your Data

**You need:**
1. **Portal Login Credentials** (username + password)
2. **OR** Existing portal download files (.xls)
3. **Optional:** Offline collection data (.xlsx)

### STEP 3: First Test Run

**Try this workflow:**

1. **Launch the application**
2. **Phase 1:** Choose "Upload Existing Portal Files"
3. **Select sample files** (if you have them)
4. **Phase 2:** Select Financial Year and date range
5. **Phase 4:** Click "Village Name Mapping" (try the interface)
6. **Phase 5:** Configure deposits and generate outputs

**Don't worry if it doesn't work perfectly the first time!**
- Read the log messages (they explain what's happening)
- Check the [Troubleshooting](#troubleshooting) section below

### STEP 4: Download Sample Files

**From the application:**
1. Look for the **"Download Template"** button (top section)
2. Click it to get `Revenue_Input_Template.xlsx`
3. Use this template for offline data entry

### STEP 5: Download User Manual

1. Click the **"User Manual"** button (top section)
2. Opens `step by step guide.pdf`
3. Read it for detailed workflow instructions

---

## 🔧 TROUBLESHOOTING

### Problem 1: "Python is not recognized" (Method A)

**Cause:** Python not in PATH

**Solution:**
1. Uninstall Python (Settings → Apps → Python → Uninstall)
2. Download Python again
3. **CHECK "Add Python to PATH" during installation!**
4. Restart computer
5. Try again

---

### Problem 2: "pip is not recognized" (Method A)

**Cause:** pip not installed or not in PATH

**Solution:**
```cmd
python -m pip --version
```

If this works, use `python -m pip` instead of just `pip`:
```cmd
python -m pip install -r requirements.txt
```

---

### Problem 3: Application won't start (Method B)

**Cause:** Missing Windows components

**Solution:**
1. Install Visual C++ Redistributable:
   - Go to: https://aka.ms/vs/17/release/vc_redist.x64.exe
   - Download and run installer
2. Restart computer
3. Try running application again

---

### Problem 4: "MSVCP140.dll is missing" (Method B)

**Cause:** Visual C++ runtime not installed

**Solution:**
- Same as Problem 3 above
- Install VC++ Redistributable

---

### Problem 5: Chrome automation doesn't work

**Cause:** Chrome not installed or outdated

**Solution:**
1. Install/update Chrome: https://www.google.com/chrome/
2. Run Chrome once (to complete setup)
3. Close Chrome
4. Try automation again

---

### Problem 6: Excel files won't open

**Cause:** No Excel or LibreOffice installed

**Solution:**
**Option A:** Install Microsoft Excel (if you have license)
**Option B:** Install LibreOffice (free):
1. Go to: https://www.libreoffice.org/download/
2. Download and install
3. Set as default for .xlsx files

---

### Problem 7: Can't see Odia alphabet in PDFs

**Cause:** Unicode fonts not available

**Solution:**
1. The system tries to auto-detect fonts
2. If it fails, PDFs will use English characters only
3. To fix: Install Noto Sans fonts:
   - Go to: https://fonts.google.com/noto/specimen/Noto+Sans
   - Click "Download family"
   - Extract ZIP
   - Double-click each .ttf file
   - Click "Install"

---

### Problem 8: Files won't download from portal

**Cause:** Timeout too short OR internet slow

**Solution:**
- The system has 90-second timeout (increased from 30)
- If still timing out, check your internet speed
- Try downloading during off-peak hours
- Contact IT department if portal is very slow

---

### Problem 9: "Access Denied" when extracting ZIP (Method B)

**Cause:** No admin permissions

**Solution:**
1. Extract to Desktop instead of Program Files
2. OR right-click ZIP → "Extract All" → choose Desktop
3. Run from Desktop location

---

### Problem 10: Application crashes on startup

**Cause:** Corrupted installation or missing files

**Solution:**
**Method A:**
```cmd
cd C:\RevenueSystems\odisha-revenue-collection
git pull
pip install -r requirements.txt --upgrade
python main_integrated.py
```

**Method B:**
1. Delete the folder completely
2. Re-extract from ZIP file
3. Try again

---

## 🗑️ UNINSTALLATION

### Method A (Python Installation)

#### Remove Project Files
```cmd
rmdir /s "C:\RevenueSystems\odisha-revenue-collection"
```

#### Optional: Uninstall Python
1. Open **Settings**
2. Go to **Apps** → **Installed apps**
3. Find **Python 3.12.x**
4. Click **three dots** → **Uninstall**

### Method B (.exe Installation)

#### Remove Application
1. Navigate to installation folder
   - Usually: `C:\Program Files\SKS_Revenue_System_v3.0`
2. Delete the entire folder
3. Delete desktop shortcut (if created)

#### Remove User Data (Optional)
**Theme settings:**
- Location: `C:\Users\YOUR-NAME\.config\theme_config.json`
- Delete if you want fresh start

---

## 📁 FILE LOCATIONS

**After installation, your files will be at:**

### Method A (Python)
```
C:\RevenueSystems\odisha-revenue-collection\
├── main_integrated.py          (Main application)
├── splash_screen.py            (Startup animation)
├── final_correct_iform.py      (I-Form generator)
├── transaction_extractor.py    (Data processor)
├── sadarsiha_generator.py      (Sadarsiha report)
├── cashbook_generator.py       (Cashbook report)
├── villagewari_generator.py    (Villagewari report)
├── requirements.txt            (Dependencies list)
├── CLAUDE.md                   (Technical docs)
├── README.md                   (Project overview)
├── logo desgin.jpg             (Header logo)
├── animation logo.mp4          (Splash animation)
├── SAMPLE_INPUT_TEMPLATE.xlsx  (Template for users)
└── step by step guide.pdf      (User manual)
```

### Method B (.exe)
```
C:\Program Files\SKS_Revenue_System_v3.0\
├── SKS_Deposit.exe             (Main application - double-click this!)
├── animation logo.mp4          (Splash animation)
├── logo desgin.jpg             (Header logo)
├── SAMPLE_INPUT_TEMPLATE.xlsx  (Template)
├── step by step guide.pdf      (Manual)
└── README.txt                  (Quick start guide)
```

**Your working files** (downloads, outputs) will be saved wherever you choose during operation.

---

## 💡 TIPS FOR BEST EXPERIENCE

1. **Create a dedicated folder** for your work:
   ```
   D:\RevenueWork\
   ├── 2024-25\
   │   ├── Downloads\
   │   ├── Outputs\
   │   └── OfflineData\
   └── 2025-26\
       └── (same structure)
   ```

2. **Regular backups:**
   - Copy your output files to external drive weekly
   - Keep portal downloads for 1 year

3. **Keep software updated:**
   - Method A: Run `git pull` monthly
   - Method B: Check GitHub releases for new versions

4. **Learn keyboard shortcuts:**
   - Ctrl+O: Quick upload
   - Ctrl+Q: Quit application

---

## 🎓 NEXT STEPS

**After successful installation:**

1. ✅ Read **`step by step guide.pdf`** (comprehensive user manual)
2. ✅ Try test run with sample data
3. ✅ Watch the application logs (they explain everything)
4. ✅ Practice village mapping workflow
5. ✅ Generate test outputs
6. ✅ Verify Excel formulas are correct
7. ✅ Contact Sushant if issues persist

---

## 📞 SUPPORT

**If you're stuck:**

1. **Check this guide first** (90% of issues covered here)
2. **Read CLAUDE.md** (technical details)
3. **Check GitHub Issues:** `https://github.com/YOUR-USERNAME/odisha-revenue-collection/issues`
4. **Create new issue:** Describe problem + share screenshot
5. **Email project designer:** (add contact email here)

---

## 🏆 CONGRATULATIONS!

**You've successfully installed the Odisha Revenue Collection Management System!**

**You can now:**
- ✅ Download village data from portal
- ✅ Process offline collections
- ✅ Generate 4 types of reports (I-Form, Sadarsiha, Cashbook, Villagewari)
- ✅ Handle deposit resets correctly
- ✅ Export PDFs with Odia alphabet support
- ✅ Automate your monthly reporting workflow

**Happy reporting! 🚀**

---

**END OF INSTALLATION GUIDE**
