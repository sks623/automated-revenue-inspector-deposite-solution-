# FILEMAP - SKS Deposit Revenue System

Last updated: 28-05-2026

## Core Application Files

| File | Purpose |
| --- | --- |
| `main_integrated.py` | Main CustomTkinter GUI, Selenium portal flow, download workflow, processing workflow, and output generation coordinator. |
| `analytics_logger.py` | Optional analytics helper, disabled by default so the app runs without Google Sheets setup. |
| `splash_screen.py` | Startup video splash screen. |
| `backend_logic.py` | Legacy/helper backend logic. Not authoritative for the current portal login/download flow. |

## Report And Data Processing Modules

| File | Purpose |
| --- | --- |
| `transaction_extractor.py` | Extracts portal/offline transaction rows into the common transaction schema. |
| `final_correct_iform.py` | Generates the I-Form Excel report. |
| `sadarsiha_generator.py` | Generates the Sadarsiha daily register Excel report. |
| `cashbook_generator.py` | Generates the Cashbook Excel report. |
| `villagewari_generator.py` | Generates the Villagewari Excel report. |

## Packaging And Runtime Files

| File | Purpose |
| --- | --- |
| `requirements.txt` | Python dependencies for source run and EXE build. |
| `SKS_Deposit.spec` | PyInstaller one-file build configuration. |
| `BUILD_EXE.bat` | Windows build script that creates `dist 2.0/SKS_Deposit_v2.0.exe`. |
| `sks_deposite.ico` | Application icon used by the Windows EXE. |

## Bundled Assets

| File | Purpose |
| --- | --- |
| `animation logo.mp4` | Startup splash video. |
| `logo desgin.jpg` | Header logo image. |
| `welcome 2.wav` | Startup audio alert. |
| `villagedownload.wav` | Village download audio alert. |
| `output2.wav` | Output generation audio alert. |
| `SAMPLE_INPUT_TEMPLATE.xlsx` | User-downloadable offline input template. |
| `step by step guide.pdf` | User manual. |

## Reference Documentation

| File | Purpose |
| --- | --- |
| `README.md` | Public overview and run instructions. |
| `AGENTS.md` | Project guidance for coding agents. |
| `CLAUDE.md` | Historical project notes and implementation details. |
| `LAND_REVENUE_LOGIN_FLOW_REFERENCE.md` | Current portal login, Register-VIII, and RIC detection reference. |
| `FILEMAP.md` | This file. |

## Files That Must Not Be Pushed

Do not commit credentials, API keys, service account files, generated download folders, built EXE/ZIP files, or user output reports. The `.gitignore` is configured to block those, but GitHub staging should still be whitelist-only.
