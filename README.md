# 🏛️ Odisha Land Revenue Collection Management System

**Automated revenue report generation for Government of Odisha**

## Current Release Notes

- Current distributable build target: `dist 2.0/SKS_Deposit_v2.0.exe`
- Chrome handling: the app uses `webdriver-manager` to set up ChromeDriver automatically in the user's AppData folder on first portal launch.
- Target user machine: Windows 10/11 with Google Chrome installed. Python is not required for the EXE.
- Portal maintenance reference: see `LAND_REVENUE_LOGIN_FLOW_REFERENCE.md`.

[![Version](https://img.shields.io/badge/version-3.0-blue.svg)](https://github.com/YOUR-USERNAME/odisha-revenue-collection/releases)
[![Python](https://img.shields.io/badge/python-3.8+-green.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-orange.svg)](LICENSE)
[![Status](https://img.shields.io/badge/status-production-success.svg)](https://github.com/YOUR-USERNAME/odisha-revenue-collection)

> **Designer:** Sushant | **Last Updated:** 2025-11-07 | **Phase:** 3B Complete

---

## 📋 Overview

The **Odisha Land Revenue Collection Management System** automates the monthly revenue reporting workflow for the Government of Odisha. It downloads village-wise collection data from the government portal, processes offline collections, and generates 4 standardized Excel reports for accounting purposes.

### ✨ Key Features

- 🌐 **Automated Portal Downloads** - Browser automation with Selenium
- 📊 **4 Report Types** - I-Form, Sadarsiha, Cashbook, Villagewari
- 💰 **Deposit Reset Logic** - Accurate running totals with multiple deposit periods
- 🏘️ **Village Name Mapping** - Interactive grouping and correction
- 📅 **Date Standardization** - Handles multiple date formats
- 📄 **PDF Exports** - Village mapping, download logs, deposit dates (Odia alphabet support)
- 🔊 **Audio Alerts** - Completion notifications
- 💤 **Sleep Prevention** - Computer stays awake during long downloads
- 🎨 **3 UI Themes** - Blue Dark, Forest, Professional

---

## 🎬 Quick Demo

**Main Interface:**
```
┌─────────────────────────────────────────────────────────────┐
│  [LOGO]  REVENUE COLLECTION MANAGEMENT SYSTEM BY SKS       │
│          ┌─────────┐ ┌────────────┐ ┌──────────┐           │
│          │ Themes  │ │  Template  │ │  Manual  │           │
│          └─────────┘ └────────────┘ └──────────┘           │
├─────────────────────────────────────────────────────────────┤
│  PHASE 1: DATA SOURCE                                       │
│  [Login to Portal] OR [Upload Existing Files]              │
├─────────────────────────────────────────────────────────────┤
│  PHASE 2: PARAMETERS                                        │
│  Financial Year: [2024-25▼]  From: [01-10-2024]            │
│  To: [31-10-2024]  [Extract Villages]                      │
├─────────────────────────────────────────────────────────────┤
│  PHASE 3: DOWNLOAD                                          │
│  [Select Villages] [Start Download] [Retry Errors]         │
│  Progress: ████████████░░░░ 75% (45/60 villages)          │
├─────────────────────────────────────────────────────────────┤
│  PHASE 4: DATA PROCESSING                                   │
│  [Upload Offline] [Village Mapping] [Date Mapping]         │
├─────────────────────────────────────────────────────────────┤
│  PHASE 5: OUTPUT GENERATION                                 │
│  [Configure Deposits] [Generate Outputs]                   │
└─────────────────────────────────────────────────────────────┘
```

---

## 📦 Installation

### Quick Start (For Users)

**Option A: Download .exe (No Python needed)**
1. Download `SKS_Revenue_System_v3.0.zip` from [Releases](https://github.com/YOUR-USERNAME/odisha-revenue-collection/releases)
2. Extract ZIP file
3. Double-click `SKS_Deposit.exe`

**Option B: Install from Source (For Developers)**
```bash
# Clone repository
git clone https://github.com/YOUR-USERNAME/odisha-revenue-collection.git
cd odisha-revenue-collection

# Install dependencies
pip install -r requirements.txt

# Run application
python main_integrated.py
```

**📚 Detailed Installation:** See [INSTALLATION_GUIDE.md](INSTALLATION_GUIDE.md)

---

## 🚀 Usage

### Basic Workflow

1. **Launch Application**
   ```bash
   python main_integrated.py  # OR double-click .exe
   ```

2. **Phase 1:** Choose data source
   - Login to portal for auto-download
   - OR upload existing .xls files

3. **Phase 2:** Set parameters
   - Financial year: 2024-25
   - Date range: 01-10-2024 to 31-10-2024
   - Extract village list

4. **Phase 3:** Download villages
   - Select villages to download
   - Monitor progress with resume capability
   - Retry failed downloads

5. **Phase 4:** Process data
   - Upload offline collections (optional)
   - Map village names (grouping)
   - Standardize dates

6. **Phase 5:** Generate reports
   - Configure deposit periods
   - Generate 4 Excel reports + PDFs

### Advanced Features

- **Theme Selection:** Choose from 3 color schemes
- **Template Download:** Get blank Excel template for offline data
- **User Manual:** Built-in step-by-step guide
- **Progress Tracking:** Auto-saves progress for resume capability
- **Duplicate Detection:** Cleanup semi-downloaded files

---

## 📊 Output Reports

### 1. I-FORM - Village Revenue Summary
- **Columns:** 18 (Village + 17 revenue categories)
- **Structure:** One row per village + Grand Total + Abstract
- **Formula:** Calculated totals (LR_INTEREST, CESS_INTEREST)

### 2. SADARSIHA - Daily Transaction Register
- **Columns:** 15 (Date + Revenue categories)
- **Structure:** Transaction rows + Daily Total + Previous Total + G.Total
- **Special:** Deposit reset logic (running totals reset after deposit)

### 3. CASHBOOK - Daily Cash Flow
- **Columns:** 9 (Collection + Expense sides)
- **Structure:** 4 rows per date (Opening, Collection, G.Total, Amount in words)
- **Special:** Deposit reset + Amount conversion to Indian English

### 4. VILLAGEWARI - Village-wise Register
- **Columns:** 22 (expanded categories with ARREAR/CURRENT/TOTAL)
- **Structure:** Grouped by Village → Date, with deposit resets per village
- **Special:** Headwise tracking (15 revenue categories)

---

## 🛠️ Technical Stack

| Component | Technology | Version |
|-----------|------------|---------|
| **GUI Framework** | CustomTkinter | 5.2.0 |
| **Browser Automation** | Selenium | 4.15.0 |
| **Data Processing** | Pandas | 2.1.0 |
| **Excel Generation** | openpyxl | 3.1.2 |
| **PDF Generation** | reportlab | 3.6.0 |
| **Date Parsing** | python-dateutil | 2.8.2 |
| **Audio Alerts** | winsound | Built-in |
| **Sleep Prevention** | ctypes (Windows API) | Built-in |

**Total Lines of Code:** 7,192 lines across 8 files

---

## 📁 Project Structure

```
odisha-revenue-collection/
├── 📄 main_integrated.py          (4,369 lines) - Main GUI application
├── 📄 splash_screen.py            (153 lines)   - Startup animation
├── 📄 final_correct_iform.py      (731 lines)   - I-Form generator
├── 📄 transaction_extractor.py    (437 lines)   - Data extraction
├── 📄 sadarsiha_generator.py      (505 lines)   - Sadarsiha generator
├── 📄 cashbook_generator.py       (309 lines)   - Cashbook generator
├── 📄 villagewari_generator.py    (567 lines)   - Villagewari generator
├── 📄 requirements.txt            - Python dependencies
│
├── 📚 CLAUDE.md                   - Technical documentation (3,000 lines)
├── 📚 GITHUB_GUIDE.md             - GitHub upload guide for newbies
├── 📚 INSTALLATION_GUIDE.md       - Installation guide for new laptops
├── 📚 PYINSTALLER_GUIDE.md        - .exe creation guide
│
├── 🎨 logo desgin.jpg             - Header logo
├── 🎬 animation logo.mp4          - Splash screen (3.5s)
├── 📋 SAMPLE_INPUT_TEMPLATE.xlsx  - User template
├── 📖 step by step guide.pdf      - User manual
├── 🔊 welcome 2.wav               - Welcome audio
├── 🔊 villagedownload.wav         - Download complete audio
└── 🔊 output2.wav                 - Outputs complete audio
```

---

## 🐛 Common Issues & Solutions

### Issue: Portal download times out
**Solution:** Timeout increased to 90 seconds. If still failing, check internet speed or retry during off-peak hours.

### Issue: Can't see Odia alphabet in PDFs
**Solution:** System auto-detects Unicode fonts (DejaVu Sans or Segoe UI). If missing, PDFs use English only. Install Noto Sans fonts to fix.

### Issue: Excel formulas showing #REF! errors
**Solution:** Check VILLAGEWARI TOTAL column formula (line 232 in villagewari_generator.py). Should reference TOTAL columns, not ARREAR+CURRENT.

### Issue: Deposit reset not working in SADARSIHA
**Solution:** Ensure conditional update (lines 445-465) only runs if NOT a deposit date. Previous Total should show 0 after deposit.

### Issue: Git push fails with "file too large"
**Solution:** Check .gitignore excludes test outputs. Only template Excel file should be uploaded.

**📚 More Solutions:** See [CLAUDE.md](CLAUDE.md#common-errors--solutions)

---

## 📖 Documentation

| Document | Purpose | Audience |
|----------|---------|----------|
| **[README.md](README.md)** | Project overview | Everyone |
| **[CLAUDE.md](CLAUDE.md)** | Technical deep-dive | Developers |
| **[GITHUB_GUIDE.md](GITHUB_GUIDE.md)** | Upload to GitHub | Beginners |
| **[INSTALLATION_GUIDE.md](INSTALLATION_GUIDE.md)** | Install on new laptop | New users |
| **[PYINSTALLER_GUIDE.md](PYINSTALLER_GUIDE.md)** | Create .exe file | Distributors |
| **step by step guide.pdf** | User workflow | End users |

---

## 🏗️ Development Timeline

| Phase | Date | Features | Status |
|-------|------|----------|--------|
| **Phase 1** | 2025-10-25 | All 4 generators working, basic GUI | ✅ Complete |
| **Phase 2** | 2025-11-01 | Full GUI integration, portal automation, bug fixes | ✅ Complete |
| **Phase 3A** | 2025-11-02 | UI enhancements (splash, logo, themes, village mapping redesign) | ✅ Complete |
| **Phase 3B** | 2025-11-07 | Timeout increases, audio alerts, sleep prevention, duplicate cleanup, PDF exports, VILLAGEWARI deposit fix, Unicode support | ✅ Complete |
| **Phase 4** | Future | Windows .exe distribution, GitHub repository | 🚧 In Progress |

---

## 🤝 Contributing

**Contributions welcome!**

1. Fork the repository
2. Create feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open Pull Request

**Coding Standards:**
- Python 3.8+ compatibility
- 4-space indentation
- Descriptive variable names
- Comments for complex logic
- Update CLAUDE.md for major changes

---

## 📞 Support

- **GitHub Issues:** [Report bugs or request features](https://github.com/YOUR-USERNAME/odisha-revenue-collection/issues)
- **Email:** your.email@example.com
- **Documentation:** Check CLAUDE.md for technical details
- **User Manual:** Read `step by step guide.pdf` for workflow

---

## 📜 License

This project is licensed under the MIT License - see [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **Designer:** Sushant Kumar
- **Organization:** Government of Odisha, Land Revenue Department
- **Purpose:** Automating monthly revenue reporting workflow
- **Technologies:** CustomTkinter, Selenium, Pandas, openpyxl, reportlab
- **Special Thanks:** All team members who tested and provided feedback

---

## 📊 Statistics

- **Total Lines of Code:** 7,192
- **Files:** 8 Python files
- **Dependencies:** 11 packages
- **Documentation:** 3,000+ lines
- **Development Time:** 3 weeks (Oct 25 - Nov 07, 2025)
- **Bug Fixes:** 7 critical issues resolved
- **Features:** 20+ features implemented

---

## 🔮 Roadmap

### Planned Features
- [ ] Multi-language support (Odia interface)
- [ ] Excel template validation before processing
- [ ] Email reports directly from application
- [ ] Cloud backup integration
- [ ] Mobile app companion (view reports on phone)
- [ ] Advanced analytics dashboard
- [ ] Automated report scheduling

### Under Consideration
- Database integration (SQLite)
- Web-based version
- API for third-party integration
- Batch processing for multiple months

---

## 📸 Screenshots

### Main Interface
![Main Interface](screenshots/main_interface.png)

### Village Mapping Dialog
![Village Mapping](screenshots/village_mapping.png)

### Output Reports
![Output Reports](screenshots/outputs.png)

*(Add screenshots to `screenshots/` folder)*

---

## 💼 Use Cases

### Government Departments
- Monthly revenue reporting
- Deposit reconciliation
- Village-wise collection tracking
- Financial year-end closing

### Revenue Collectors
- Daily transaction logging
- Offline collection processing
- Duplicate village name resolution
- Date format standardization

### Auditors
- Report verification
- Formula validation
- Deposit statement tracking
- PDF documentation

---

## ⚡ Performance

- **Portal Download:** 2-5 seconds per village (portal-dependent)
- **Data Processing:** 1,000 transactions in <2 seconds
- **Report Generation:** All 4 reports in <5 seconds
- **Memory Usage:** ~200 MB (GUI + data)
- **Disk Space:** 500 MB (including outputs)

---

## 🔒 Security

- **No data sent to external servers** (except government portal)
- **Credentials not stored** (enter each session)
- **Local file processing only**
- **No internet required** (except portal downloads)
- **No telemetry or tracking**

---

## 🏆 Awards & Recognition

*(To be added)*

---

**Made with ❤️ for Government of Odisha**

**⭐ Star this repository if you found it helpful!**

---

**[Back to Top](#-odisha-land-revenue-collection-management-system)**

**END OF README**
