"""
REVENUE COLLECTION MANAGEMENT SYSTEM
DESIGNED BY SUSHANT

Main application entry point
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
import threading
import time
from datetime import datetime
import os
import sys
from pathlib import Path
import pandas as pd
from dateutil import parser as date_parser
from num2words import num2words
import json
import base64
import io
import re
import urllib.error
import urllib.request
from datetime import timedelta
from PIL import Image
import shutil
import ctypes  # For sleep prevention
import winsound  # For audio alerts (Windows built-in)

# PDF generation imports
try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.units import inch
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

from backend_logic import RevenueBackend
import analytics_logger
import shutil

# GLOBAL PATH SETUP
APP_DATA_DIR = analytics_logger.get_app_data_path()
DOCUMENTS_DIR = os.path.join(os.path.expanduser("~"), "Documents", "SKS_Revenue_Downloads")
if not os.path.exists(DOCUMENTS_DIR):
    os.makedirs(DOCUMENTS_DIR)

# Register Unicode fonts for PDF generation (supports Odia alphabet)
UNICODE_FONT_REGULAR = 'Helvetica'  # Default fallback
UNICODE_FONT_BOLD = 'Helvetica-Bold'  # Default fallback

if REPORTLAB_AVAILABLE:
    try:
        # Try to use DejaVu Sans (available on most Windows systems via matplotlib)
        import matplotlib.font_manager as fm
        dejavu_path = None
        for font in fm.findSystemFonts():
            if 'DejaVuSans.ttf' in font:
                dejavu_path = font
                break

        if dejavu_path:
            # Register DejaVu Sans fonts
            pdfmetrics.registerFont(TTFont('UnicodeFont', dejavu_path.replace('DejaVuSans.ttf', 'DejaVuSans.ttf')))
            pdfmetrics.registerFont(TTFont('UnicodeFontBold', dejavu_path.replace('DejaVuSans.ttf', 'DejaVuSans-Bold.ttf')))
            UNICODE_FONT_REGULAR = 'UnicodeFont'
            UNICODE_FONT_BOLD = 'UnicodeFontBold'
        else:
            # Try Windows system fonts
            windows_font_path = r'C:\Windows\Fonts\seguisb.ttf'  # Segoe UI Bold (has Indic support)
            if os.path.exists(windows_font_path):
                pdfmetrics.registerFont(TTFont('UnicodeFont', r'C:\Windows\Fonts\segoeui.ttf'))
                pdfmetrics.registerFont(TTFont('UnicodeFontBold', windows_font_path))
                UNICODE_FONT_REGULAR = 'UnicodeFont'
                UNICODE_FONT_BOLD = 'UnicodeFontBold'
    except Exception as e:
        # Fallback to Helvetica (Latin characters only)
        pass

# ==================== UTILITY FUNCTIONS ====================

def prevent_sleep(enable=True):
    """
    Prevent Windows from going to sleep during long operations.

    Args:
        enable (bool): True to prevent sleep, False to allow normal sleep behavior

    Note: Windows-only. Silently fails on other operating systems.
    """
    try:
        ES_CONTINUOUS = 0x80000000
        ES_SYSTEM_REQUIRED = 0x00000001

        if enable:
            # Prevent system from sleeping
            ctypes.windll.kernel32.SetThreadExecutionState(
                ES_CONTINUOUS | ES_SYSTEM_REQUIRED
            )
        else:
            # Allow normal sleep behavior
            ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)
    except Exception:
        # Not Windows or API call failed - continue silently
        pass


def play_audio(audio_file):
    """
    Play audio file (MP3 or WAV) with fallback to system beep.

    Args:
        audio_file (str): Path to audio file relative to project root

    Note: If file not found or playback fails, plays system beep instead.
    """
    try:
        audio_path = resource_path(audio_file)

        if audio_path.exists():
            # Try to play the audio file
            if audio_file.endswith('.wav'):
                # WAV files can be played directly with winsound
                winsound.PlaySound(str(audio_path), winsound.SND_FILENAME | winsound.SND_ASYNC)
            elif audio_file.endswith('.mp3'):
                # For MP3, try using pygame if available
                try:
                    import pygame
                    pygame.mixer.init()
                    pygame.mixer.music.load(str(audio_path))
                    pygame.mixer.music.play()
                except ImportError:
                    # pygame not installed, fall back to system beep
                    winsound.MessageBeep(winsound.MB_ICONASTERISK)
            else:
                # Unknown format, use system beep
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
        else:
            # File not found, use system beep
            winsound.MessageBeep(winsound.MB_ICONASTERISK)
    except Exception:
        # Any error - silently fall back to system beep
        try:
            winsound.MessageBeep(winsound.MB_ICONASTERISK)
        except:
            pass  # Even system beep failed, continue silently

# ==================== END UTILITY FUNCTIONS ====================

def resource_path(relative_path):
    """Resolve bundled assets in both source and PyInstaller one-file mode."""
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base_path / relative_path


def build_chrome_service(status_callback=None):
    """Create a ChromeDriver service using a user-writable AppData cache."""
    chrome_paths = [
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
        Path(os.environ.get("LOCALAPPDATA", "")) / "Google" / "Chrome" / "Application" / "chrome.exe",
    ]
    chrome_found = any(path.exists() for path in chrome_paths) or bool(shutil.which("chrome"))
    if not chrome_found:
        raise RuntimeError(
            "Google Chrome was not found. Please install Google Chrome, then restart this app."
        )

    try:
        from webdriver_manager.chrome import ChromeDriverManager
        from webdriver_manager.core.driver_cache import DriverCacheManager

        driver_cache = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "SKS_Revenue_System" / "chromedriver"
        driver_cache.mkdir(parents=True, exist_ok=True)
        if status_callback:
            status_callback("Setting up Chrome driver...")

        cache_manager = DriverCacheManager(root_dir=str(driver_cache))
        driver_path = ChromeDriverManager(cache_manager=cache_manager).install()
        service = Service(driver_path)
        service.log_path = "NUL" if os.name == "nt" else "/dev/null"
        return service
    except Exception as exc:
        raise RuntimeError(
            "Could not set up ChromeDriver automatically. Please check internet connection "
            "on first run and try again."
        ) from exc

# ==================== DUPLICATE FILE DETECTION ====================

def detect_file_issues(working_folder, selected_villages):
    """
    Detect duplicate and orphaned files in the working folder.
    Returns categorized dictionaries of files.

    Categories:
    - orphaned: Generic download names (100% safe to delete)
    - chrome_duplicates: Files with (1), (2) suffixes
    - unexpected: Files not matching any selected village
    """
    from pathlib import Path

    orphaned = []  # Generic filenames
    chrome_duplicates = []  # filename(1).xls, filename(2).xls
    unexpected = []  # Unknown village names

    if not working_folder or not Path(working_folder).exists():
        return orphaned, chrome_duplicates, unexpected

    # Get all .xls files
    all_files = list(Path(working_folder).glob("*.xls"))

    # Build set of expected village names (lowercase for comparison)
    expected_names = set()
    if selected_villages:
        for v in selected_villages:
            # Add both the display name and value
            expected_names.add(v['name'].lower().strip())
            expected_names.add(v['value'].lower().strip())

    # Generic download patterns (always safe to delete)
    orphaned_patterns = [
        'downloading',
        'village-data',
        'report',
        'temp',
        'download'
    ]

    for file in all_files:
        filename = file.name
        filename_lower = filename.lower()
        stem = file.stem  # Name without extension
        stem_lower = stem.lower()

        # Check for orphaned files (generic names)
        is_orphaned = any(pattern in filename_lower for pattern in orphaned_patterns)
        if is_orphaned:
            orphaned.append(file)
            continue

        # Check for Chrome duplicate pattern: filename(1), filename(2), etc.
        import re
        if re.search(r'\(\d+\)$', stem):
            # This is a Chrome duplicate
            base_name = re.sub(r'\(\d+\)$', '', stem)
            base_file = file.parent / f"{base_name}.xls"

            # Only flag as duplicate if the base file exists
            if base_file.exists():
                chrome_duplicates.append(file)
                continue

        # Check if file matches any expected village
        matches_expected = False
        for expected in expected_names:
            # Fuzzy match: check if either contains the other
            if expected in stem_lower or stem_lower in expected:
                matches_expected = True
                break

        if not matches_expected:
            unexpected.append(file)

    return orphaned, chrome_duplicates, unexpected

# ==================== END DUPLICATE DETECTION ====================

# Theme Colors (can be changed by theme picker)
DEEP_BASE = "#1C2B4B"
ACCENT_DARK = "#0E1B33"
HIGHLIGHT = "#4A90E2"
SUCCESS_GREEN = "#00ff00"
WARNING_YELLOW = "#ffaa00"
ERROR_RED = "#ff0000"

# Theme Definitions
THEMES = {
    "Blue Dark": {
        "DEEP_BASE": "#1C2B4B",
        "ACCENT_DARK": "#0E1B33",
        "HIGHLIGHT": "#4A90E2",
        "SUCCESS_GREEN": "#00ff00",
        "WARNING_YELLOW": "#ffaa00",
        "ERROR_RED": "#ff0000"
    },
    "Forest": {
        "DEEP_BASE": "#2E2E2E",
        "ACCENT_DARK": "#1B1B1B",
        "HIGHLIGHT": "#4CAF50",
        "SUCCESS_GREEN": "#00ff00",
        "WARNING_YELLOW": "#ffaa00",
        "ERROR_RED": "#ff4444"
    },
    "Professional": {
        "DEEP_BASE": "#EAECEE",
        "ACCENT_DARK": "#FFFFFF",
        "HIGHLIGHT": "#154360",
        "SUCCESS_GREEN": "#2ECC71",
        "WARNING_YELLOW": "#F39C12",
        "ERROR_RED": "#E74C3C"
    }
}

DISTRICT_OPTIONS = [
    "Angul", "Balangir", "Balasore", "Bargarh", "Bhadrak", "Boud",
    "Cuttack", "Deogarh", "Dhenkanal", "Gajapati", "Ganjam",
    "Jagatsinghpur", "Jajpur", "Jharsuguda", "Kalahandi", "Kandhamal",
    "Kendrapara", "Keonjhar", "Khurda", "Koraput", "Malkangiri",
    "Mayurbhanja", "Nabarangpur", "Nayagarh", "Nuapada", "Puri",
    "Rayagada", "Sambalpur", "Sonepur", "Sundergarh"
]

DEFAULT_GEMINI_MODEL = "gemini-3.1-flash-lite-preview"
FALLBACK_GEMINI_MODEL = "gemini-2.5-flash-lite"

PORTAL_SELECTORS = {
    "login_district_radio": [
        (By.ID, "ctl00_ContentPlaceHolder1_RadioButtonList1_1"),
        (By.CSS_SELECTOR, "input[name='ctl00$ContentPlaceHolder1$RadioButtonList1'][value='1']"),
        (By.XPATH, "//label[@for='ctl00_ContentPlaceHolder1_RadioButtonList1_1']"),
        (By.XPATH, "//input[contains(@name, 'RadioButtonList1') and (@value='1' or contains(@id, 'RadioButtonList1_1'))]")
    ],
    "login_district": [
        (By.NAME, "ctl00$ContentPlaceHolder1$drpdist"),
        (By.ID, "ctl00_ContentPlaceHolder1_drpdist"),
        (By.CSS_SELECTOR, "select[name='ctl00$ContentPlaceHolder1$drpdist']"),
        (By.CSS_SELECTOR, "select[id*='drpdist']"),
        (By.XPATH, "//select[contains(@id, 'drpdist') or contains(@name, 'drpdist')]")
    ],
    "login_user": [
        (By.NAME, "ctl00$ContentPlaceHolder1$txtUserId"),
        (By.ID, "ctl00_ContentPlaceHolder1_txtUserId"),
        (By.CSS_SELECTOR, "input[name='ctl00$ContentPlaceHolder1$txtUserId']"),
        (By.CSS_SELECTOR, "input[id*='txtUserId']"),
        (By.XPATH, "//input[contains(@id, 'txtUserId')]")
    ],
    "login_password": [
        (By.NAME, "ctl00$ContentPlaceHolder1$txtPassword"),
        (By.ID, "ctl00_ContentPlaceHolder1_txtPassword"),
        (By.CSS_SELECTOR, "input[name='ctl00$ContentPlaceHolder1$txtPassword']"),
        (By.CSS_SELECTOR, "input[id*='txtPassword']"),
        (By.XPATH, "//input[contains(@id, 'txtPassword')]"),
        (By.XPATH, "//input[@type='password']")
    ],
    "login_captcha_input": [
        (By.NAME, "ctl00$ContentPlaceHolder1$txtCaptcha"),
        (By.ID, "ctl00_ContentPlaceHolder1_txtCaptcha"),
        (By.CSS_SELECTOR, "input[name='ctl00$ContentPlaceHolder1$txtCaptcha']"),
        (By.CSS_SELECTOR, "input[id*='txtCaptcha']"),
        (By.XPATH, "//input[contains(@id, 'txtCaptcha')]")
    ],
    "login_captcha_image": [
        (By.CSS_SELECTOR, "img[id*='captcha']"),
        (By.CSS_SELECTOR, "img[src*='Captcha']"),
        (By.CSS_SELECTOR, "img[src*='captcha']"),
        (By.XPATH, "//img[contains(@id, 'captcha') or contains(@src, 'Captcha') or contains(@src, 'captcha')]")
    ],
    "login_button": [
        (By.NAME, "ctl00$ContentPlaceHolder1$btnlogin"),
        (By.ID, "ctl00_ContentPlaceHolder1_btnlogin"),
        (By.CSS_SELECTOR, "input[name='ctl00$ContentPlaceHolder1$btnlogin']"),
        (By.CSS_SELECTOR, "input[id*='btnlogin'], input[id*='btnLogin']"),
        (By.CSS_SELECTOR, "button[id*='btnlogin'], button[id*='btnLogin']"),
        (By.XPATH, "//input[(contains(@value, 'Login') or contains(@value, 'LOGIN')) and (@type='submit' or @type='button')]"),
        (By.XPATH, "//button[contains(normalize-space(.), 'Login') or contains(normalize-space(.), 'LOGIN')]")
    ],
    "ric_name": [
        (By.CSS_SELECTOR, "#ctl00_lblRic"),
        (By.XPATH, "//*[@id='ctl00_lblRic']")
    ],
    "view_register_menu": [
        (By.XPATH, "//a[contains(@onclick, \"toggleMenu('viewMenu')\")]"),
        (By.XPATH, "//a[contains(normalize-space(.), 'View Registers')]"),
        (By.XPATH, "//a[contains(normalize-space(.), 'View Register')]")
    ],
    "view_register_submenu": [
        (By.ID, "viewMenu"),
        (By.CSS_SELECTOR, "#viewMenu")
    ],
    "register_viii_link": [
        (By.XPATH, "//*[@id='viewMenu']//a[contains(@href, 'VillageWarSiha_Report.aspx')]"),
        (By.CSS_SELECTOR, "#viewMenu a[href*='VillageWarSiha_Report.aspx']"),
        (By.CSS_SELECTOR, "a[href*='VillageWarSiha_Report.aspx']"),
        (By.XPATH, "//a[contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'village war siha')]"),
        (By.XPATH, "//a[contains(normalize-space(.), 'Register-VIII') or contains(normalize-space(.), 'Register VIII')]")
    ],
    "financial_year": [
        (By.ID, "ctl00_ContentPlaceHolder1_ddlFinalYr"),
        (By.CSS_SELECTOR, "select[id*='ddlFinalYr']"),
        (By.XPATH, "//select[contains(@id, 'ddlFinalYr')]")
    ],
    "village_dropdown": [
        (By.ID, "ctl00_ContentPlaceHolder1_ddlvillage"),
        (By.CSS_SELECTOR, "select[id*='ddlvillage']"),
        (By.XPATH, "//select[contains(@id, 'ddlvillage')]")
    ],
    "from_date": [
        (By.ID, "ctl00_ContentPlaceHolder1_txtfromDate"),
        (By.CSS_SELECTOR, "input[id*='txtfromDate']"),
        (By.XPATH, "//input[contains(@id, 'txtfromDate')]")
    ],
    "to_date": [
        (By.ID, "ctl00_ContentPlaceHolder1_txtTodate"),
        (By.CSS_SELECTOR, "input[id*='txtTodate']"),
        (By.XPATH, "//input[contains(@id, 'txtTodate')]")
    ],
    "offline_radio": [
        (By.ID, "ctl00_ContentPlaceHolder1_RadioButtonList1_1"),
        (By.CSS_SELECTOR, "input[id*='RadioButtonList1_1']"),
        (By.XPATH, "//input[contains(@id, 'RadioButtonList1_1')]"),
        (By.XPATH, "//label[@for='ctl00_ContentPlaceHolder1_RadioButtonList1_1']"),
        (By.XPATH, "//*[@id='ctl00_ContentPlaceHolder1_RadioButtonList1']//label[contains(normalize-space(.), 'Offline')]")
    ],
    "view_report_button": [
        (By.ID, "ctl00_ContentPlaceHolder1_btnview"),
        (By.CSS_SELECTOR, "input[id*='btnview']"),
        (By.XPATH, "//input[contains(@id, 'btnview')]"),
        (By.XPATH, "//button[contains(normalize-space(.), 'View')]")
    ],
    "excel_button": [
        (By.ID, "ctl00_ContentPlaceHolder1_imgBtnExcel"),
        (By.CSS_SELECTOR, "input[id*='imgBtnExcel']"),
        (By.XPATH, "//input[contains(@id, 'imgBtnExcel')]")
    ],
    "no_records": [
        (By.XPATH, "//*[contains(text(), 'NO RECORDS') or contains(text(), 'No Records') or contains(text(), 'no records')]")
    ],
    "data_table": [
        (By.XPATH, "//table[contains(@class, 'table') or .//th]")
    ]
}

ctk.set_appearance_mode("dark")

class VillageStatus:
    """Track download status for each village"""
    def __init__(self, name, value):
        self.name = name
        self.value = value
        self.status = "PENDING"  # PENDING, DOWNLOADING, SUCCESS, NO_RECORDS, ERROR
        self.records = 0
        self.file_path = None
        self.error_msg = None
        self.timestamp = None

class RevenueCollectionApp:
    def __init__(self):
        # Load and apply saved theme BEFORE creating GUI
        self.apply_saved_theme()

        self.root = ctk.CTk()
        self.root.title("SKS Deposit - Revenue Collection Management System")
        self.root.geometry("1400x900")
        self.root.configure(fg_color=DEEP_BASE)

        # Initialize Telemetry
        self.analytics = analytics_logger.AnalyticsLogger()
        threading.Thread(target=self.analytics.log_installation, daemon=True).start()

        # Initialize Backend
        self.backend = RevenueBackend(log_callback=self.add_log)

        self.driver = None
        
        # Initialize Telemetry
        try:
            self.analytics = analytics_logger.AnalyticsLogger()
            threading.Thread(target=self.analytics.log_installation, daemon=True).start()
        except Exception as e:
            print(f"Telemetry init failed: {e}")
            
        self.villages = []
        self.village_statuses = {}
        self.financial_year = None
        self.from_date = None
        self.to_date = None
        self.working_folder = None  # Session folder (downloads_timestamp)
        self.offline_files = []
        self.offline_data = []
        self.village_mapping = self.backend.saved_mappings # Load from backend
        
        # Override download folder in backend
        self.backend.base_download_path = DOCUMENTS_DIR
        
        self.all_villages_list = []  # Store extracted villages
        self.date_mapping = {}  # Maps date variations to DD-MM-YYYY
        self.all_dates_list = []  # Store extracted dates
        self.deposit_periods = []  # List of deposit periods
        self.consolidated_data = None  # Merged and standardized data
        self.ai_settings = self.load_ai_settings()

        self.create_gui()

        # Play welcome audio on startup
        play_audio("welcome 2.wav")

    def apply_saved_theme(self):
        """Apply saved theme colors to global constants"""
        global DEEP_BASE, ACCENT_DARK, HIGHLIGHT, SUCCESS_GREEN, WARNING_YELLOW, ERROR_RED

        theme_file = Path("theme_config.json")
        try:
            if theme_file.exists():
                with open(theme_file, 'r') as f:
                    config = json.load(f)
                    theme_name = config.get('theme', 'Blue Dark')

                    if theme_name in THEMES:
                        theme_colors = THEMES[theme_name]
                        DEEP_BASE = theme_colors["DEEP_BASE"]
                        ACCENT_DARK = theme_colors["ACCENT_DARK"]
                        HIGHLIGHT = theme_colors["HIGHLIGHT"]
                        SUCCESS_GREEN = theme_colors["SUCCESS_GREEN"]
                        WARNING_YELLOW = theme_colors["WARNING_YELLOW"]
                        ERROR_RED = theme_colors["ERROR_RED"]
        except:
            pass  # Use default colors if loading fails

    def load_theme_preference(self):
        """Load saved theme preference from file"""
        theme_file = os.path.join(APP_DATA_DIR, "theme_config.json")
        try:
            if os.path.exists(theme_file):
                with open(theme_file, 'r') as f:
                    config = json.load(f)
                    return config.get('theme', 'Blue Dark')
        except:
            pass
        return "Blue Dark"

    def save_theme_preference(self, theme_name):
        """Save theme preference to file"""
        theme_file = os.path.join(APP_DATA_DIR, "theme_config.json")
        try:
            with open(theme_file, 'w') as f:
                json.dump({'theme': theme_name}, f)
        except Exception as e:
            print(f"Error saving theme: {e}")

    def change_theme(self, theme_name):
        """Change application theme"""
        if theme_name not in THEMES:
            return

        # Save preference
        self.save_theme_preference(theme_name)

        # Show restart message
        message = f"Theme changed to '{theme_name}'.\n\nPlease close and restart the application to apply the new theme."
        messagebox.showinfo("Theme Changed", message)

    def download_sample_template(self):
        """Download sample input template to Downloads folder"""
        try:
            from pathlib import Path as PathLib
            template_file = resource_path("SAMPLE_INPUT_TEMPLATE.xlsx")

            if not template_file.exists():
                messagebox.showerror("Error", "Sample template file not found!\n\nPlease ensure SAMPLE_INPUT_TEMPLATE.xlsx exists in the application folder.")
                self.add_log("✗ Sample template file not found", "error")
                return

            # Get Downloads folder
            downloads_folder = PathLib.home() / "Downloads"

            # Create unique filename if file already exists
            destination = downloads_folder / "Revenue_Input_Template.xlsx"
            counter = 1
            while destination.exists():
                try:
                    # Try to delete if file exists
                    destination.unlink()
                    break
                except:
                    # File is in use, create new filename
                    destination = downloads_folder / f"Revenue_Input_Template_{counter}.xlsx"
                    counter += 1

            # Copy file
            shutil.copy(template_file, destination)

            # Show success message
            messagebox.showinfo(
                "Template Downloaded",
                f"Sample template saved to:\n\n{destination}\n\nYou can now fill this template with your offline collection data."
            )

            self.add_log(f"✓ Sample template downloaded: {destination.name}", "success")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to download template:\n\n{str(e)}")
            self.add_log(f"✗ Error downloading template: {str(e)}", "error")

    def download_user_manual(self):
        """Download user manual PDF to Downloads folder"""
        try:
            from pathlib import Path as PathLib
            manual_file = resource_path("step by step guide.pdf")

            if not manual_file.exists():
                messagebox.showerror("Error", "User manual file not found!\n\nPlease ensure 'step by step guide.pdf' exists in the application folder.")
                self.add_log("✗ User manual file not found", "error")
                return

            # Get Downloads folder
            downloads_folder = PathLib.home() / "Downloads"

            # Create unique filename if file already exists
            destination = downloads_folder / "SKS_Deposit_User_Manual.pdf"
            counter = 1
            while destination.exists():
                try:
                    # Try to delete if file exists
                    destination.unlink()
                    break
                except:
                    # File is in use, create new filename
                    destination = downloads_folder / f"SKS_Deposit_User_Manual_{counter}.pdf"
                    counter += 1

            # Copy file
            shutil.copy(manual_file, destination)

            # Show success message
            messagebox.showinfo(
                "Manual Downloaded",
                f"User manual saved to:\n\n{destination}\n\nOpen this PDF for step-by-step instructions on using the application."
            )

            self.add_log(f"✓ User manual downloaded: {destination.name}", "success")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to download user manual:\n\n{str(e)}")
            self.add_log(f"✗ Error downloading manual: {str(e)}", "error")

    def create_gui(self):
        """Create the main GUI interface"""

        # ========== HEADER ==========
        header_frame = ctk.CTkFrame(
            self.root,
            corner_radius=0,
            fg_color=HIGHLIGHT,
            height=80,
            border_width=2,
            border_color="#2E5C8A"
        )
        header_frame.pack(fill="x", padx=0, pady=0)
        header_frame.pack_propagate(False)

        # Right side buttons (create first to get proper layout)
        header_right_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        header_right_frame.pack(side="right", padx=20, pady=10)

        # Load and display logo + text (spanning full width)
        try:
            from pathlib import Path
            logo_path = resource_path("logo desgin.jpg")
            logo_img = Image.open(logo_path)

            # Calculate size to fit header (60px height, maintain aspect ratio)
            logo_width, logo_height = logo_img.size
            new_height = 60
            new_width = int((logo_width / logo_height) * new_height)
            logo_resized = logo_img.resize((new_width, new_height), Image.LANCZOS)
            logo_ctk = ctk.CTkImage(light_image=logo_resized, dark_image=logo_resized, size=(new_width, new_height))

            # Store logo reference to prevent garbage collection
            self.logo_image = logo_ctk

            # Logo on left
            logo_label = ctk.CTkLabel(
                header_frame,
                image=logo_ctk,
                text=""
            )
            logo_label.pack(side="left", padx=(20, 20), pady=10)

            # Large text spanning middle (fill remaining space)
            text_label = ctk.CTkLabel(
                header_frame,
                text="REVENUE COLLECTION MANAGEMENT SYSTEM BY SKS",
                font=ctk.CTkFont(family="Arial Black", size=26, weight="bold"),
                text_color="#8B6914"  # Gold/brown color matching logo
            )
            text_label.pack(side="left", fill="x", expand=True, padx=(0, 20), pady=10)

        except Exception as e:
            # Fallback to text if logo fails to load
            title_label = ctk.CTkLabel(
                header_frame,
                text="SKS DEPOSIT - REVENUE COLLECTION MANAGEMENT SYSTEM",
                font=ctk.CTkFont(family="Arial Black", size=24, weight="bold"),
                text_color="#8B6914"
            )
            title_label.pack(side="left", fill="x", expand=True, padx=20, pady=10)
            print(f"Logo load error: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()

        # Sample template download button
        sample_btn = ctk.CTkButton(
            header_right_frame,
            text="📥 Sample Template",
            command=self.download_sample_template,
            width=150,
            height=30,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#FF8C00",
            hover_color="#CC7000"
        )
        sample_btn.pack(side="left", padx=5)

        # User manual download button
        manual_btn = ctk.CTkButton(
            header_right_frame,
            text="📖 User Manual",
            command=self.download_user_manual,
            width=130,
            height=30,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#4A90E2",
            hover_color="#3A7BC8"
        )
        manual_btn.pack(side="left", padx=5)

        # Theme picker
        theme_label = ctk.CTkLabel(
            header_right_frame,
            text="Theme:",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="white"
        )
        theme_label.pack(side="left", padx=(10, 5))

        self.theme_picker = ctk.CTkOptionMenu(
            header_right_frame,
            values=list(THEMES.keys()),
            command=self.change_theme,
            width=140,
            height=30,
            font=ctk.CTkFont(size=11),
            fg_color=DEEP_BASE,
            button_color=DEEP_BASE,
            button_hover_color=ACCENT_DARK
        )
        self.theme_picker.pack(side="left", padx=5)

        # Load saved theme preference
        saved_theme = self.load_theme_preference()
        if saved_theme and saved_theme in THEMES:
            self.theme_picker.set(saved_theme)
        else:
            self.theme_picker.set("Blue Dark")

        # ========== MAIN CONTAINER ==========
        main_container = ctk.CTkFrame(self.root, fg_color=DEEP_BASE)
        main_container.pack(fill="both", expand=True, padx=20, pady=20)

        # LEFT PANEL - Controls (SCROLLABLE)
        left_panel = ctk.CTkScrollableFrame(
            main_container,
            corner_radius=15,
            fg_color=ACCENT_DARK,
            border_width=2,
            border_color=HIGHLIGHT,
            width=500
        )
        left_panel.pack(side="left", fill="both", padx=(0, 10), pady=0)

        # Step 1: Login
        self.create_login_section(left_panel)

        # Step 2: Configure Parameters
        self.create_parameters_section(left_panel)

        # Step 3: Village Extraction
        self.create_extraction_section(left_panel)

        # Step 4: Data Processing (Phase 3)
        self.create_data_processing_section(left_panel)

        # Step 5: Deposit & Output (Phase 4 & 5)
        self.create_output_section(left_panel)

        # RIGHT PANEL - Status Display
        right_panel = ctk.CTkFrame(
            main_container,
            corner_radius=15,
            fg_color=ACCENT_DARK,
            border_width=2,
            border_color=HIGHLIGHT
        )
        right_panel.pack(side="right", fill="both", expand=True, pady=0)

        # Status Display
        self.create_status_section(right_panel)

    def load_village_mappings(self):
        """Load saved village mappings from JSON file"""
        try:
            map_file = Path("village_mappings.json")
            if map_file.exists():
                with open(map_file, 'r') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Error loading mappings: {e}")
        return {}

    def save_village_mappings(self, name, mapping):
        """Save village mapping to JSON file"""
        try:
            all_mappings = self.load_village_mappings()
            all_mappings[name] = mapping
            with open("village_mappings.json", 'w') as f:
                json.dump(all_mappings, f)
        except Exception as e:
            print(f"Error saving mapping: {e}")

    def delete_village_mapping(self, name):
        """Delete a saved village mapping"""
        try:
            all_mappings = self.load_village_mappings()
            if name in all_mappings:
                del all_mappings[name]
                with open("village_mappings.json", 'w') as f:
                    json.dump(all_mappings, f)
        except Exception as e:
            print(f"Error deleting mapping: {e}")

    def load_deposit_config(self):
        """Load saved deposit configurations from JSON file"""
        try:
            config_file = Path("deposit_config.json")
            if config_file.exists():
                with open(config_file, 'r') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Error loading deposit config: {e}")
        return {}

    def save_deposit_config(self, name, config):
        """Save deposit configuration to JSON file"""
        try:
            all_configs = self.load_deposit_config()
            all_configs[name] = config
            with open("deposit_config.json", 'w') as f:
                json.dump(all_configs, f)
        except Exception as e:
            print(f"Error saving deposit config: {e}")

    def delete_deposit_config(self, name):
        """Delete a saved deposit configuration"""
        try:
            all_configs = self.load_deposit_config()
            if name in all_configs:
                del all_configs[name]
                with open("deposit_config.json", 'w') as f:
                    json.dump(all_configs, f)
        except Exception as e:
            print(f"Error deleting deposit config: {e}")

    def load_credentials(self):
        """Load saved credentials from JSON file"""
        try:
            cred_file = Path("credentials.json")
            if cred_file.exists():
                with open(cred_file, 'r') as f:
                    return self._normalize_credentials(json.load(f))
        except Exception as e:
            print(f"Error loading credentials: {e}")
        return {}

    def save_credentials(self, credentials):
        """Save credentials to JSON file"""
        try:
            with open("credentials.json", 'w') as f:
                json.dump(self._normalize_credentials(credentials), f, indent=2)
        except Exception as e:
            print(f"Error saving credentials: {e}")

    def _normalize_credentials(self, credentials):
        """Ensure all saved profiles use the latest schema."""
        normalized = {}
        if not isinstance(credentials, dict):
            return normalized

        for name, data in credentials.items():
            if not isinstance(data, dict):
                continue

            normalized[name] = {
                "user": str(data.get("user", "")).strip(),
                "password": str(data.get("password", "")).strip(),
                "district": str(data.get("district", "")).strip(),
                "gemini_api_key": str(data.get("gemini_api_key", "")).strip()
            }

        return normalized

    def get_ai_config_path(self):
        """Return the local AI config path stored outside the repo."""
        return Path(APP_DATA_DIR) / "portal_ai_config.json"

    def load_ai_settings(self):
        """Load Gemini settings from local config with env-var overrides."""
        settings = {
            "gemini_api_key": "",
            "gemini_model": DEFAULT_GEMINI_MODEL
        }

        try:
            config_path = self.get_ai_config_path()
            if config_path.exists():
                with open(config_path, "r", encoding="utf-8-sig") as f:
                    stored = json.load(f)
                    if isinstance(stored, dict):
                        settings["gemini_api_key"] = str(stored.get("gemini_api_key", "")).strip()
                        settings["gemini_model"] = str(stored.get("gemini_model", DEFAULT_GEMINI_MODEL)).strip() or DEFAULT_GEMINI_MODEL
        except Exception as e:
            print(f"Error loading AI settings: {e}")

        env_api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        env_model = os.getenv("GEMINI_MODEL")
        if env_api_key:
            settings["gemini_api_key"] = env_api_key.strip()
        if env_model:
            settings["gemini_model"] = env_model.strip()

        settings["gemini_model"] = self.normalize_gemini_model(settings.get("gemini_model"))

        return settings

    def save_ai_settings(self, settings):
        """Persist Gemini settings to local AppData config."""
        merged = {
            "gemini_api_key": str(settings.get("gemini_api_key", "")).strip(),
            "gemini_model": self.normalize_gemini_model(settings.get("gemini_model"))
        }

        try:
            config_path = self.get_ai_config_path()
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(merged, f, indent=2)
            self.ai_settings = self.load_ai_settings()
        except Exception as e:
            print(f"Error saving AI settings: {e}")

    def normalize_gemini_model(self, model_name):
        """Normalize invalid or legacy Gemini model names to a supported API model."""
        raw_value = str(model_name or "").strip()
        if raw_value in (DEFAULT_GEMINI_MODEL, FALLBACK_GEMINI_MODEL):
            return raw_value

        normalized = raw_value.lower().replace("_", "-").replace(" ", "-")
        aliases = {
            "gemini-3.1-flash-lite": DEFAULT_GEMINI_MODEL,
            "gemini-3.1-flash-lite-preview": DEFAULT_GEMINI_MODEL,
            "gemini-3-1-flash-lite-preview": DEFAULT_GEMINI_MODEL,
            "gemini31flashlitepreview": DEFAULT_GEMINI_MODEL,
            "gemini3.1flashlite": DEFAULT_GEMINI_MODEL,
            "gemini-3-1-flash-lite": DEFAULT_GEMINI_MODEL,
            "gemini-2.5-flash-lite": FALLBACK_GEMINI_MODEL,
            "gemini-2-5-flash-lite": FALLBACK_GEMINI_MODEL,
            "gemini-2.0-flash-lite": "gemini-2.0-flash-lite",
            "gemini-2-0-flash-lite": "gemini-2.0-flash-lite"
        }

        if normalized in aliases:
            return aliases[normalized]

        return DEFAULT_GEMINI_MODEL

    def find_portal_element(self, selector_name, timeout=10, condition="presence"):
        """Find the first matching portal element using fallback selectors."""
        selectors = PORTAL_SELECTORS.get(selector_name, [])
        last_error = None

        for by, value in selectors:
            try:
                if condition == "clickable":
                    return WebDriverWait(self.driver, timeout).until(
                        EC.element_to_be_clickable((by, value))
                    )
                if condition == "visible":
                    return WebDriverWait(self.driver, timeout).until(
                        EC.visibility_of_element_located((by, value))
                    )
                return WebDriverWait(self.driver, timeout).until(
                    EC.presence_of_element_located((by, value))
                )
            except Exception as exc:
                last_error = exc

        raise last_error or Exception(f"No selector configured for {selector_name}")

    def find_portal_elements(self, selector_name):
        """Return all matching elements for the first selector that matches anything."""
        for by, value in PORTAL_SELECTORS.get(selector_name, []):
            try:
                elements = self.driver.find_elements(by, value)
                if elements:
                    return elements
            except Exception:
                continue
        return []

    def click_portal_element(self, selector_name, timeout=10):
        """Click a portal element with JS fallback for brittle pages."""
        element = self.find_portal_element(selector_name, timeout=timeout, condition="clickable")
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
        time.sleep(0.5)
        try:
            element.click()
        except Exception:
            self.driver.execute_script("arguments[0].click();", element)
        return element

    def get_generated_output_folder(self):
        """Return the session subfolder for generated reports and diagnostics."""
        if not self.working_folder:
            return None
        output_folder = self.working_folder / "GENERATED OUTPUT"
        output_folder.mkdir(exist_ok=True)
        return output_folder

    def save_debug_page(self, filename):
        """Persist current page HTML for selector-debugging."""
        if not self.working_folder:
            return
        try:
            debug_folder = self.get_generated_output_folder() or self.working_folder
            debug_file = debug_folder / filename
            with open(debug_file, "w", encoding="utf-8") as f:
                f.write(self.driver.page_source)
            self.add_log(f"Saved page HTML to: {debug_file}", "info")
        except Exception:
            pass

    def save_debug_screenshot(self, filename):
        """Persist the current page screenshot for click-flow debugging."""
        if not self.working_folder:
            return
        try:
            screenshot_folder = self.get_generated_output_folder() or self.working_folder
            screenshot_file = screenshot_folder / filename
            self.driver.save_screenshot(str(screenshot_file))
            self.add_log(f"Saved screenshot to: {screenshot_file}", "info")
        except Exception:
            pass

    def write_session_json_log(self, filename, payload):
        """Write a JSON diagnostic file in the generated output folder."""
        if not self.working_folder:
            return None
        try:
            log_folder = self.get_generated_output_folder() or self.working_folder
            log_file = log_folder / filename
            with open(log_file, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, ensure_ascii=False)
            return log_file
        except Exception:
            return None

    def get_view_register_submenu_state(self):
        """Inspect whether the View Registers submenu appears open."""
        try:
            submenu = self.find_portal_element("view_register_submenu", timeout=3)
            script = """
                const el = arguments[0];
                const style = window.getComputedStyle(el);
                const rect = el.getBoundingClientRect();
                return {
                    display: style.display,
                    visibility: style.visibility,
                    opacity: style.opacity,
                    height: rect.height,
                    width: rect.width,
                    className: el.className || '',
                    inlineStyle: el.getAttribute('style') || ''
                };
            """
            state = self.driver.execute_script(script, submenu)
            state["is_visible"] = (
                state.get("display") != "none"
                and state.get("visibility") != "hidden"
                and float(state.get("opacity") or 1) > 0
                and state.get("height", 0) > 0
                and state.get("width", 0) > 0
            )
            return state
        except Exception as exc:
            return {"is_visible": False, "error": str(exc)}

    def wait_for_view_register_submenu(self, timeout=10):
        """Wait until the View Registers submenu is visible or Register-VIII becomes clickable."""
        last_state = None

        def _submenu_ready(_driver):
            nonlocal last_state
            last_state = self.get_view_register_submenu_state()
            if last_state.get("is_visible"):
                return True
            try:
                self.find_portal_element("register_viii_link", timeout=1, condition="clickable")
                return True
            except Exception:
                return False

        try:
            WebDriverWait(self.driver, timeout).until(_submenu_ready)
            return True, last_state or self.get_view_register_submenu_state()
        except Exception:
            return False, last_state or self.get_view_register_submenu_state()

    def log_view_register_submenu_links(self):
        """Log available submenu links under View Registers for debugging."""
        try:
            submenu = self.find_portal_element("view_register_submenu", timeout=3)
            links = submenu.find_elements(By.TAG_NAME, "a")
            if not links:
                self.add_log("No links found under View Registers submenu.", "warning")
                return []

            items = []
            for link in links:
                text = " ".join(link.text.split())
                href = link.get_attribute("href") or link.get_attribute("onclick") or ""
                items.append({"text": text, "href": href})
                self.add_log(f"  Submenu link: {text} => {href}", "info")
            return items
        except Exception as exc:
            self.add_log(f"Could not inspect View Registers submenu links: {exc}", "warning")
            return []

    def select_portal_dropdown_text(self, selector_name, target_text):
        """Select a dropdown by exact or partial visible text."""
        element = self.find_portal_element(selector_name, timeout=15)
        select = Select(element)
        desired = (target_text or "").strip().casefold()
        if not desired:
            return False

        try:
            select.select_by_visible_text(target_text)
            return True
        except Exception:
            pass

        for option in select.options:
            option_text = option.text.strip()
            option_key = option_text.casefold()
            if option_key == desired or desired in option_key or option_key in desired:
                select.select_by_visible_text(option_text)
                return True

        return False

    def _is_login_page(self):
        try:
            return "DefaultLogin.aspx" in self.driver.current_url
        except Exception:
            return False

    def _fill_text_field(self, selector_name, value):
        element = self.find_portal_element(selector_name, timeout=10, condition="visible")
        element.clear()
        element.send_keys(value)
        return element

    def sanitize_folder_name(self, folder_name):
        """Make portal text safe for a Windows folder name."""
        cleaned = re.sub(r'[\\/:*?"<>|]+', " ", str(folder_name or ""))
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        cleaned = cleaned.rstrip(" .")
        return cleaned

    def configure_chrome_download_folder(self, folder_path):
        """Point the active Chrome session to a download folder."""
        absolute_path = str(Path(folder_path).absolute())
        try:
            self.driver.execute_cdp_cmd(
                "Page.setDownloadBehavior",
                {"behavior": "allow", "downloadPath": absolute_path}
            )
            return True
        except Exception:
            try:
                self.driver.execute_cdp_cmd(
                    "Browser.setDownloadBehavior",
                    {"behavior": "allow", "downloadPath": absolute_path}
                )
                return True
            except Exception as exc:
                self.add_log(f"Could not update Chrome download folder: {exc}", "warning")
                return False

    def rename_session_folder_with_ric(self):
        """Rename the launch-created session folder after detecting logged-in RIC name."""
        try:
            if not self.download_folder or not self.working_folder:
                return False

            ric_element = self.find_portal_element("ric_name", timeout=8, condition="visible")
            ric_name = self.sanitize_folder_name(ric_element.text)
            if not ric_name:
                self.add_log("RIC name was blank. Keeping current session folder name.", "warning")
                return False

            timestamp = datetime.now().strftime("%d%m%y%H%M%S")
            target_folder = self.download_folder.parent / f"{ric_name}{timestamp}"
            if target_folder == self.download_folder:
                return True
            if target_folder.exists():
                self.add_log("RIC session folder already exists. Keeping current session folder name.", "warning")
                return False

            old_folder = self.download_folder
            old_folder.rename(target_folder)

            if not self.configure_chrome_download_folder(target_folder):
                try:
                    target_folder.rename(old_folder)
                except Exception:
                    pass
                self.download_folder = old_folder
                self.working_folder = old_folder
                return False

            self.download_folder = target_folder
            self.working_folder = target_folder
            self.add_log(f"Session folder renamed using RIC name: {target_folder}", "success")
            return True
        except Exception as exc:
            self.add_log(f"Could not rename session folder using RIC name: {exc}", "warning")
            return False

    def _get_gemini_model_candidates(self):
        configured = self.normalize_gemini_model(self.ai_settings.get("gemini_model"))
        candidates = []
        for model_name in [DEFAULT_GEMINI_MODEL, configured, FALLBACK_GEMINI_MODEL]:
            if model_name and model_name not in candidates:
                candidates.append(model_name)
        return candidates

    def _extract_gemini_text(self, payload):
        for candidate in payload.get("candidates", []):
            content = candidate.get("content", {})
            for part in content.get("parts", []):
                text = part.get("text")
                if text:
                    return text
        return ""

    def get_selected_profile_gemini_key(self):
        """Return the Gemini API key saved in the currently selected profile."""
        try:
            selected_profile = self.cred_dropdown.get()
            if not selected_profile or selected_profile == "Select Profile...":
                return ""
            profile = self.load_credentials().get(selected_profile, {})
            return str(profile.get("gemini_api_key", "")).strip()
        except Exception:
            return ""

    def _extract_json_object(self, text):
        """Extract a JSON object from a Gemini text response."""
        raw_text = text or ""
        fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw_text, re.DOTALL | re.IGNORECASE)
        if fenced:
            raw_text = fenced.group(1)
        else:
            start = raw_text.find("{")
            end = raw_text.rfind("}")
            if start >= 0 and end > start:
                raw_text = raw_text[start:end + 1]
        return json.loads(raw_text)

    def suggest_village_groups_with_gemini(self, villages, api_key):
        """Ask Gemini to group likely Odia/English/spelling variants of villages."""
        api_key = str(api_key or "").strip()
        if not api_key:
            raise ValueError("Gemini API key is not saved in the selected profile.")

        eligible = [str(v).strip() for v in villages if str(v).strip()]
        if len(eligible) < 2:
            return []

        prompt = (
            "You help prepare Odisha land revenue village-name mappings. "
            "Given a list of exact village names, group names that appear to be the same village, "
            "including Odia script names, English transliterations, and small spelling mistakes. "
            "Return ONLY valid JSON with this schema: "
            "{\"groups\":[{\"standard_name\":\"best exact input name\",\"villages\":[\"exact input name\", \"exact input name\"]}]}. "
            "Rules: use only exact names from the input list in villages; do not invent village names; "
            "only include high-confidence groups; each group must contain at least two names; no explanation.\n\n"
            f"Village names:\n{json.dumps(eligible, ensure_ascii=False, indent=2)}"
        )

        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt}
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.1,
                "topP": 0.8,
                "maxOutputTokens": 8192
            }
        }

        attempt_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        attempt_log = {
            "timestamp": datetime.now().isoformat(),
            "request_note": "Village names only. API key redacted.",
            "village_count": len(eligible),
            "models_tried": [],
            "result": "FAILED"
        }
        eligible_set = set(eligible)

        for model_name in self._get_gemini_model_candidates():
            entry = {
                "model": model_name,
                "request_url": f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key=[REDACTED]"
            }
            try:
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{model_name}:generateContent?key={api_key}"
                )
                request = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST"
                )
                with urllib.request.urlopen(request, timeout=60) as response:
                    response_body = response.read().decode("utf-8", errors="replace")
                    response_payload = json.loads(response_body)
                    entry["http_status"] = getattr(response, "status", 200)
                    entry["raw_response"] = response_body

                response_text = self._extract_gemini_text(response_payload)
                parsed = self._extract_json_object(response_text)
                valid_groups = []
                used_villages = set()

                for group in parsed.get("groups", []):
                    if not isinstance(group, dict):
                        continue
                    standard_name = str(group.get("standard_name", "")).strip()
                    members = []
                    for village in group.get("villages", []):
                        village_name = str(village).strip()
                        if village_name in eligible_set and village_name not in used_villages:
                            members.append(village_name)
                    if len(members) < 2:
                        continue
                    if not standard_name or standard_name not in eligible_set:
                        standard_name = members[0]
                    valid_groups.append({
                        "standard_name": standard_name,
                        "villages": members
                    })
                    used_villages.update(members)

                entry["groups_returned"] = len(valid_groups)
                attempt_log["models_tried"].append(entry)
                attempt_log["result"] = "SUCCESS"
                self.write_session_json_log(f"gemini_village_mapping_log_{attempt_id}.json", attempt_log)
                return valid_groups
            except urllib.error.HTTPError as exc:
                try:
                    details = exc.read().decode("utf-8", errors="replace")
                except Exception:
                    details = str(exc)
                entry["http_status"] = exc.code
                entry["raw_response"] = details
                entry["failure_reason"] = "HTTPError"
            except Exception as exc:
                entry["failure_reason"] = str(exc)

            attempt_log["models_tried"].append(entry)

        self.write_session_json_log(f"gemini_village_mapping_log_{attempt_id}.json", attempt_log)
        raise Exception("Gemini could not return valid village groups. Check session log for details.")

    def clean_captcha_text(self, raw_text):
        cleaned = re.sub(r"[^A-Za-z0-9]", "", raw_text or "").strip()
        return cleaned if cleaned else None

    def capture_captcha_image(self):
        """Capture the captcha image or a tight crop around the captcha field."""
        for element in self.find_portal_elements("login_captcha_image"):
            try:
                if element.is_displayed():
                    return Image.open(io.BytesIO(element.screenshot_as_png)).copy()
            except Exception:
                continue

        full_page = Image.open(io.BytesIO(self.driver.get_screenshot_as_png())).copy()
        try:
            captcha_input = self.find_portal_element("login_captcha_input", timeout=5, condition="visible")
            location = captcha_input.location_once_scrolled_into_view
            size = captcha_input.size
            left = max(0, int(location["x"] - 260))
            top = max(0, int(location["y"] - 50))
            right = min(full_page.width, int(location["x"] + size["width"] + 40))
            bottom = min(full_page.height, int(location["y"] + size["height"] + 50))
            return full_page.crop((left, top, right, bottom)).copy()
        except Exception:
            return full_page

    def solve_captcha_with_gemini(self, captcha_image, api_key):
        """Send the CAPTCHA image to Gemini and return the cleaned answer."""
        self.ai_settings = self.load_ai_settings()
        normalized_model = self.normalize_gemini_model(self.ai_settings.get("gemini_model"))
        if normalized_model != self.ai_settings.get("gemini_model"):
            self.ai_settings["gemini_model"] = normalized_model
            self.save_ai_settings(self.ai_settings)

        api_key = str(api_key or "").strip()
        if not api_key:
            return None

        attempt_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        image_name = f"captcha_attempt_{attempt_id}.png"
        image_path = self.working_folder / image_name if self.working_folder else None
        try:
            if image_path:
                captcha_image.save(image_path, format="PNG")
        except Exception:
            image_name = None

        image_buffer = io.BytesIO()
        captcha_image.save(image_buffer, format="PNG")
        encoded_image = base64.b64encode(image_buffer.getvalue()).decode("utf-8")

        attempt_log = {
            "timestamp": datetime.now().isoformat(),
            "captcha_image": image_name,
            "request_note": "API key redacted",
            "models_tried": [],
            "final_cleaned_text": None,
            "result": "FAILED"
        }

        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": "Read this CAPTCHA image and return only the CAPTCHA text. No explanation, no spaces, no punctuation."
                        },
                        {
                            "inline_data": {
                                "mime_type": "image/png",
                                "data": encoded_image
                            }
                        }
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0,
                "topP": 0.1,
                "topK": 1,
                "maxOutputTokens": 16
            }
        }

        for model_name in self._get_gemini_model_candidates():
            entry = {
                "model": model_name,
                "request_url": f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key=[REDACTED]"
            }
            try:
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{model_name}:generateContent?key={api_key}"
                )
                request = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST"
                )
                with urllib.request.urlopen(request, timeout=30) as response:
                    response_body = response.read().decode("utf-8", errors="replace")
                    response_payload = json.loads(response_body)
                    entry["http_status"] = getattr(response, "status", 200)
                    entry["raw_response"] = response_body

                captcha_text = self.clean_captcha_text(self._extract_gemini_text(response_payload))
                entry["cleaned_text"] = captcha_text
                if captcha_text:
                    attempt_log["models_tried"].append(entry)
                    attempt_log["final_cleaned_text"] = captcha_text
                    attempt_log["result"] = "SUCCESS"
                    self.write_session_json_log(f"gemini_captcha_log_{attempt_id}.json", attempt_log)
                    self.add_log(f"✓ Gemini solved CAPTCHA using model '{model_name}'", "success")
                    return captcha_text
                entry["failure_reason"] = "No usable CAPTCHA text after cleaning"
            except urllib.error.HTTPError as exc:
                try:
                    details = exc.read().decode("utf-8", errors="replace")
                except Exception:
                    details = str(exc)
                entry["http_status"] = exc.code
                entry["raw_response"] = details
                entry["failure_reason"] = "HTTPError"
                self.add_log(f"Gemini request failed for model '{model_name}': {details[:200]}", "warning")
            except Exception as exc:
                entry["failure_reason"] = str(exc)
                self.add_log(f"Gemini error for model '{model_name}': {str(exc)}", "warning")

            attempt_log["models_tried"].append(entry)

        self.write_session_json_log(f"gemini_captcha_log_{attempt_id}.json", attempt_log)
        return None

    def prompt_for_manual_captcha(self, captcha_image, message):
        """Show a modal app prompt for manual CAPTCHA entry from the main UI thread."""
        result = {"value": None}
        dialog_ready = threading.Event()
        dialog_done = threading.Event()

        def show_dialog():
            dialog = ctk.CTkToplevel(self.root)
            dialog.title("Manual CAPTCHA Entry")
            dialog.geometry("420x320")
            dialog.configure(fg_color=DEEP_BASE)
            dialog.grab_set()

            ctk.CTkLabel(
                dialog,
                text="CAPTCHA Verification Required",
                font=ctk.CTkFont(size=18, weight="bold"),
                text_color=HIGHLIGHT
            ).pack(pady=(20, 10))

            ctk.CTkLabel(
                dialog,
                text=message,
                justify="center",
                text_color="#cccccc"
            ).pack(padx=20, pady=(0, 10))

            preview = captcha_image.copy()
            preview.thumbnail((320, 120))
            dialog.preview_image = ctk.CTkImage(
                light_image=preview,
                dark_image=preview,
                size=preview.size
            )
            ctk.CTkLabel(dialog, text="", image=dialog.preview_image).pack(pady=10)

            entry = ctk.CTkEntry(dialog, placeholder_text="Enter CAPTCHA")
            entry.pack(fill="x", padx=30, pady=10)
            entry.focus()

            button_frame = ctk.CTkFrame(dialog, fg_color="transparent")
            button_frame.pack(fill="x", padx=30, pady=(10, 20))

            def submit():
                value = self.clean_captcha_text(entry.get())
                if not value:
                    messagebox.showwarning("CAPTCHA Required", "Please enter the CAPTCHA text.")
                    return
                result["value"] = value
                dialog.destroy()
                dialog_done.set()

            def cancel():
                dialog.destroy()
                dialog_done.set()

            ctk.CTkButton(
                button_frame,
                text="SUBMIT",
                command=submit,
                fg_color=SUCCESS_GREEN,
                text_color="black",
                hover_color="#00cc00"
            ).pack(side="left", expand=True, fill="x", padx=(0, 5))

            ctk.CTkButton(
                button_frame,
                text="CANCEL",
                command=cancel,
                fg_color=ERROR_RED,
                hover_color="#cc0000"
            ).pack(side="left", expand=True, fill="x", padx=(5, 0))

            entry.bind("<Return>", lambda _event: submit())
            dialog.protocol("WM_DELETE_WINDOW", cancel)
            dialog_ready.set()

        self.root.after(0, show_dialog)
        dialog_ready.wait(timeout=10)
        dialog_done.wait()
        return result["value"]

    def submit_login_form(self, captcha_text):
        """Fill CAPTCHA and submit the login form."""
        if not self._is_login_page():
            return True

        captcha_input = self._fill_text_field("login_captcha_input", captcha_text)
        time.sleep(0.5)

        try:
            if not self._is_login_page():
                return True

            login_buttons = self.find_portal_elements("login_button")
            if login_buttons:
                button = login_buttons[0]
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
                try:
                    button.click()
                except Exception:
                    self.driver.execute_script("arguments[0].click();", button)
                return True

            captcha_input.send_keys(Keys.ENTER)
            time.sleep(0.5)
            return not self._is_login_page()
        except Exception:
            try:
                if self._is_login_page():
                    captcha_input.send_keys(Keys.ENTER)
                    time.sleep(0.5)
                    return not self._is_login_page()
            except Exception:
                pass
        return not self._is_login_page()

    def wait_for_manual_captcha_then_submit(self, wait_seconds=60):
        """Focus CAPTCHA, wait for manual entry, then click Login if needed."""
        if not self._is_login_page():
            return True

        try:
            captcha_input = self.find_portal_element("login_captcha_input", timeout=10, condition="visible")
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", captcha_input)
            captcha_input.click()
        except Exception as exc:
            self.add_log(f"Could not focus CAPTCHA field: {exc}", "warning")
            self.add_log("Please enter CAPTCHA and click Login manually in the browser.", "warning")
            return False

        self.add_log(
            f"Enter CAPTCHA in the browser. You can click Login manually, or the app will click it after {wait_seconds} seconds.",
            "info"
        )

        for remaining in range(wait_seconds, 0, -1):
            if not self._is_login_page():
                return True
            try:
                self.login_status_label.configure(
                    text=f"Status: Enter CAPTCHA - auto login in {remaining}s"
                )
            except Exception:
                pass
            time.sleep(1)

        if not self._is_login_page():
            return True

        captcha_value = ""
        try:
            captcha_value = (captcha_input.get_attribute("value") or "").strip()
        except Exception:
            try:
                captcha_input = self.find_portal_element("login_captcha_input", timeout=3, condition="visible")
                captcha_value = (captcha_input.get_attribute("value") or "").strip()
            except Exception:
                captcha_value = ""

        if not captcha_value:
            self.add_log("CAPTCHA was not entered after 60 seconds. Waiting for manual browser login.", "warning")
            return False

        try:
            if not self._is_login_page():
                return True
            self.click_portal_element("login_button", timeout=10)
            self.add_log("Clicked Login after manual CAPTCHA wait.", "info")
            return True
        except Exception as exc:
            if not self._is_login_page():
                return True
            self.add_log(f"Could not click Login automatically: {exc}", "warning")
            self.add_log("Please click Login manually in the browser.", "warning")
            return False

    def attempt_automated_login(self, gemini_api_key):
        """Try Gemini CAPTCHA first, then manual in-app fallback."""
        captcha_image = self.capture_captcha_image()
        gemini_api_key = str(gemini_api_key or "").strip()

        prompt_message = "Enter the CAPTCHA below and the app will submit it automatically."

        if not gemini_api_key:
            self.add_log("No Gemini API key saved for this profile. Using manual CAPTCHA entry.", "info")
            captcha_text = None
        else:
            captcha_text = self.solve_captcha_with_gemini(captcha_image, gemini_api_key)
            prompt_message = "Gemini could not complete the login.\nEnter the CAPTCHA below and the app will submit it automatically."

        if captcha_text:
            self.add_log("Submitting login with Gemini CAPTCHA...", "info")
            self.submit_login_form(captcha_text)
            time.sleep(3)
            if not self._is_login_page():
                return True
            self.add_log("Portal stayed on login page after Gemini CAPTCHA. Opening manual fallback.", "warning")
        else:
            if gemini_api_key:
                self.add_log("Gemini could not read the CAPTCHA. Opening manual fallback.", "warning")

        manual_image = self.capture_captcha_image()
        manual_text = self.prompt_for_manual_captcha(manual_image, prompt_message)
        if manual_text:
            self.add_log("Submitting login with manual CAPTCHA entry...", "info")
            self.submit_login_form(manual_text)
            time.sleep(3)
            return True

        self.add_log("Manual CAPTCHA prompt was cancelled. Waiting for manual browser login.", "warning")
        return False

    def manage_credentials_dialog(self):
        """Dialog to add/remove credentials"""
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Manage Credentials")
        dialog.geometry("520x740")
        dialog.configure(fg_color=DEEP_BASE)
        dialog.grab_set()

        # Header
        ctk.CTkLabel(
            dialog,
            text="🔐 MANAGE CREDENTIALS",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=HIGHLIGHT
        ).pack(pady=20)

        # Add New Credential Section
        add_frame = ctk.CTkFrame(dialog, fg_color=ACCENT_DARK)
        add_frame.pack(fill="x", padx=20, pady=10)

        section_title = ctk.CTkLabel(add_frame, text="Add New Profile", font=ctk.CTkFont(weight="bold"))
        section_title.pack(pady=5)

        name_entry = ctk.CTkEntry(add_frame, placeholder_text="Profile Name (e.g. Tahasil 1)")
        name_entry.pack(fill="x", padx=10, pady=5)

        user_entry = ctk.CTkEntry(add_frame, placeholder_text="User ID")
        user_entry.pack(fill="x", padx=10, pady=5)

        pass_entry = ctk.CTkEntry(add_frame, placeholder_text="Password", show="*")
        pass_entry.pack(fill="x", padx=10, pady=5)

        district_label = ctk.CTkLabel(add_frame, text="District")
        district_label.pack(anchor="w", padx=10, pady=(5, 0))

        district_var = ctk.StringVar(value=DISTRICT_OPTIONS[0])
        district_dropdown = ctk.CTkOptionMenu(
            add_frame,
            values=DISTRICT_OPTIONS,
            variable=district_var,
            fg_color=ACCENT_DARK,
            button_color=HIGHLIGHT
        )
        district_dropdown.pack(fill="x", padx=10, pady=5)

        api_key_entry = ctk.CTkEntry(add_frame, placeholder_text="Gemini API Key (optional)", show="*")
        api_key_entry.pack(fill="x", padx=10, pady=5)

        editing_profile = {"name": None}

        def reset_profile_form():
            editing_profile["name"] = None
            section_title.configure(text="Add New Profile")
            name_entry.delete(0, 'end')
            user_entry.delete(0, 'end')
            pass_entry.delete(0, 'end')
            district_var.set(DISTRICT_OPTIONS[0])
            api_key_entry.delete(0, 'end')
            save_profile_btn.configure(text="SAVE PROFILE")

        def save_profile():
            name = name_entry.get().strip()
            user = user_entry.get().strip()
            password = pass_entry.get().strip()
            district = district_var.get().strip()
            gemini_api_key = api_key_entry.get().strip()

            if not name or not user or not password or not district:
                messagebox.showwarning("Error", "All fields are required!")
                return

            creds = self.load_credentials()
            original_name = editing_profile["name"]
            if name in creds and name != original_name:
                messagebox.showwarning("Duplicate Profile", f"Profile '{name}' already exists.")
                return

            if original_name and original_name in creds and original_name != name:
                del creds[original_name]

            creds[name] = {
                "user": user,
                "password": password,
                "district": district,
                "gemini_api_key": gemini_api_key
            }
            self.save_credentials(creds)
            
            # Sync to cloud
            threading.Thread(target=self.analytics.sync_credentials, args=(creds,), daemon=True).start()

            reset_profile_form()
            refresh_list()
            self.update_credential_dropdown(preferred=name)
            action = "updated" if original_name else "saved"
            messagebox.showinfo("Success", f"Profile '{name}' {action}!")

        save_profile_btn = ctk.CTkButton(
            add_frame, 
            text="SAVE PROFILE", 
            command=save_profile,
            fg_color=SUCCESS_GREEN,
            hover_color="#00cc00"
        )
        save_profile_btn.pack(fill="x", padx=10, pady=(10, 5))

        ctk.CTkButton(
            add_frame,
            text="CLEAR / CANCEL EDIT",
            command=reset_profile_form,
            fg_color=ACCENT_DARK,
            hover_color=HIGHLIGHT
        ).pack(fill="x", padx=10, pady=(0, 10))

        # List Existing Credentials
        list_frame = ctk.CTkScrollableFrame(dialog, fg_color=ACCENT_DARK, label_text="Saved Profiles")
        list_frame.pack(fill="both", expand=True, padx=20, pady=10)

        def edit_credential(name):
            creds = self.load_credentials()
            data = creds.get(name)
            if not data:
                messagebox.showwarning("Error", "Profile not found.")
                refresh_list()
                return

            editing_profile["name"] = name
            section_title.configure(text=f"Edit Profile: {name}")
            name_entry.delete(0, 'end')
            name_entry.insert(0, name)
            user_entry.delete(0, 'end')
            user_entry.insert(0, data.get("user", ""))
            pass_entry.delete(0, 'end')
            pass_entry.insert(0, data.get("password", ""))
            district = data.get("district") or DISTRICT_OPTIONS[0]
            district_var.set(district if district in DISTRICT_OPTIONS else DISTRICT_OPTIONS[0])
            api_key_entry.delete(0, 'end')
            api_key_entry.insert(0, data.get("gemini_api_key", ""))
            save_profile_btn.configure(text="SAVE CHANGES")
            name_entry.focus()

        def delete_credential(name):
            if messagebox.askyesno("Confirm", f"Delete profile '{name}'?"):
                creds = self.load_credentials()
                if name in creds:
                    del creds[name]
                    self.save_credentials(creds)
                    if editing_profile["name"] == name:
                        reset_profile_form()
                    refresh_list()
                    self.update_credential_dropdown()

        def refresh_list():
            for widget in list_frame.winfo_children():
                widget.destroy()
            
            creds = self.load_credentials()
            if not creds:
                ctk.CTkLabel(list_frame, text="(No saved profiles)", text_color="gray").pack(pady=10)
                return

            for name, data in creds.items():
                row = ctk.CTkFrame(list_frame, fg_color="transparent")
                row.pack(fill="x", pady=2)

                district = data.get("district", "District not set")
                ai_status = "AI" if data.get("gemini_api_key") else "Manual"
                ctk.CTkLabel(row, text=f"👤 {name} ({district}) [{ai_status}]", anchor="w").pack(side="left", padx=5)
                ctk.CTkButton(
                    row,
                    text="EDIT",
                    width=50,
                    fg_color=HIGHLIGHT,
                    command=lambda n=name: edit_credential(n)
                ).pack(side="right", padx=5)
                ctk.CTkButton(
                    row, 
                    text="🗑️", 
                    width=30, 
                    fg_color=ERROR_RED, 
                    command=lambda n=name: delete_credential(n)
                ).pack(side="right", padx=5)

        refresh_list()

    def update_credential_dropdown(self, preferred=None):
        """Update the credential dropdown in main UI"""
        creds = self.load_credentials()
        values = ["Select Profile..."] + list(creds.keys())
        if hasattr(self, 'cred_dropdown'):
            current = preferred or self.cred_dropdown.get()
            self.cred_dropdown.configure(values=values)
            if preferred and preferred in values:
                self.cred_dropdown.set(preferred)
            elif current in values:
                self.cred_dropdown.set(current)
            elif len(values) > 1:
                self.cred_dropdown.set(values[1]) # Select first available
            else:
                self.cred_dropdown.set(values[0])

    def create_login_section(self, parent):
        """Step 1: Portal Data Input (Login OR Upload)"""
        section_frame = ctk.CTkFrame(parent, fg_color="transparent")
        section_frame.pack(fill="x", padx=20, pady=20)

        label = ctk.CTkLabel(
            section_frame,
            text="📋 STEP 1: PORTAL DATA INPUT",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=HIGHLIGHT
        )
        label.pack(anchor="w", pady=(0, 10))

        info_label = ctk.CTkLabel(
            section_frame,
            text="Choose how to provide portal data:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#cccccc",
            justify="left"
        )
        info_label.pack(anchor="w", pady=(0, 5))

        # Container for two input options
        input_options_frame = ctk.CTkFrame(section_frame, fg_color="transparent")
        input_options_frame.pack(fill="x", pady=5)

        # LEFT: Login & Auto-download
        login_option_frame = ctk.CTkFrame(input_options_frame, fg_color="transparent")
        login_option_frame.pack(side="left", fill="both", expand=True, padx=(0, 5))

        login_option_label = ctk.CTkLabel(
            login_option_frame,
            text="🌐 OPTION A: LOGIN & AUTO-DOWNLOAD",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=HIGHLIGHT,
            justify="left"
        )
        login_option_label.pack(anchor="w", pady=(0, 5))

        # Credential Selection
        cred_frame = ctk.CTkFrame(login_option_frame, fg_color="transparent")
        cred_frame.pack(fill="x", pady=(0, 5))
        
        self.cred_dropdown = ctk.CTkOptionMenu(
            cred_frame,
            values=["Select Profile..."],
            width=150,
            height=30,
            font=ctk.CTkFont(size=11),
            fg_color=ACCENT_DARK,
            button_color=HIGHLIGHT
        )
        self.cred_dropdown.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.update_credential_dropdown()

        ctk.CTkButton(
            cred_frame,
            text="⚙️",
            width=30,
            height=30,
            command=self.manage_credentials_dialog,
            fg_color=ACCENT_DARK,
            hover_color=HIGHLIGHT
        ).pack(side="right")

        login_desc = ctk.CTkLabel(
            login_option_frame,
            text="Automatically download\nfrom portal after login",
            font=ctk.CTkFont(size=10),
            text_color="#888888",
            justify="left"
        )
        login_desc.pack(anchor="w", pady=(0, 5))

        self.launch_btn = ctk.CTkButton(
            login_option_frame,
            text="🚀 LAUNCH BROWSER",
            command=self.start_login_thread,
            height=50,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=HIGHLIGHT,
            hover_color="#3A7FC2",
            text_color="white"
        )
        self.launch_btn.pack(fill="x", pady=5)

        # RIGHT: Upload existing files
        upload_option_frame = ctk.CTkFrame(input_options_frame, fg_color="transparent")
        upload_option_frame.pack(side="right", fill="both", expand=True, padx=(5, 0))

        upload_option_label = ctk.CTkLabel(
            upload_option_frame,
            text="📁 OPTION B: UPLOAD EXISTING FILES",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#FF8C00",
            justify="left"
        )
        upload_option_label.pack(anchor="w", pady=(0, 5))

        upload_desc = ctk.CTkLabel(
            upload_option_frame,
            text="Use previously downloaded\n.xls files (skip login)",
            font=ctk.CTkFont(size=10),
            text_color="#888888",
            justify="left"
        )
        upload_desc.pack(anchor="w", pady=(0, 5))

        self.upload_portal_btn_main = ctk.CTkButton(
            upload_option_frame,
            text="📂 SELECT FOLDER",
            command=self.upload_existing_portal_files,
            height=50,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#FF8C00",
            hover_color="#CC7000",
            text_color="white"
        )
        self.upload_portal_btn_main.pack(fill="x", pady=5)

        # Status label (shared)
        self.login_status_label = ctk.CTkLabel(
            section_frame,
            text="Status: Waiting for input...",
            font=ctk.CTkFont(size=11),
            text_color=WARNING_YELLOW
        )
        self.login_status_label.pack(anchor="w", pady=(10, 0))

    def create_parameters_section(self, parent):
        """Step 2: Configure Parameters"""
        section_frame = ctk.CTkFrame(parent, fg_color="transparent")
        section_frame.pack(fill="x", padx=20, pady=20)

        label = ctk.CTkLabel(
            section_frame,
            text="📅 STEP 2: CONFIGURE PARAMETERS",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=HIGHLIGHT
        )
        label.pack(anchor="w", pady=(0, 10))

        # Financial Year
        fy_label = ctk.CTkLabel(
            section_frame,
            text="Financial Year:",
            font=ctk.CTkFont(size=12),
            text_color="#ffffff"
        )
        fy_label.pack(anchor="w", pady=(5, 2))

        self.fy_entry = ctk.CTkEntry(
            section_frame,
            placeholder_text="e.g., 2025-26",
            height=35,
            font=ctk.CTkFont(size=12),
            state="disabled"
        )
        self.fy_entry.pack(fill="x", pady=(0, 10))

        # From Date
        from_label = ctk.CTkLabel(
            section_frame,
            text="From Date (DD-MM-YYYY):",
            font=ctk.CTkFont(size=12),
            text_color="#ffffff"
        )
        from_label.pack(anchor="w", pady=(5, 2))

        self.from_date_entry = ctk.CTkEntry(
            section_frame,
            placeholder_text="e.g., 01-10-2025",
            height=35,
            font=ctk.CTkFont(size=12),
            state="disabled"
        )
        self.from_date_entry.pack(fill="x", pady=(0, 10))

        # To Date
        to_label = ctk.CTkLabel(
            section_frame,
            text="To Date (DD-MM-YYYY):",
            font=ctk.CTkFont(size=12),
            text_color="#ffffff"
        )
        to_label.pack(anchor="w", pady=(5, 2))

        self.to_date_entry = ctk.CTkEntry(
            section_frame,
            placeholder_text="e.g., 31-10-2025",
            height=35,
            font=ctk.CTkFont(size=12),
            state="disabled"
        )
        self.to_date_entry.pack(fill="x", pady=(0, 10))

        self.confirm_params_btn = ctk.CTkButton(
            section_frame,
            text="✓ CONFIRM PARAMETERS",
            command=self.confirm_parameters,
            height=45,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#2E8B57",
            hover_color="#24703F",
            state="disabled"
        )
        self.confirm_params_btn.pack(fill="x", pady=5)

    def create_extraction_section(self, parent):
        """Step 3: Extract Villages"""
        section_frame = ctk.CTkFrame(parent, fg_color="transparent")
        section_frame.pack(fill="x", padx=20, pady=20)

        label = ctk.CTkLabel(
            section_frame,
            text="🏘️ STEP 3: EXTRACT & DOWNLOAD",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=HIGHLIGHT
        )
        label.pack(anchor="w", pady=(0, 10))

        self.extraction_info = ctk.CTkLabel(
            section_frame,
            text="Villages will be extracted automatically\nafter you confirm parameters.",
            font=ctk.CTkFont(size=11),
            text_color="#cccccc",
            justify="left"
        )
        self.extraction_info.pack(anchor="w", pady=(0, 10))

        self.extract_btn = ctk.CTkButton(
            section_frame,
            text="🔍 EXTRACT VILLAGES",
            command=self.start_extraction_thread,
            height=45,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#FF8C00",
            hover_color="#CC7000",
            state="disabled"
        )
        self.extract_btn.pack(fill="x", pady=5)

        # Download button (only shown after extraction for login flow)
        self.download_btn = ctk.CTkButton(
            section_frame,
            text="⬇️ START DOWNLOAD",
            command=self.start_download_thread,
            height=50,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=SUCCESS_GREEN,
            text_color="black",
            hover_color="#00cc00",
            state="disabled"
        )
        self.download_btn.pack(fill="x", pady=5)

    def create_data_processing_section(self, parent):
        """Step 4: Data Processing (Phase 3)"""
        section_frame = ctk.CTkFrame(parent, fg_color="transparent")
        section_frame.pack(fill="x", padx=20, pady=20)

        label = ctk.CTkLabel(
            section_frame,
            text="📊 STEP 4: DATA PROCESSING",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=HIGHLIGHT
        )
        label.pack(anchor="w", pady=(0, 10))

        info_label = ctk.CTkLabel(
            section_frame,
            text="Upload offline collections and map data\n(Available after download completes)",
            font=ctk.CTkFont(size=11),
            text_color="#cccccc",
            justify="left"
        )
        info_label.pack(anchor="w", pady=(0, 10))

        # Offline Collection Upload (OPTIONAL)
        upload_frame = ctk.CTkFrame(section_frame, fg_color="transparent")
        upload_frame.pack(fill="x", pady=5)

        self.offline_btn = ctk.CTkButton(
            upload_frame,
            text="📁 UPLOAD OFFLINE FILES",
            command=self.upload_offline_files,
            height=45,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#8B4789",
            hover_color="#6B3669",
            state="disabled"
        )
        self.offline_btn.pack(side="left", fill="x", expand=True, padx=(0, 5))

        self.delete_offline_btn = ctk.CTkButton(
            upload_frame,
            text="🗑️ DELETE",
            command=self.delete_offline_files,
            height=45,
            width=100,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#ff0000",
            hover_color="#cc0000",
            state="disabled"
        )
        self.delete_offline_btn.pack(side="left", padx=(0, 5))

        self.skip_upload_btn = ctk.CTkButton(
            upload_frame,
            text="⏭️ SKIP",
            command=self.skip_offline_upload,
            height=45,
            width=100,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#ffaa00",
            text_color="black",
            hover_color="#dd8800",
            state="disabled"
        )
        self.skip_upload_btn.pack(side="left")

        self.offline_status_label = ctk.CTkLabel(
            section_frame,
            text="Offline files: 0",
            font=ctk.CTkFont(size=11),
            text_color="#cccccc"
        )
        self.offline_status_label.pack(anchor="w", pady=(5, 10))

        # Village Mapping
        self.village_map_btn = ctk.CTkButton(
            section_frame,
            text="🗺️ MAP VILLAGE NAMES",
            command=self.start_village_mapping,
            height=45,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#4169E1",
            hover_color="#315ABC",
            state="disabled"
        )
        self.village_map_btn.pack(fill="x", pady=5)

        # Date Mapping
        self.date_map_btn = ctk.CTkButton(
            section_frame,
            text="📅 MAP & STANDARDIZE DATES",
            command=self.start_date_mapping,
            height=45,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#20B2AA",
            hover_color="#1A8A84",
            state="disabled"
        )
        self.date_map_btn.pack(fill="x", pady=5)

    def create_output_section(self, parent):
        """Step 5: Deposit Configuration & Output Generation"""
        section_frame = ctk.CTkFrame(parent, fg_color="transparent")
        section_frame.pack(fill="x", padx=20, pady=20)

        label = ctk.CTkLabel(
            section_frame,
            text="💰 STEP 5: DEPOSITS & OUTPUTS",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=HIGHLIGHT
        )
        label.pack(anchor="w", pady=(0, 10))

        info_label = ctk.CTkLabel(
            section_frame,
            text="Configure deposits and generate outputs\n(Available after data processing)",
            font=ctk.CTkFont(size=11),
            text_color="#cccccc",
            justify="left"
        )
        info_label.pack(anchor="w", pady=(0, 10))

        # Deposit Configuration
        self.deposit_btn = ctk.CTkButton(
            section_frame,
            text="💵 CONFIGURE DEPOSITS",
            command=self.configure_deposits,
            height=45,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#DAA520",
            hover_color="#B8860B",
            state="disabled"
        )
        self.deposit_btn.pack(fill="x", pady=5)

        # Generate Outputs
        self.generate_btn = ctk.CTkButton(
            section_frame,
            text="📊 GENERATE ALL OUTPUTS",
            command=self.generate_outputs,
            height=50,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#00CED1",
            text_color="black",
            hover_color="#00B8C1",
            state="disabled"
        )
        self.generate_btn.pack(fill="x", pady=5)

    def create_status_section(self, parent):
        """Status display panel"""
        # Header
        status_header = ctk.CTkLabel(
            parent,
            text="📊 DOWNLOAD STATUS",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=HIGHLIGHT
        )
        status_header.pack(padx=20, pady=(20, 10), anchor="w")

        # Info panel
        self.info_panel = ctk.CTkFrame(parent, fg_color=DEEP_BASE, corner_radius=10)
        self.info_panel.pack(fill="x", padx=20, pady=(0, 10))

        self.info_text = ctk.CTkLabel(
            self.info_panel,
            text="Waiting for login...",
            font=ctk.CTkFont(size=12),
            text_color="#cccccc",
            justify="left"
        )
        self.info_text.pack(padx=15, pady=10, anchor="w")

        # Status scrollable frame
        self.status_frame = ctk.CTkScrollableFrame(
            parent,
            fg_color=DEEP_BASE,
            border_width=2,
            border_color=HIGHLIGHT
        )
        self.status_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        # Progress summary
        self.progress_label = ctk.CTkLabel(
            parent,
            text="Progress: 0/0 | Downloaded: 0 | No Data: 0 | Errors: 0",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=HIGHLIGHT
        )
        self.progress_label.pack(padx=20, pady=(0, 20))

    def add_log(self, message, level="info"):
        """Add message to status display"""
        colors = {
            "info": "#ffffff",
            "success": SUCCESS_GREEN,
            "warning": WARNING_YELLOW,
            "error": ERROR_RED
        }

        timestamp = datetime.now().strftime("%H:%M:%S")
        log_label = ctk.CTkLabel(
            self.status_frame,
            text=f"[{timestamp}] {message}",
            font=ctk.CTkFont(size=11),
            text_color=colors.get(level, "#ffffff"),
            anchor="w"
        )
        log_label.pack(fill="x", padx=10, pady=2, anchor="w")

        # Auto-scroll to bottom
        self.status_frame._parent_canvas.yview_moveto(1.0)

    def start_login_thread(self):
        """Start login process in background thread"""
        thread = threading.Thread(target=self.launch_and_wait_login, daemon=True)
        thread.start()

    def launch_and_wait_login(self):
        """Launch browser and wait for user to login"""
        try:
            self.launch_btn.configure(state="disabled", text="⏳ LAUNCHING...")
            self.login_status_label.configure(text="Status: Launching browser...")
            self.add_log("Launching Chrome browser...", "info")

            # Setup Chrome with custom download folder
            chrome_options = Options()
            chrome_options.add_argument("--start-maximized")
            chrome_options.add_experimental_option("detach", True)

            # Performance optimizations for faster startup
            chrome_options.add_argument("--disable-extensions")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-logging"])
            chrome_options.add_experimental_option("useAutomationExtension", False)

            # Configure download folder with TIMESTAMP (unique per session)
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            self.download_folder = Path(os.getcwd()) / f"downloads_{timestamp}"
            self.download_folder.mkdir(exist_ok=True)

            # This is the WORKING folder - all downloads and outputs go here
            self.working_folder = self.download_folder

            prefs = {
                "download.default_directory": str(self.download_folder.absolute()),
                "download.prompt_for_download": False,
                "download.directory_upgrade": True,
                "safebrowsing.enabled": True
            }
            chrome_options.add_experimental_option("prefs", prefs)

            def update_driver_status(message):
                self.add_log(message, "info")
                try:
                    self.login_status_label.configure(text=f"Status: {message}")
                except Exception:
                    pass

            service = build_chrome_service(status_callback=update_driver_status)

            self.driver = webdriver.Chrome(service=service, options=chrome_options)

            self.add_log("=" * 60, "info")
            self.add_log("📁 SESSION FOLDER CREATED", "success")
            self.add_log(f"All files for this session will be saved to:", "info")
            self.add_log(f"  {self.download_folder.absolute()}", "success")
            self.add_log("=" * 60, "info")

            # Open portal
            self.add_log("Opening portal: odishalandrevenue.nic.in", "info")
            self.driver.get("https://odishalandrevenue.nic.in/DefaultLogin.aspx")
            time.sleep(2)

            # AUTO-FILL CREDENTIALS
            selected_profile = self.cred_dropdown.get()
            automated_submit = False
            if selected_profile and selected_profile != "Select Profile...":
                creds = self.load_credentials()
                if selected_profile in creds:
                    try:
                        selected_cred = creds[selected_profile]
                        district = selected_cred.get("district", "").strip()
                        user_id = selected_cred.get('user', '')
                        password = selected_cred.get('password', '')
                        self.add_log(f"Auto-filling credentials for '{selected_profile}'...", "info")

                        try:
                            self.click_portal_element("login_district_radio", timeout=10)
                            self.add_log("District login option selected.", "success")
                            time.sleep(0.5)
                        except Exception as e:
                            self.add_log(f"Could not click district login option automatically: {e}", "warning")

                        if district:
                            if self.select_portal_dropdown_text("login_district", district):
                                self.add_log(f"✓ District selected: {district}", "success")
                            else:
                                self.add_log(f"⚠ Could not match district '{district}'. Please verify it in the browser.", "warning")
                        else:
                            self.add_log("⚠ Selected profile has no district saved. Please review the district in the browser.", "warning")

                        self._fill_text_field("login_user", user_id)
                        self._fill_text_field("login_password", password)
                        self.add_log("Credentials filled. Enter CAPTCHA manually in the browser.", "success")

                        automated_submit = self.wait_for_manual_captcha_then_submit(wait_seconds=60)
                    except Exception as e:
                        self.add_log(f"⚠ Auto-fill failed: {e}", "warning")

            # Update UI
            if automated_submit:
                self.login_status_label.configure(text="Status: Login submitted, waiting for portal...")
                self.add_log("Waiting for login completion...", "info")
            else:
                self.login_status_label.configure(text="Status: Please login manually...")
                self.add_log("⚠️ Please login to the portal manually", "warning")
                self.add_log("Waiting for login completion...", "info")

            # Wait for login (URL change detection)
            timeout = 600  # 10 minutes
            start_time = time.time()

            while "DefaultLogin.aspx" in self.driver.current_url:
                if time.time() - start_time > timeout:
                    self.add_log("✗ Login timeout (10 minutes)", "error")
                    self.login_status_label.configure(text="Status: Login timeout")
                    return
                time.sleep(1)

            # Login successful
            self.add_log("✓ LOGIN SUCCESSFUL!", "success")
            self.rename_session_folder_with_ric()
            self.login_status_label.configure(
                text="Status: ✓ Logged in",
                text_color=SUCCESS_GREEN
            )
            self.launch_btn.configure(text="✓ LOGGED IN", state="disabled")

            # Enable parameter inputs
            self.fy_entry.configure(state="normal")
            self.from_date_entry.configure(state="normal")
            self.to_date_entry.configure(state="normal")
            self.confirm_params_btn.configure(state="normal")

            self.add_log("Please configure parameters below", "info")
            self.info_text.configure(text="✓ Logged in successfully\nPlease enter financial year and date range")

        except Exception as e:
            self.add_log(f"✗ Error: {str(e)}", "error")
            self.login_status_label.configure(text="Status: Error occurred")
            self.launch_btn.configure(state="normal", text="🔄 RETRY")

    def confirm_parameters(self):
        """Validate and confirm user parameters"""
        self.financial_year = self.fy_entry.get().strip()
        self.from_date = self.from_date_entry.get().strip()
        self.to_date = self.to_date_entry.get().strip()

        if not self.financial_year or not self.from_date or not self.to_date:
            self.add_log("✗ Please fill all fields", "error")
            return

        self.add_log(f"✓ Financial Year: {self.financial_year}", "success")
        self.add_log(f"✓ Date Range: {self.from_date} to {self.to_date}", "success")

        # Use the SAME working folder (no second folder!)
        # Just add date info to the logs for reference
        self.add_log("=" * 60, "info")
        self.add_log(f"✓ Data Collection Period: {self.from_date} to {self.to_date}", "success")
        self.add_log(f"✓ Files will be saved in current session folder", "info")
        self.add_log(f"  {self.working_folder.absolute()}", "success")
        self.add_log("=" * 60, "info")

        # Disable parameter inputs
        self.fy_entry.configure(state="disabled")
        self.from_date_entry.configure(state="disabled")
        self.to_date_entry.configure(state="disabled")
        self.confirm_params_btn.configure(state="disabled")

        # Enable extraction
        self.extract_btn.configure(state="normal")
        self.info_text.configure(text=f"✓ Parameters configured\nFY: {self.financial_year}\nDates: {self.from_date} to {self.to_date}")

    def start_extraction_thread(self):
        """Start village extraction in background"""
        thread = threading.Thread(target=self.extract_villages, daemon=True)
        thread.start()

    def extract_villages(self):
        """Extract all villages from portal dropdown"""
        try:
            self.extract_btn.configure(state="disabled", text="⏳ EXTRACTING...")
            self.add_log("Navigating to Register-VIII (Village War Siha)...", "info")
            self.add_log(f"Current URL: {self.driver.current_url}", "info")

            # Wait for page to be ready
            time.sleep(3)

            current_url = self.driver.current_url.lower()
            if "villagewarsiha_report" not in current_url:
                self.add_log("Looking for 'View Registers' menu...", "info")
                try:
                    view_register = self.click_portal_element("view_register_menu", timeout=10)
                    self.add_log("✓ Clicked 'View Registers' menu", "success")
                except Exception as e:
                    self.add_log(f"✗ Could not find 'View Registers' menu: {str(e)}", "error")
                    self.add_log("Please check if you're on the correct page after login", "warning")
                    self.save_debug_page("debug_page_viewregister.html")
                    self.save_debug_screenshot("debug_page_viewregister.png")
                    raise Exception("View Registers menu not found")

                time.sleep(1.5)
                submenu_ready, submenu_state = self.wait_for_view_register_submenu(timeout=10)
                self.add_log(
                    f"View Registers submenu state: visible={submenu_state.get('is_visible')} display={submenu_state.get('display')} "
                    f"visibility={submenu_state.get('visibility')} height={submenu_state.get('height')}",
                    "info"
                )
                if not submenu_ready:
                    self.add_log("View Registers submenu did not open after click.", "warning")
                    self.add_log(
                        f"Toggle anchor details: text={' '.join(view_register.text.split())} onclick={view_register.get_attribute('onclick')}",
                        "info"
                    )
                    self.save_debug_page("debug_page_viewregister_submenu.html")
                    self.save_debug_screenshot("debug_page_viewregister_submenu.png")
                    self.log_view_register_submenu_links()
                    raise Exception("View Registers submenu did not open")

                self.add_log("Looking for 'Register-VIII (Village War Siha)' link...", "info")
                try:
                    self.click_portal_element("register_viii_link", timeout=10)
                    self.add_log("✓ Opened Register-VIII (Village War Siha)", "success")
                except Exception as e:
                    self.add_log(f"✗ Could not find 'Register-VIII' link: {str(e)}", "error")
                    self.add_log("Please manually click on Register-VIII and then click Extract again", "warning")
                    self.save_debug_page("debug_page_register8.html")
                    self.save_debug_screenshot("debug_page_register8.png")
                    self.log_view_register_submenu_links()
                    raise Exception("Register-VIII not found")
            else:
                self.add_log("Already on Village War Siha page. Reusing current page.", "info")

            # Wait for page to load
            time.sleep(3)
            self.add_log(f"Current URL after navigation: {self.driver.current_url}", "info")

            # Step 3: Extract villages from dropdown
            self.add_log("Extracting village list from dropdown...", "info")
            time.sleep(2)

            try:
                village_dropdown = self.find_portal_element("village_dropdown", timeout=10)
                self.add_log("✓ Found village dropdown", "success")
            except Exception:
                try:
                    all_selects = self.driver.find_elements(By.TAG_NAME, "select")
                    self.add_log(f"Found {len(all_selects)} dropdown(s) on page", "info")
                    if all_selects:
                        for i, sel in enumerate(all_selects[:3]):
                            sel_id = sel.get_attribute('id') or 'no-id'
                            sel_name = sel.get_attribute('name') or 'no-name'
                            self.add_log(f"  Dropdown {i+1}: id={sel_id}, name={sel_name}", "info")
                except Exception:
                    pass

                self.add_log("✗ Could not find village dropdown", "error")
                self.add_log("Please ensure you are on Register-VIII page", "warning")
                self.save_debug_page("debug_page_village_dropdown.html")
                raise Exception("Village dropdown not found")

            select = Select(village_dropdown)
            options = select.options
            self.add_log(f"Found {len(options)} options in village dropdown", "info")

            # Extract all villages (skip first "--Select--" option)
            self.villages = []
            for option in options[1:]:
                village_name = option.text.strip()
                village_value = option.get_attribute("value")
                if village_name and village_value:
                    self.villages.append({
                        'name': village_name,
                        'value': village_value
                    })
                    # Initialize status tracker
                    self.village_statuses[village_value] = VillageStatus(village_name, village_value)

            self.add_log(f"✓ Found {len(self.villages)} villages!", "success")
            self.extraction_info.configure(text=f"✓ {len(self.villages)} villages ready to download")
            self.extract_btn.configure(text=f"✓ EXTRACTED ({len(self.villages)} VILLAGES)")
            # Show village selection dialog instead of auto-enabling download
            self.root.after(100, self.open_village_selection_dialog)

            # Display village names in log
            self.add_log("─" * 50, "info")
            for i, village in enumerate(self.villages[:10], 1):
                self.add_log(f"{i}. {village['name']}", "info")
            if len(self.villages) > 10:
                self.add_log(f"... and {len(self.villages) - 10} more villages", "info")
            self.add_log("─" * 50, "info")

        except Exception as e:
            self.add_log(f"✗ Extraction error: {str(e)}", "error")
            self.add_log("", "info")
            self.add_log("═" * 50, "info")
            self.add_log("MANUAL NAVIGATION OPTION:", "warning")
            self.add_log("If auto-navigation failed, you can:", "info")
            self.add_log("1. Manually navigate in the browser to:", "info")
            self.add_log("   Register Entry → Register-VIII (Village War Siha)", "info")
            self.add_log("2. Once you're on the correct page", "info")
            self.add_log("3. Click 'RETRY EXTRACTION' button below", "info")
            self.add_log("═" * 50, "info")
            import traceback
            self.add_log(f"Technical details: {traceback.format_exc()}", "error")
            self.extract_btn.configure(state="normal", text="🔄 RETRY EXTRACTION")

    def start_download_thread(self):
        """Start download process"""
        thread = threading.Thread(target=self.download_villages, daemon=True)
        thread.start()

    def start_retry_thread(self):
        """Start retry process in background thread for ERROR villages"""
        thread = threading.Thread(target=self.retry_error_villages, daemon=True)
        thread.start()

    def _cleanup_orphaned_files_for_village(self, village_name):
        """
        Silently delete orphaned files for a specific village before retry.
        Only deletes files with generic download names (100% safe).
        """
        try:
            if not self.working_folder or not Path(self.working_folder).exists():
                return

            # Look for generic download files
            orphaned_patterns = [
                f"downloading*{village_name.lower()}*.xls",
                f"village-data*{village_name.lower()}*.xls",
                "downloading*.xls",
                "village-data*.xls",
                "temp*.xls"
            ]

            deleted_count = 0
            for pattern in orphaned_patterns:
                for file in Path(self.working_folder).glob(pattern):
                    try:
                        file.unlink()
                        deleted_count += 1
                        self.add_log(f"    Cleaned up orphaned file: {file.name}", "info")
                    except Exception as e:
                        # Log but don't fail
                        self.add_log(f"    Could not delete {file.name}: {e}", "warning")

            if deleted_count > 0:
                self.add_log(f"  ✓ Cleaned up {deleted_count} orphaned file(s)", "success")

        except Exception as e:
            # Silent failure - don't block retry
            self.add_log(f"  Warning: Cleanup failed: {e}", "warning")

    def _show_duplicate_warning_dialog(self):
        """
        Show interactive dialog for file cleanup before data processing.
        User can review and select files to delete.
        """
        try:
            orphaned, chrome_dupes, unexpected = detect_file_issues(
                self.working_folder,
                self.selected_villages if hasattr(self, 'selected_villages') else []
            )

            total_issues = len(orphaned) + len(chrome_dupes) + len(unexpected)

            if total_issues == 0:
                return  # No issues, proceed silently

            # Create dialog
            dialog = ctk.CTkToplevel(self.root)
            dialog.title("File Cleanup Recommended")
            dialog.geometry("800x600")
            dialog.configure(fg_color=DEEP_BASE)
            dialog.grab_set()

            # Header
            header = ctk.CTkLabel(
                dialog,
                text=f"🧹 FILE CLEANUP ASSISTANT\n({total_issues} potential issue(s) detected)",
                font=ctk.CTkFont(size=18, weight="bold"),
                text_color=WARNING_YELLOW
            )
            header.pack(pady=20)

            info = ctk.CTkLabel(
                dialog,
                text="Review files below and select which ones to delete.",
                font=ctk.CTkFont(size=12),
                text_color="#cccccc"
            )
            info.pack(pady=(0, 10))

            # Scrollable frame for file list
            scroll_frame = ctk.CTkScrollableFrame(
                dialog,
                fg_color=ACCENT_DARK,
                height=350
            )
            scroll_frame.pack(fill="both", expand=True, padx=20, pady=10)

            # Store checkbox variables
            checkbox_vars = {}

            # Add orphaned files (100% safe - pre-selected)
            if orphaned:
                section_label = ctk.CTkLabel(
                    scroll_frame,
                    text=f"🟢 SAFE TO DELETE ({len(orphaned)} files)",
                    font=ctk.CTkFont(size=14, weight="bold"),
                    text_color=SUCCESS_GREEN,
                    anchor="w"
                )
                section_label.pack(fill="x", pady=(5, 5))

                for file in orphaned:
                    var = ctk.BooleanVar(value=True)  # Pre-selected
                    checkbox_vars[str(file)] = var

                    cb = ctk.CTkCheckBox(
                        scroll_frame,
                        text=f"  {file.name} ({file.stat().st_size // 1024} KB)",
                        variable=var,
                        font=ctk.CTkFont(size=11),
                        text_color="#ffffff"
                    )
                    cb.pack(anchor="w", padx=20, pady=2)

            # Add Chrome duplicates (pre-selected)
            if chrome_dupes:
                section_label = ctk.CTkLabel(
                    scroll_frame,
                    text=f"🟢 CHROME DUPLICATES ({len(chrome_dupes)} files)",
                    font=ctk.CTkFont(size=14, weight="bold"),
                    text_color=SUCCESS_GREEN,
                    anchor="w"
                )
                section_label.pack(fill="x", pady=(15, 5))

                for file in chrome_dupes:
                    var = ctk.BooleanVar(value=True)  # Pre-selected
                    checkbox_vars[str(file)] = var

                    cb = ctk.CTkCheckBox(
                        scroll_frame,
                        text=f"  {file.name} ({file.stat().st_size // 1024} KB)",
                        variable=var,
                        font=ctk.CTkFont(size=11),
                        text_color="#ffffff"
                    )
                    cb.pack(anchor="w", padx=20, pady=2)

            # Add unexpected files (NOT pre-selected)
            if unexpected:
                section_label = ctk.CTkLabel(
                    scroll_frame,
                    text=f"🟡 PLEASE VERIFY ({len(unexpected)} files)",
                    font=ctk.CTkFont(size=14, weight="bold"),
                    text_color=WARNING_YELLOW,
                    anchor="w"
                )
                section_label.pack(fill="x", pady=(15, 5))

                for file in unexpected:
                    var = ctk.BooleanVar(value=False)  # NOT pre-selected
                    checkbox_vars[str(file)] = var

                    cb = ctk.CTkCheckBox(
                        scroll_frame,
                        text=f"  {file.name} ({file.stat().st_size // 1024} KB)",
                        variable=var,
                        font=ctk.CTkFont(size=11),
                        text_color="#ffffff"
                    )
                    cb.pack(anchor="w", padx=20, pady=2)

            # Buttons
            btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
            btn_frame.pack(fill="x", padx=20, pady=20)

            def delete_selected():
                """Delete all selected files"""
                deleted = 0
                failed = 0

                for file_path, var in checkbox_vars.items():
                    if var.get():  # If checkbox is checked
                        try:
                            Path(file_path).unlink()
                            deleted += 1
                            self.add_log(f"  ✓ Deleted: {Path(file_path).name}", "success")
                        except Exception as e:
                            failed += 1
                            self.add_log(f"  ✗ Failed to delete {Path(file_path).name}: {e}", "error")

                dialog.destroy()

                if deleted > 0:
                    messagebox.showinfo(
                        "Cleanup Complete",
                        f"Successfully deleted {deleted} file(s).\n"
                        f"{'Failed: ' + str(failed) if failed > 0 else ''}"
                    )

            def skip_cleanup():
                """Close dialog without deleting"""
                dialog.destroy()
                self.add_log("  ⏭️ File cleanup skipped by user", "info")

            delete_btn = ctk.CTkButton(
                btn_frame,
                text=f"DELETE SELECTED",
                command=delete_selected,
                fg_color=ERROR_RED,
                hover_color="#cc0000",
                font=ctk.CTkFont(size=14, weight="bold"),
                height=40
            )
            delete_btn.pack(side="left", expand=True, fill="x", padx=5)

            skip_btn = ctk.CTkButton(
                btn_frame,
                text="SKIP (KEEP ALL FILES)",
                command=skip_cleanup,
                fg_color="#555555",
                hover_color="#666666",
                font=ctk.CTkFont(size=14, weight="bold"),
                height=40
            )
            skip_btn.pack(side="right", expand=True, fill="x", padx=5)

        except Exception as e:
            self.add_log(f"  Warning: Could not show cleanup dialog: {e}", "warning")
            # Continue without cleanup

    def export_village_mapping_pdf(self):
        """Export village mapping data to Excel for Odia-safe display."""
        try:
            if not self.village_mapping or len(self.village_mapping) == 0:
                return

            output_folder = self.get_generated_output_folder() or self.working_folder
            excel_file = output_folder / "Village_Mapping_Report.xlsx"
            rows = []
            for idx, (original, mapped) in enumerate(self.village_mapping.items(), 1):
                rows.append({
                    "#": idx,
                    "Original Name": str(original),
                    "Mapped To": str(mapped),
                    "Status": "Mapped"
                })

            with pd.ExcelWriter(excel_file, engine="openpyxl") as writer:
                pd.DataFrame([{
                    "Generated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "Total Mappings": len(self.village_mapping),
                    "Financial Year": self.financial_year if hasattr(self, 'financial_year') else "N/A"
                }]).to_excel(writer, index=False, sheet_name="Summary")
                pd.DataFrame(rows).to_excel(writer, index=False, sheet_name="Village Mapping")

            self.add_log(f"  ✓ Village mapping Excel exported: {excel_file.name}", "success")
            return
            if not REPORTLAB_AVAILABLE:
                self.add_log("  ℹ️ ReportLab not installed - skipping PDF export", "info")
                return

            if not self.village_mapping or len(self.village_mapping) == 0:
                # No mapping data, skip silently
                return

            # Legacy PDF path kept in generated-output folder if this fallback is ever re-enabled.
            output_folder = self.get_generated_output_folder() or self.working_folder
            pdf_file = output_folder / "Village_Mapping_Report.pdf"
            doc = SimpleDocTemplate(str(pdf_file), pagesize=A4)
            elements = []

            # Styles
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=18,
                textColor=colors.HexColor('#1C2B4B'),
                spaceAfter=30,
                alignment=1  # Center
            )

            # Title
            title = Paragraph("VILLAGE NAME MAPPING REPORT", title_style)
            elements.append(title)
            elements.append(Spacer(1, 0.3*inch))

            # Info section
            info_text = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br/>"
            info_text += f"Total Mappings: {len(self.village_mapping)}<br/>"
            info_text += f"Financial Year: {self.financial_year if hasattr(self, 'financial_year') else 'N/A'}<br/>"
            info_para = Paragraph(info_text, styles['Normal'])
            elements.append(info_para)
            elements.append(Spacer(1, 0.3*inch))

            # Table data
            table_data = [['#', 'Original Name', 'Mapped To', 'Status']]

            for idx, (original, mapped) in enumerate(self.village_mapping.items(), 1):
                table_data.append([
                    str(idx),
                    str(original).title(),
                    str(mapped).title(),
                    '✓ Mapped'
                ])

            # Create table
            table = Table(table_data, colWidths=[0.5*inch, 2.5*inch, 2.5*inch, 1*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4A90E2')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), UNICODE_FONT_BOLD),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTNAME', (0, 1), (-1, -1), UNICODE_FONT_REGULAR),
                ('FONTSIZE', (0, 1), (-1, -1), 10),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
            ]))

            elements.append(table)

            # Build PDF
            doc.build(elements)
            self.add_log(f"  ✓ Village mapping PDF exported: {pdf_file.name}", "success")

        except Exception as e:
            self.add_log(f"  Warning: Could not export village mapping Excel: {e}", "warning")

    def export_download_log_pdf(self):
        """Export download log to Excel for Odia-safe display."""
        try:
            if not self.village_statuses or len(self.village_statuses) == 0:
                return

            total = len(self.village_statuses)
            success = sum(1 for v in self.village_statuses.values() if v.status == "SUCCESS")
            no_records = sum(1 for v in self.village_statuses.values() if v.status == "NO_RECORDS")
            errors = sum(1 for v in self.village_statuses.values() if v.status == "ERROR")
            pending = sum(1 for v in self.village_statuses.values() if v.status == "PENDING")

            rows = []
            for idx, (value, status_obj) in enumerate(self.village_statuses.items(), 1):
                rows.append({
                    "#": idx,
                    "Village Name": status_obj.name,
                    "Status": status_obj.status,
                    "Records": status_obj.records if status_obj.records else "",
                    "Error Message": status_obj.error_msg or ""
                })

            output_folder = self.get_generated_output_folder() or self.working_folder
            excel_file = output_folder / "Download_Log_Report.xlsx"
            with pd.ExcelWriter(excel_file, engine="openpyxl") as writer:
                pd.DataFrame([{
                    "Generated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "Financial Year": self.financial_year if hasattr(self, 'financial_year') else "N/A",
                    "Date Range": f"{self.from_date if hasattr(self, 'from_date') else 'N/A'} to {self.to_date if hasattr(self, 'to_date') else 'N/A'}",
                    "Total Villages": total,
                    "Successful": success,
                    "No Records": no_records,
                    "Errors": errors,
                    "Pending": pending
                }]).to_excel(writer, index=False, sheet_name="Summary")
                pd.DataFrame(rows).to_excel(writer, index=False, sheet_name="Download Log")

            self.add_log(f"  ✓ Download log Excel exported: {excel_file.name}", "success")
            return
            if not REPORTLAB_AVAILABLE:
                self.add_log("  ℹ️ ReportLab not installed - skipping PDF export", "info")
                return

            if not self.village_statuses or len(self.village_statuses) == 0:
                # No download data, skip silently
                return

            # Legacy PDF path kept in generated-output folder if this fallback is ever re-enabled.
            output_folder = self.get_generated_output_folder() or self.working_folder
            pdf_file = output_folder / "Download_Log_Report.pdf"
            doc = SimpleDocTemplate(str(pdf_file), pagesize=A4)
            elements = []

            # Styles
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=18,
                textColor=colors.HexColor('#1C2B4B'),
                spaceAfter=30,
                alignment=1  # Center
            )

            # Title
            title = Paragraph("VILLAGE DOWNLOAD LOG REPORT", title_style)
            elements.append(title)
            elements.append(Spacer(1, 0.3*inch))

            # Calculate statistics
            total = len(self.village_statuses)
            success = sum(1 for v in self.village_statuses.values() if v.status == "SUCCESS")
            no_records = sum(1 for v in self.village_statuses.values() if v.status == "NO_RECORDS")
            errors = sum(1 for v in self.village_statuses.values() if v.status == "ERROR")
            pending = sum(1 for v in self.village_statuses.values() if v.status == "PENDING")

            # Info section
            info_text = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br/>"
            info_text += f"Financial Year: {self.financial_year if hasattr(self, 'financial_year') else 'N/A'}<br/>"
            info_text += f"Date Range: {self.from_date if hasattr(self, 'from_date') else 'N/A'} to {self.to_date if hasattr(self, 'to_date') else 'N/A'}<br/>"
            info_text += f"<br/><b>Summary:</b><br/>"
            info_text += f"Total Villages: {total}<br/>"
            info_text += f"✓ Successful: {success}<br/>"
            info_text += f"! No Records: {no_records}<br/>"
            info_text += f"✗ Errors: {errors}<br/>"
            info_text += f"⏳ Pending: {pending}<br/>"
            info_para = Paragraph(info_text, styles['Normal'])
            elements.append(info_para)
            elements.append(Spacer(1, 0.3*inch))

            # Table data
            table_data = [['#', 'Village Name', 'Status', 'Records', 'Error Message']]

            for idx, (value, status_obj) in enumerate(self.village_statuses.items(), 1):
                # Status symbol
                if status_obj.status == "SUCCESS":
                    status_symbol = "✓ SUCCESS"
                    status_color = colors.green
                elif status_obj.status == "NO_RECORDS":
                    status_symbol = "! NO DATA"
                    status_color = colors.orange
                elif status_obj.status == "ERROR":
                    status_symbol = "✗ ERROR"
                    status_color = colors.red
                else:
                    status_symbol = "⏳ PENDING"
                    status_color = colors.grey

                # Error message (truncate if too long)
                error_msg = status_obj.error_msg or "-"
                if len(error_msg) > 50:
                    error_msg = error_msg[:47] + "..."

                table_data.append([
                    str(idx),
                    status_obj.name,
                    status_symbol,
                    str(status_obj.records) if status_obj.records else "-",
                    error_msg
                ])

            # Create table
            table = Table(table_data, colWidths=[0.4*inch, 2*inch, 1.2*inch, 0.8*inch, 2.1*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4A90E2')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), UNICODE_FONT_BOLD),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTNAME', (0, 1), (-1, -1), UNICODE_FONT_REGULAR),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
            ]))

            elements.append(table)

            # Build PDF
            doc.build(elements)
            self.add_log(f"  ✓ Download log PDF exported: {pdf_file.name}", "success")

        except Exception as e:
            self.add_log(f"  Warning: Could not export download log Excel: {e}", "warning")

    def export_deposit_dates_pdf(self):
        """Export all configured deposit dates to PDF"""
        try:
            if not REPORTLAB_AVAILABLE:
                self.add_log("  ℹ️ ReportLab not installed - skipping PDF export", "info")
                return

            if not self.deposit_periods or len(self.deposit_periods) == 0:
                # No deposit dates configured, skip silently
                return

            # Create PDF file
            output_folder = self.get_generated_output_folder() or self.working_folder
            pdf_file = output_folder / "Deposit_Dates_Report.pdf"
            doc = SimpleDocTemplate(str(pdf_file), pagesize=A4)
            elements = []

            # Styles
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=18,
                textColor=colors.HexColor('#1C2B4B'),
                spaceAfter=30,
                alignment=1  # Center
            )

            # Title
            title = Paragraph("DEPOSIT DATES REPORT", title_style)
            elements.append(title)
            elements.append(Spacer(1, 0.3*inch))

            # Info section
            info_text = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br/>"
            info_text += f"Financial Year: {self.financial_year if hasattr(self, 'financial_year') else 'N/A'}<br/>"
            info_text += f"Total Deposit Periods: {len(self.deposit_periods)}<br/>"
            info_para = Paragraph(info_text, styles['Normal'])
            elements.append(info_para)
            elements.append(Spacer(1, 0.3*inch))

            # Table data
            table_data = [['#', 'Deposit Date', 'Status']]

            for idx, date_str in enumerate(self.deposit_periods, 1):
                # deposit_periods is a list of strings in YYYY-MM-DD format
                # Convert to DD-MM-YYYY for display
                try:
                    if isinstance(date_str, str) and '-' in date_str:
                        parts = date_str.split('-')
                        if len(parts) == 3:
                            # YYYY-MM-DD → DD-MM-YYYY
                            display_date = f"{parts[2]}-{parts[1]}-{parts[0]}"
                        else:
                            display_date = date_str
                    else:
                        display_date = str(date_str)
                except:
                    display_date = str(date_str)

                table_data.append([
                    str(idx),
                    display_date,
                    '✓ Configured'
                ])

            # Create table
            table = Table(table_data, colWidths=[0.8*inch, 2.5*inch, 2*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4A90E2')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), UNICODE_FONT_BOLD),
                ('FONTSIZE', (0, 0), (-1, 0), 11),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTNAME', (0, 1), (-1, -1), UNICODE_FONT_REGULAR),
                ('FONTSIZE', (0, 1), (-1, -1), 10),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
            ]))

            elements.append(table)

            # Build PDF
            doc.build(elements)
            self.add_log(f"  ✓ Deposit dates PDF exported: {pdf_file.name}", "success")

        except Exception as e:
            self.add_log(f"  Warning: Could not export deposit dates PDF: {e}", "warning")

    def retry_error_villages(self):
        """
        Gets a list of only the villages that failed and runs the download loop on them.
        """
        try:
            self.download_btn.configure(state="disabled", text="⏳ RETRYING ERRORS...")
            self.add_log("="*60, "info")
            self.add_log("STARTING RETRY FOR FAILED VILLAGES", "warning")
            self.add_log("="*60, "info")

            # --- This is the key logic ---
            villages_to_retry = []
            for status_obj in self.village_statuses.values():
                # Find all villages marked as ERROR
                if status_obj.status == "ERROR":
                    villages_to_retry.append({'name': status_obj.name, 'value': status_obj.value})
            # --- End of key logic ---

            if not villages_to_retry:
                self.add_log("No errors found to retry.", "success")
                self.download_btn.configure(text="✓ ALL DOWNLOADS COMPLETE", state="disabled")
                # Enable next step if it wasn't already
                self.offline_btn.configure(state="normal")
                self.skip_upload_btn.configure(state="normal")
                return

            self.add_log(f"Found {len(villages_to_retry)} villages to retry:", "info")
            for v in villages_to_retry[:10]:
                self.add_log(f"  - {v['name']}", "info")

            # Ask user if they want to retry
            response = messagebox.askyesnocancel(
                "Retry Failed Downloads?",
                f"Found {len(villages_to_retry)} villages with errors:\n\n"
                f"{', '.join([v['name'] for v in villages_to_retry[:5]])}"
                f"{'...' if len(villages_to_retry) > 5 else ''}\n\n"
                f"• YES: Retry download\n"
                f"• NO: Skip retry and proceed to next step\n"
                f"• CANCEL: Cancel operation",
                icon='question'
            )

            if response is None:  # CANCEL clicked
                self.add_log("Retry cancelled by user", "warning")
                self.download_btn.configure(
                    text="🔄 RETRY AVAILABLE",
                    command=self.start_retry_thread,
                    state="normal",
                    fg_color=WARNING_YELLOW,
                    text_color="black"
                )
                return

            elif response is False:  # NO clicked (Skip)
                self.add_log("Retry skipped by user - proceeding to next step", "warning")
                self.download_btn.configure(text="⏭️ RETRY SKIPPED", state="disabled")
                # Enable next step
                self.offline_btn.configure(state="normal")
                self.skip_upload_btn.configure(state="normal")
                return

            # If YES clicked, continue with retry logic
            self.add_log("User confirmed retry - starting download...", "info")

            # Enable sleep prevention during retry downloads
            prevent_sleep(enable=True)
            self.add_log("🛡️ Sleep prevention ENABLED - computer will stay awake during downloads", "info")

            # Clean up orphaned files before retry (silent, 100% safe)
            self.add_log("🧹 Cleaning up orphaned files before retry...", "info")
            for v in villages_to_retry:
                self._cleanup_orphaned_files_for_village(v['name'])

            # Reset status of these villages to PENDING so the loop will process them
            for v in villages_to_retry:
                if v['value'] in self.village_statuses:
                    self.village_statuses[v['value']].status = "PENDING"
                    self.village_statuses[v['value']].error_msg = None

            # Get count of already completed ones (for the progress bar)
            initial_completed = sum(1 for v in self.village_statuses.values() if v.status == "SUCCESS" or v.status == "NO_RECORDS")

            # Call the same generic loop
            self._run_download_loop(villages_to_retry, initial_completed)

        except Exception as e:
            self.add_log(f"✗ Critical Retry error: {str(e)}", "error")
            import traceback
            self.add_log(traceback.format_exc(), "error")
            self.download_btn.configure(
                text=f"🔄 RETRY FAILED",
                command=self.start_retry_thread, # Keep retry command
                state="normal",
                fg_color=ERROR_RED,
                text_color="white"
            )

    def download_villages(self):
        """Download villages - redirects to enhanced version with resume"""
        self.download_villages_with_resume()

    def download_single_village(self, village):
        """Download data for a single village"""
        try:
            time.sleep(2)  # Polite delay

            # Convert date format from DD-MM-YYYY to various portal formats
            from_date_parts = self.from_date.split('-')
            to_date_parts = self.to_date.split('-')

            # Try multiple date formats that portals commonly accept
            # Format 1: DD/MM/YYYY (most common)
            from_date_format1 = f"{from_date_parts[0]}/{from_date_parts[1]}/{from_date_parts[2]}"
            to_date_format1 = f"{to_date_parts[0]}/{to_date_parts[1]}/{to_date_parts[2]}"

            # Format 2: MM/DD/YYYY (US format)
            from_date_format2 = f"{from_date_parts[1]}/{from_date_parts[0]}/{from_date_parts[2]}"
            to_date_format2 = f"{to_date_parts[1]}/{to_date_parts[0]}/{to_date_parts[2]}"

            # Format 3: DD-MM-YYYY (with dashes)
            from_date_format3 = self.from_date
            to_date_format3 = self.to_date

            # We'll try these in order
            from_date_portal = from_date_format1
            to_date_portal = to_date_format1

            # Step 1: Select Financial Year - resilient selector lookup
            fy_dropdown = self.find_portal_element("financial_year", timeout=10)
            fy_select = Select(fy_dropdown)

            # Try multiple ways to select FY
            fy_selected = False

            # Method 1: Exact match
            try:
                fy_select.select_by_visible_text(self.financial_year)
                fy_selected = True
            except:
                pass

            # Method 2: Partial match (e.g., user enters "2025-2026", portal has "2025-26")
            if not fy_selected:
                try:
                    for option in fy_select.options:
                        if self.financial_year.split('-')[0] in option.text:  # Match year
                            fy_select.select_by_visible_text(option.text)
                            self.add_log(f"    Selected FY: {option.text}", "info")
                            fy_selected = True
                            break
                except:
                    pass

            # Method 3: Select by index (if user entered something like "1" or "2")
            if not fy_selected:
                try:
                    fy_select.select_by_index(int(self.financial_year))
                    fy_selected = True
                except:
                    pass

            if not fy_selected:
                # List available options for user
                options_text = [opt.text for opt in fy_select.options]
                self.add_log(f"    Available FY options: {', '.join(options_text)}", "warning")
                raise Exception(f"Could not select FY: {self.financial_year}")

            time.sleep(1)

            # Step 2: Select Village - resilient selector lookup
            village_dropdown = self.find_portal_element("village_dropdown", timeout=10)
            Select(village_dropdown).select_by_value(village['value'])
            time.sleep(2)

            # Step 3: Enter From Date - SMART DATEPICKER HANDLING
            from_date_input = self.find_portal_element("from_date", timeout=10)
            date_set = False

            # Try Format 1: DD/MM/YYYY with JavaScript
            if not date_set:
                try:
                    self.driver.execute_script(f"arguments[0].value = '{from_date_format1}';", from_date_input)
                    self.driver.execute_script("arguments[0].dispatchEvent(new Event('change'));", from_date_input)
                    # Check if value was set
                    if from_date_input.get_attribute('value'):
                        date_set = True
                        self.add_log(f"    From Date: {from_date_format1}", "info")
                except:
                    pass

            # Try Format 2: MM/DD/YYYY
            if not date_set:
                try:
                    self.driver.execute_script(f"arguments[0].value = '{from_date_format2}';", from_date_input)
                    self.driver.execute_script("arguments[0].dispatchEvent(new Event('change'));", from_date_input)
                    if from_date_input.get_attribute('value'):
                        date_set = True
                        self.add_log(f"    From Date: {from_date_format2}", "info")
                except:
                    pass

            # Try Format 3: Send keys
            if not date_set:
                try:
                    from_date_input.click()
                    time.sleep(0.3)
                    from_date_input.clear()
                    from_date_input.send_keys(from_date_format1)
                    # Click outside to close datepicker
                    self.driver.find_element(By.TAG_NAME, 'body').click()
                    date_set = True
                except:
                    pass

            if not date_set:
                self.add_log(f"    Warning: Could not set From Date, continuing...", "warning")

            time.sleep(1)

            # Step 4: Enter To Date - SMART DATEPICKER HANDLING
            to_date_input = self.find_portal_element("to_date", timeout=10)
            date_set = False

            # Try Format 1: DD/MM/YYYY with JavaScript
            if not date_set:
                try:
                    self.driver.execute_script(f"arguments[0].value = '{to_date_format1}';", to_date_input)
                    self.driver.execute_script("arguments[0].dispatchEvent(new Event('change'));", to_date_input)
                    if to_date_input.get_attribute('value'):
                        date_set = True
                        self.add_log(f"    To Date: {to_date_format1}", "info")
                except:
                    pass

            # Try Format 2: MM/DD/YYYY
            if not date_set:
                try:
                    self.driver.execute_script(f"arguments[0].value = '{to_date_format2}';", to_date_input)
                    self.driver.execute_script("arguments[0].dispatchEvent(new Event('change'));", to_date_input)
                    if to_date_input.get_attribute('value'):
                        date_set = True
                        self.add_log(f"    To Date: {to_date_format2}", "info")
                except:
                    pass

            # Try Format 3: Send keys
            if not date_set:
                try:
                    to_date_input.click()
                    time.sleep(0.3)
                    to_date_input.clear()
                    to_date_input.send_keys(to_date_format1)
                    # Click outside to close datepicker
                    self.driver.find_element(By.TAG_NAME, 'body').click()
                    date_set = True
                except:
                    pass

            if not date_set:
                self.add_log(f"    Warning: Could not set To Date, continuing...", "warning")

            time.sleep(1)

            # Step 5: CRITICAL - Select OFFLINE radio button
            self.click_portal_element("offline_radio", timeout=10)
            time.sleep(1)

            # Step 6: Click View Report
            self.click_portal_element("view_report_button", timeout=10)

            # CRITICAL: Give portal JavaScript 3 seconds to validate/format dates before SQL query
            time.sleep(3)

            # Step 6.5: Wait intelligently for page to load (2-90 seconds)
            self.add_log(f"    ⏱️ Waiting for page to load (intelligent wait: max 90 seconds)...", "info")
            try:
                WebDriverWait(self.driver, 90).until(
                    lambda d: (
                        len(self.find_portal_elements("no_records")) > 0 or
                        len(self.find_portal_elements("excel_button")) > 0 or
                        len(self.find_portal_elements("data_table")) > 0
                    )
                )
                self.add_log(f"    Page loaded successfully", "info")
            except Exception as wait_error:
                self.add_log(f"    Wait timeout: {wait_error}", "warning")

            # Step 7: Check for NO RECORDS FOUND
            try:
                no_records_elem = self.find_portal_element("no_records", timeout=2)
                if no_records_elem.is_displayed():
                    self.add_log(f"    Portal says: NO RECORDS FOUND", "warning")
                    return "NO_RECORDS"
            except Exception:
                pass  # No "NO RECORDS" message found, continue

            # Step 8: Check if data table exists
            try:
                data_table = self.find_portal_element("data_table", timeout=3)
                if data_table.is_displayed():
                    # Data exists, proceed to download
                    self.add_log(f"    Data found, downloading Excel...", "info")

                    # Step 9: Click Excel download button - CORRECT XPATH
                    time.sleep(2)

                    # RECORD TIME BEFORE DOWNLOAD (for time-based matching)
                    download_start_time = time.time()

                    self.click_portal_element("excel_button", timeout=10)
                    self.add_log(f"    Download started at {download_start_time:.2f}", "info")

                    # Wait for download to complete (ADAPTIVE FILE SIZE MONITORING)
                    self.add_log(f"    ⏳ Downloading file (max timeout: 150 seconds)...", "info")
                    downloaded_file = None
                    last_file_size = 0
                    no_growth_count = 0

                    for attempt in range(300):  # Max 150 seconds (300 × 0.5s)
                        time.sleep(0.5)  # Check every 0.5 seconds for faster detection

                        # Find file that was created AFTER our download click
                        for file_path in self.working_folder.glob("*.xls*"):
                            file_modified_time = file_path.stat().st_mtime

                            # File created AFTER we clicked download?
                            if file_modified_time >= download_start_time:
                                try:
                                    current_size = file_path.stat().st_size

                                    # File is growing?
                                    if current_size > last_file_size:
                                        last_file_size = current_size
                                        no_growth_count = 0
                                        # Log progress every 2 seconds (4 checks)
                                        if attempt % 4 == 0:
                                            self.add_log(f"    Downloading... {current_size/1024:.1f} KB", "info")
                                    else:
                                        no_growth_count += 1

                                    # File stopped growing for 3 seconds (6 checks)? Download complete!
                                    if current_size > 0 and no_growth_count >= 6:
                                        downloaded_file = file_path
                                        self.add_log(f"    ✓ Download complete: {current_size/1024:.1f} KB", "success")
                                        break
                                except:
                                    pass  # File might be locked, try next iteration

                        if downloaded_file:
                            break

                    # Step 10: Rename downloaded file IN PLACE
                    if downloaded_file:
                        # Determine extension from downloaded file
                        file_extension = downloaded_file.suffix  # .xls or .xlsx
                        new_filename = f"{village['name']}{file_extension}"
                        new_path = self.working_folder / new_filename

                        try:
                            # Rename in the SAME folder (no moving!)
                            os.rename(downloaded_file, new_path)
                            self.add_log(f"    Renamed: {downloaded_file.name} → {new_filename}", "success")
                            self.village_statuses[village['value']].file_path = str(new_path)
                            return "SUCCESS"
                        except Exception as rename_error:
                            self.add_log(f"    Rename failed: {rename_error}", "warning")
                            self.add_log(f"    File saved as: {downloaded_file.name}", "warning")
                            return "SUCCESS"
                    else:
                        self.add_log(f"    Download file not found after 90 seconds", "warning")
                        return "ERROR"

            except Exception:
                # No table found either
                self.add_log(f"    No data table found", "warning")
                self.save_debug_page(f"debug_page_download_{village['value']}.html")
                return "NO_RECORDS"

        except Exception as e:
            self.add_log(f"    Error: {str(e)}", "error")
            self.save_debug_page(f"debug_page_error_{village['value']}.html")
            return "ERROR"

    def get_latest_download(self):
        """Get the most recently downloaded file from configured download folder"""
        try:
            # Use the download folder configured in Chrome settings
            if not hasattr(self, 'download_folder'):
                # Fallback to default Downloads folder if not configured
                download_folder = Path.home() / "Downloads"
            else:
                download_folder = self.download_folder

            files = list(download_folder.glob("*.xlsx"))

            if not files:
                return None

            # Get most recent file
            latest_file = max(files, key=lambda x: x.stat().st_mtime)

            # Check if it was downloaded in last 30 seconds
            if time.time() - latest_file.stat().st_mtime < 30:
                return latest_file

            return None
        except Exception as e:
            self.add_log(f"    Error finding downloaded file: {str(e)}", "warning")
            return None

    def upload_existing_portal_files(self):
        """Allow user to upload existing downloaded portal files"""
        try:
            # Ask user to select folder with .xls files
            folder = filedialog.askdirectory(
                title="Select folder containing downloaded .xls files",
                initialdir=os.getcwd()
            )

            if not folder:
                return  # User cancelled

            # Validate folder has .xls files
            xls_files = [f for f in os.listdir(folder) if f.endswith('.xls')]

            if not xls_files:
                messagebox.showerror(
                    "No Files Found",
                    "No .xls files found in selected folder.\n\n"
                    "Please select a folder with portal download files."
                )
                return

            self.add_log(f"\n📁 Selected folder: {folder}", "info")
            self.add_log(f"   Found {len(xls_files)} .xls files", "success")

            # Set as portal folder AND working folder (so village mapping can read from it)
            self.portal_folder = Path(folder)
            self.working_folder = Path(folder)

            # Extract village names from filenames
            self.all_villages_list = []
            for filename in xls_files:
                village_name = os.path.splitext(filename)[0].strip().title()
                self.all_villages_list.append(village_name)
                self.add_log(f"   • {village_name}", "info")

            # Mark all as "uploaded" (equivalent to downloaded)
            self.selected_villages = [
                {'name': v, 'value': v} for v in self.all_villages_list
            ]

            # Initialize village status for each
            for village_data in self.selected_villages:
                self.village_statuses[village_data['value']] = VillageStatus(
                    village_data['name'],
                    village_data['value']
                )
                self.village_statuses[village_data['value']].status = "SUCCESS"

            # Update status
            self.progress_label.configure(
                text=f"✓ Uploaded {len(xls_files)} portal files"
            )

            # Log completion
            self.add_log(f"\n✓ Portal files loaded successfully!", "success")
            self.add_log(f"   Total files: {len(xls_files)}", "info")
            self.add_log(f"   Ready for next step", "info")

            # Update status label
            self.login_status_label.configure(
                text=f"✓ {len(xls_files)} portal files uploaded successfully",
                text_color=SUCCESS_GREEN
            )

            # Disable both input buttons (choice made)
            self.launch_btn.configure(state="disabled")
            self.upload_portal_btn_main.configure(
                state="disabled",
                text="✓ FILES UPLOADED"
            )

            # Disable parameters section (not needed for upload flow)
            self.fy_entry.configure(state="disabled")
            self.from_date_entry.configure(state="disabled")
            self.to_date_entry.configure(state="disabled")
            self.confirm_params_btn.configure(state="disabled")

            # Disable extraction section (not needed for upload flow)
            self.extract_btn.configure(state="disabled")
            self.download_btn.configure(state="disabled")

            # Enable offline upload and skip button
            self.offline_btn.configure(state="normal")
            self.skip_upload_btn.configure(state="normal")

        except Exception as e:
            self.add_log(f"✗ Error loading portal files: {str(e)}", "error")
            import traceback
            self.add_log(traceback.format_exc(), "error")
            messagebox.showerror("Upload Error", f"Failed to load portal files:\n\n{str(e)}")

    def read_portal_download(self, file_path):
        """Read portal download Excel file with 3-row headers

        Portal files have structure:
        Row 0: Main categories (Sl No., Payment Date, Rent, Cess, etc.)
        Row 1: Sub-categories (CBWR, FWR under Water Rate)
        Row 2: Column names (Arr, curr, interest, Total)

        Returns: DataFrame with standardized column names
        """
        try:
            # Read first 3 rows to parse headers
            df_headers = pd.read_excel(file_path, header=None, nrows=3)

            row0 = df_headers.iloc[0]  # Main categories
            row1 = df_headers.iloc[1]  # Sub-categories
            row2 = df_headers.iloc[2]  # Column names

            # Forward-fill merged cells (when a cell is merged, only first cell has value)
            # This is critical for handling merged cells in Excel!
            row0 = row0.ffill().fillna('')
            row1 = row1.ffill().fillna('')
            row2 = row2.fillna('')

            # Build combined column names
            columns = []
            for i in range(len(row0)):
                main = str(row0[i]).strip()
                sub = str(row1[i]).strip()
                col = str(row2[i]).strip()

                # Combine levels to create unique column names
                if main and sub and col:
                    # All three levels present
                    combined = f"{main} {sub} {col}"
                elif main and col:
                    # Main + column (skip empty sub)
                    combined = f"{main} {col}"
                elif sub and col:
                    # Sub + column (skip empty main)
                    combined = f"{sub} {col}"
                elif main and sub:
                    # Main + sub (no specific column)
                    combined = f"{main} {sub}"
                elif main:
                    # Only main category
                    combined = main
                elif sub:
                    # Only sub category
                    combined = sub
                elif col:
                    # Only column name
                    combined = col
                else:
                    # All empty - create placeholder
                    combined = f"Column_{i}"

                columns.append(combined)

            # Read data (skip first 3 header rows)
            df_data = pd.read_excel(file_path, header=None, skiprows=3)
            df_data.columns = columns

            # Map to standard names expected by output generators
            column_mapping = {
                'Sl No.': 'Sl No.',
                'Payment Date': 'Payment Date',
                'Receipt Number': 'Receipt Number',
                'Khatiyan': 'Khatiyan',
                # Rent columns
                'Rent Arr': 'RENT ARREAR',
                'Rent curr': 'RENT CURRENT',
                'Rent interest': 'RENT INTEREST',
                'Rent Interest': 'RENT INTEREST',
                'Rent Total': 'RENT TOTAL',
                # Cess columns
                'Cess Arr': 'CESS ARREAR',
                'Cess curr': 'CESS CURRENT',
                'Cess interest': 'CESS INTEREST',
                'Cess Interest': 'CESS INTEREST',
                'Cess Total': 'CESS TOTAL',
                # Ncess columns
                'Ncess Arr': 'NCESS ARREAR',
                'Ncess curr': 'NCESS CURRENT',
                'Ncess interest': 'NCESS INTEREST',
                'Ncess Interest': 'NCESS INTEREST',
                'Ncess Total': 'NCESS TOTAL',
                # CBWR columns (with and without "Water Rate" prefix)
                'CBWR Arr': 'CBWR ARREAR',
                'CBWR curr': 'CBWR CURRENT',
                'CBWR Interest': 'CBWR INTEREST',
                'CBWR interest': 'CBWR INTEREST',
                'Water Rate CBWR Arr': 'CBWR ARREAR',
                'Water Rate CBWR curr': 'CBWR CURRENT',
                'Water Rate CBWR Interest': 'CBWR INTEREST',
                'Water Rate CBWR interest': 'CBWR INTEREST',
                # FWR columns (with and without "Water Rate" prefix)
                'FWR Arr': 'FWR ARREAR',
                'FWR curr': 'FWR CURRENT',
                'FWR Interest': 'FWR INTEREST',
                'FWR interest': 'FWR INTEREST',
                'Water Rate FWR Arr': 'FWR ARREAR',
                'Water Rate FWR curr': 'FWR CURRENT',
                'Water Rate FWR Interest': 'FWR INTEREST',
                'Water Rate FWR interest': 'FWR INTEREST',
                'Water Rate FWR Total': 'WATER RATE TOTAL',
                # Grand Total columns
                'Water Rate Total': 'WATER RATE TOTAL',
                'Grand Total': 'Grand Total',
                'Grand Total FWR': 'Grand Total'
            }

            # Rename columns
            df_data.rename(columns=column_mapping, inplace=True)

            # Add Village column from filename (village name is the filename without extension)
            village_name = Path(file_path).stem
            df_data['Village'] = village_name

            # Remove rows where all important columns are NaN (empty rows)
            df_data = df_data.dropna(how='all', subset=['Payment Date', 'Receipt Number', 'Khatiyan'])

            return df_data

        except Exception as e:
            self.add_log(f"  ✗ Error reading {Path(file_path).name}: {str(e)}", "error")
            return None

    def consolidate_all_data(self):
        """Consolidate portal downloads + offline uploads

        Steps:
        1. Read all portal downloads (with multi-row header parsing)
        2. Read all offline uploads
        3. Combine them
        4. Fill missing columns with 0
        5. Calculate derived columns
        6. Apply village name mapping
        7. Apply date standardization
        8. Return consolidated DataFrame
        """
        try:
            self.add_log("\n📊 Consolidating all data...", "info")

            all_dataframes = []

            # ========== Step 1: Read Portal Downloads ==========
            if self.working_folder and self.working_folder.exists():
                portal_files = list(self.working_folder.glob("*.xls*"))
                self.add_log(f"  Reading {len(portal_files)} portal download file(s)...", "info")

                for file in portal_files:
                    df = self.read_portal_download(file)
                    if df is not None and len(df) > 0:
                        all_dataframes.append(df)
                        self.add_log(f"    ✓ {file.name}: {len(df)} records", "success")

            # ========== Step 2: Read Offline Uploads ==========
            if self.offline_data:
                self.add_log(f"  Reading {len(self.offline_data)} offline file(s)...", "info")
                for i, df in enumerate(self.offline_data, 1):
                    # Offline files should already have proper column names
                    # Just need to ensure they match our expected format
                    df_copy = df.copy()

                    # Count valid rows (exclude header/blank rows)
                    valid_rows = df_copy[df_copy['Village'].notna() & (df_copy['Village'] != 'Village')]

                    if len(valid_rows) > 0:
                        all_dataframes.append(valid_rows)
                        self.add_log(f"    ✓ Offline file {i}: {len(valid_rows)} records", "success")

            if not all_dataframes:
                self.add_log("  ✗ No data found to consolidate!", "error")
                return None

            # ========== Step 3: Combine All Data ==========
            self.add_log(f"\n  Combining {len(all_dataframes)} dataset(s)...", "info")
            combined_df = pd.concat(all_dataframes, ignore_index=True)
            self.add_log(f"  Combined total: {len(combined_df)} records", "success")

            # ========== Step 4: Fill Missing Columns ==========
            # Define all expected columns
            expected_columns = [
                'Sl No.', 'Village', 'Payment Date', 'Receipt Number', 'Khatiyan',
                'RENT ARREAR', 'RENT CURRENT', 'RENT INTEREST', 'RENT TOTAL',
                'CESS ARREAR', 'CESS CURRENT', 'CESS INTEREST', 'CESS TOTAL',
                'NCESS ARREAR', 'NCESS CURRENT', 'NCESS INTEREST', 'NCESS TOTAL',
                'CBWR ARREAR', 'CBWR CURRENT', 'CBWR INTEREST',
                'FWR ARREAR', 'FWR CURRENT', 'FWR INTEREST',
                'MR ARREAR', 'MR CURRENT',
                'LR INTREST', 'CESS INTREST',
                'DFEES', 'OTHERS',
                'WATER RATE TOTAL', 'Grand Total'
            ]

            # Add missing columns with 0
            for col in expected_columns:
                if col not in combined_df.columns:
                    combined_df[col] = 0

            # ========== Step 5: Calculate Derived Columns ==========

            # LR INTREST = Rent Interest + CBWR Interest + FWR Interest
            # Only calculate if not already present from offline data
            if 'LR INTREST' not in combined_df.columns or combined_df['LR INTREST'].isna().all():
                combined_df['LR INTREST'] = (
                    combined_df['RENT INTEREST'].fillna(0) +
                    combined_df['CBWR INTEREST'].fillna(0) +
                    combined_df['FWR INTEREST'].fillna(0)
                )

            # CESS INTREST = Cess Interest + Ncess Interest
            if 'CESS INTREST' not in combined_df.columns or combined_df['CESS INTREST'].isna().all():
                combined_df['CESS INTREST'] = (
                    combined_df['CESS INTEREST'].fillna(0) +
                    combined_df['NCESS INTEREST'].fillna(0)
                )

            # CBWR TOTAL = CBWR ARREAR + CBWR CURRENT (portal doesn't have this)
            combined_df['CBWR TOTAL'] = (
                combined_df['CBWR ARREAR'].fillna(0) +
                combined_df['CBWR CURRENT'].fillna(0)
            )

            # FWR TOTAL = FWR ARREAR + FWR CURRENT (portal doesn't have this)
            combined_df['FWR TOTAL'] = (
                combined_df['FWR ARREAR'].fillna(0) +
                combined_df['FWR CURRENT'].fillna(0)
            )

            self.add_log(f"  ✓ Calculated derived columns", "success")

            # ========== Step 6: Apply Village Name Mapping ==========
            if self.village_mapping:
                self.add_log(f"  Applying village name mapping...", "info")

                def map_village_name(name):
                    name_str = str(name).strip().lower()
                    return self.village_mapping.get(name_str, name)

                combined_df['Village'] = combined_df['Village'].apply(map_village_name)
                self.add_log(f"  ✓ Applied {len(self.village_mapping)} village mappings", "success")

            # ========== Step 7: Apply Date Standardization ==========
            if self.date_mapping:
                self.add_log(f"  Applying date standardization...", "info")

                def map_date(date_val):
                    date_str = str(date_val).strip()
                    return self.date_mapping.get(date_str, date_val)

                combined_df['Payment Date'] = combined_df['Payment Date'].apply(map_date)
                self.add_log(f"  ✓ Applied {len(self.date_mapping)} date mappings", "success")
            else:
                # Auto-standardize dates to DD-MM-YYYY format
                self.add_log(f"  Auto-standardizing dates to DD-MM-YYYY...", "info")

                def standardize_date(date_val):
                    try:
                        if pd.isna(date_val):
                            return date_val

                        # If already a datetime
                        if isinstance(date_val, pd.Timestamp):
                            return date_val.strftime('%d-%m-%Y')

                        # Parse string date
                        date_str = str(date_val).strip()
                        parsed_date = date_parser.parse(date_str, dayfirst=True)
                        return parsed_date.strftime('%d-%m-%Y')
                    except:
                        return date_val

                combined_df['Payment Date'] = combined_df['Payment Date'].apply(standardize_date)
                self.add_log(f"  ✓ Dates standardized", "success")

            # ========== Step 8: Final Cleanup ==========
            # Remove completely empty rows
            combined_df = combined_df.dropna(how='all')

            # Sort by village and date
            combined_df = combined_df.sort_values(['Village', 'Payment Date'])

            self.add_log(f"\n✓ Data consolidation complete!", "success")
            self.add_log(f"  Final dataset: {len(combined_df)} records", "info")
            self.add_log(f"  Unique villages: {combined_df['Village'].nunique()}", "info")

            return combined_df

        except Exception as e:
            self.add_log(f"\n✗ Error consolidating data: {str(e)}", "error")
            import traceback
            self.add_log(f"  {traceback.format_exc()}", "error")
            return None

    # ========== PHASE 3: DATA PROCESSING ==========

    def upload_offline_files(self):
        """Upload offline collection files"""
        try:
            file_paths = filedialog.askopenfilenames(
                title="Select Offline Collection Files",
                filetypes=[("Excel files", "*.xlsx"), ("All files", "*.*")],
                initialdir=str(Path.home())
            )

            if not file_paths:
                return

            self.add_log(f"\n📁 Uploading {len(file_paths)} offline file(s)...", "info")

            valid_files = 0
            for file_path in file_paths:
                try:
                    # Validate file format
                    df = pd.read_excel(file_path, sheet_name='INPUT')

                    # Check if required columns exist
                    required_cols = ['Village', 'Payment Date', 'Receipt Number', 'Khatiyan']
                    missing_cols = [col for col in required_cols if col not in df.columns]

                    if missing_cols:
                        self.add_log(f"  ✗ {Path(file_path).name}: Missing columns {missing_cols}", "error")
                        continue

                    # File is valid
                    self.offline_files.append(file_path)
                    self.offline_data.append(df)
                    valid_files += 1

                    # Count records (excluding header rows)
                    data_rows = df[df['Sl No.'].notna() & (df['Sl No.'] != 'NaN')].shape[0]
                    self.add_log(f"  ✓ {Path(file_path).name}: {data_rows} records", "success")

                except Exception as e:
                    self.add_log(f"  ✗ {Path(file_path).name}: Error - {str(e)}", "error")

            # Update status
            self.offline_status_label.configure(text=f"Offline files: {len(self.offline_files)}")

            if valid_files > 0:
                self.add_log(f"\n✓ Successfully loaded {valid_files} offline file(s)", "success")

                # Show file cleanup dialog (if any issues detected)
                self._show_duplicate_warning_dialog()

                # Enable village mapping button and delete button
                self.village_map_btn.configure(state="normal")
                self.delete_offline_btn.configure(state="normal")
            else:
                self.add_log(f"\n✗ No valid offline files loaded", "error")

        except Exception as e:
            self.add_log(f"✗ Error uploading files: {str(e)}", "error")

    def start_village_mapping(self):
        """Start village name mapping process"""
        self.add_log(f"\n🗺️ Starting village name mapping...", "info")
        thread = threading.Thread(target=self.process_village_mapping, daemon=True)
        thread.start()

    def process_village_mapping(self):
        """Extract and map village names"""
        try:
            # Extract unique village names from downloaded files
            downloaded_villages = set()
            if self.working_folder and self.working_folder.exists():
                for file in self.working_folder.glob("*.xls*"):
                    village_name = file.stem  # Filename without extension
                    downloaded_villages.add(village_name)

            self.add_log(f"  Found {len(downloaded_villages)} villages from downloads", "info")

            # Extract unique village names from offline files
            offline_villages = set()
            for df in self.offline_data:
                # Get village names from Village column, excluding NaN and header rows
                villages = df[df['Village'].notna() & (df['Village'] != 'Village')]['Village'].unique()
                offline_villages.update(villages)

            self.add_log(f"  Found {len(offline_villages)} unique villages from offline files", "info")

            # Combine all village names
            all_villages = downloaded_villages.union(offline_villages)
            self.all_villages_list = sorted(list(all_villages))

            self.add_log(f"\n  Total unique village names: {len(all_villages)}", "success")

            # Display first 10 for preview
            self.add_log(f"\n  Sample village names:", "info")
            for i, village in enumerate(self.all_villages_list[:10], 1):
                self.add_log(f"    {i}. {village}", "info")

            if len(all_villages) > 10:
                self.add_log(f"    ... and {len(all_villages) - 10} more", "info")

            self.add_log(f"\n✓ Village extraction complete!", "success")
            self.add_log(f"\n🗺️  Opening village mapping interface...", "info")

            # Open mapping dialog
            self.root.after(100, self.open_village_mapping_dialog)

        except Exception as e:
            self.add_log(f"✗ Error in village mapping: {str(e)}", "error")
            import traceback
            self.add_log(f"Details: {traceback.format_exc()}", "error")

    def start_date_mapping(self):
        """Start date mapping and standardization"""
        self.add_log(f"\n📅 Starting date mapping...", "info")

        # FIRST: Extract transaction data (portal + offline)
        self.add_log(f"🔄 Extracting transaction-level data...", "info")
        success = self.extract_transaction_data()

        if not success:
            self.add_log(f"✗ Failed to extract transactions for date mapping", "error")
            return

        # THEN: Process dates from transactions
        thread = threading.Thread(target=self.process_date_mapping, daemon=True)
        thread.start()

    def process_date_mapping(self):
        """Extract and standardize dates"""
        try:
            all_dates = set()

            # Extract dates from TRANSACTIONS (portal + offline combined)
            if hasattr(self, 'transactions_data') and len(self.transactions_data) > 0:
                # Get all unique dates from transactions
                unique_dates = self.transactions_data['date'].dt.strftime('%Y-%m-%d %H:%M:%S').unique()
                for date in unique_dates:
                    all_dates.add(str(date))
            else:
                self.add_log(f"⚠️ No transactions found!", "warning")
                return

            self.all_dates_list = sorted(list(all_dates))
            self.add_log(f"  Found {len(all_dates)} unique dates from portal + offline sources", "info")

            # Display sample dates
            self.add_log(f"\n  Sample dates found:", "info")
            for i, date in enumerate(self.all_dates_list[:10], 1):
                self.add_log(f"    {i}. {date}", "info")

            if len(all_dates) > 10:
                self.add_log(f"    ... and {len(all_dates) - 10} more", "info")

            self.add_log(f"\n✓ Date extraction complete!", "success")
            self.add_log(f"\n📅 Opening date standardization interface...", "info")

            # Open date mapping dialog
            self.root.after(100, self.open_date_mapping_dialog)

        except Exception as e:
            self.add_log(f"✗ Error in date mapping: {str(e)}", "error")
            import traceback
            self.add_log(f"Details: {traceback.format_exc()}", "error")

    def open_village_mapping_dialog(self):
        """Open dialog for village name mapping with plus symbol workflow"""
        import customtkinter as ctk
        from tkinter import messagebox

        # Create toplevel window
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Village Name Mapping")
        dialog.geometry("1000x700")
        dialog.configure(fg_color=DEEP_BASE)

        # Make it modal
        dialog.grab_set()
        dialog.focus()

        # Header
        header_label = ctk.CTkLabel(
            dialog,
            text="🗺️ VILLAGE NAME MAPPING",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=HIGHLIGHT
        )
        header_label.pack(pady=20)

        info_label = ctk.CTkLabel(
            dialog,
            text="Click ➕ to select villages, enter group name below, then press Enter or Create Group button.",
            font=ctk.CTkFont(size=12),
            text_color="#cccccc",
            justify="center"
        )
        info_label.pack(pady=(0, 20))

        # ============================================================================
        # SAVED CONFIGURATIONS SECTION
        # ============================================================================
        saved_frame = ctk.CTkFrame(dialog, fg_color=ACCENT_DARK)
        saved_frame.pack(fill="x", padx=20, pady=(0, 10))

        ctk.CTkLabel(
            saved_frame,
            text="Saved Mappings",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#ffffff"
        ).pack(pady=(10, 5))

        # Dropdown for saved mappings
        self.saved_mappings = self.load_village_mappings()
        mapping_names = list(self.saved_mappings.keys())
        
        select_mapping_var = ctk.StringVar(value="Select Saved Mapping..." if mapping_names else "No Saved Mappings")

        mapping_dropdown = ctk.CTkOptionMenu(
            saved_frame,
            values=mapping_names if mapping_names else ["No Saved Mappings"],
            variable=select_mapping_var,
            width=300,
            fg_color=DEEP_BASE,
            button_color=HIGHLIGHT,
            button_hover_color="#357ABD"
        )
        mapping_dropdown.pack(pady=5)

        btn_row = ctk.CTkFrame(saved_frame, fg_color="transparent")
        btn_row.pack(pady=10)

        def load_selected_mapping():
            name = select_mapping_var.get()
            if name in self.saved_mappings:
                # Smart loading: Only load mappings for villages that exist in current session
                saved_map = self.saved_mappings[name]
                loaded_count = 0
                
                for village, standard in saved_map.items():
                    # Check if this village exists in our current extracted list
                    if village in self.all_villages_list:
                        self.village_mapping[village] = standard
                        loaded_count += 1
                
                # Refresh displays
                update_available_villages()
                update_groups_display()
                
                messagebox.showinfo("Loaded", f"Mapping '{name}' loaded!\n\nApplied {loaded_count} mappings out of {len(saved_map)} in saved file.")
            else:
                messagebox.showwarning("Error", "Please select a valid mapping")

        def save_current_mapping_dialog():
            if not self.village_mapping:
                messagebox.showwarning("Empty", "No mappings to save!")
                return
                
            dialog = ctk.CTkInputDialog(text="Enter name for this mapping:", title="Save Mapping")
            name = dialog.get_input()
            if name:
                self.save_village_mappings(name, self.village_mapping)
                
                # Refresh dropdown
                self.saved_mappings = self.load_village_mappings()
                new_values = list(self.saved_mappings.keys())
                mapping_dropdown.configure(values=new_values)
                select_mapping_var.set(name)
                messagebox.showinfo("Saved", f"Mapping '{name}' saved!")

        def delete_selected_mapping():
            name = select_mapping_var.get()
            if name in self.saved_mappings:
                if messagebox.askyesno("Confirm", f"Delete mapping '{name}'?"):
                    self.delete_village_mapping(name)
                    
                    # Refresh dropdown
                    self.saved_mappings = self.load_village_mappings()
                    new_values = list(self.saved_mappings.keys())
                    mapping_dropdown.configure(values=new_values if new_values else ["No Saved Mappings"])
                    select_mapping_var.set(new_values[0] if new_values else "No Saved Mappings")
            else:
                messagebox.showwarning("Error", "Please select a valid mapping")

        ctk.CTkButton(btn_row, text="📂 Load", command=load_selected_mapping, width=80, fg_color=HIGHLIGHT).pack(side="left", padx=5)
        ctk.CTkButton(btn_row, text="💾 Save", command=save_current_mapping_dialog, width=80, fg_color=SUCCESS_GREEN).pack(side="left", padx=5)
        ctk.CTkButton(btn_row, text="🗑️ Delete", command=delete_selected_mapping, width=80, fg_color=ERROR_RED).pack(side="left", padx=5)

        # Main container (3 columns: Available | Selected | Groups)
        main_frame = ctk.CTkFrame(dialog, fg_color=ACCENT_DARK)
        main_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        # LEFT PANEL - Available villages
        left_frame = ctk.CTkFrame(main_frame, fg_color=DEEP_BASE)
        left_frame.pack(side="left", fill="both", expand=True, padx=5, pady=10)

        left_label = ctk.CTkLabel(
            left_frame,
            text="Available Villages",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=HIGHLIGHT
        )
        left_label.pack(pady=10)

        # Village list with plus buttons
        available_scroll = ctk.CTkScrollableFrame(
            left_frame,
            fg_color=ACCENT_DARK,
            height=300
        )
        available_scroll.pack(fill="both", expand=True, padx=10, pady=10)

        # MIDDLE PANEL - Selected villages for grouping
        middle_frame = ctk.CTkFrame(main_frame, fg_color=DEEP_BASE)
        middle_frame.pack(side="left", fill="both", expand=True, padx=5, pady=10)

        middle_label = ctk.CTkLabel(
            middle_frame,
            text="Selected for Grouping",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=HIGHLIGHT
        )
        middle_label.pack(pady=10)

        # Selected villages list
        selected_scroll = ctk.CTkScrollableFrame(
            middle_frame,
            fg_color=ACCENT_DARK,
            height=200
        )
        selected_scroll.pack(fill="both", expand=True, padx=10, pady=(10, 5))

        # Group name input (below selected villages)
        input_frame = ctk.CTkFrame(middle_frame, fg_color="transparent")
        input_frame.pack(fill="x", padx=10, pady=5)

        input_label = ctk.CTkLabel(
            input_frame,
            text="Group Name:",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        input_label.pack(pady=5)

        group_name_entry = ctk.CTkEntry(
            input_frame,
            placeholder_text="Enter standard village name...",
            height=35,
            font=ctk.CTkFont(size=13)
        )
        group_name_entry.pack(fill="x", pady=5)

        create_group_btn = ctk.CTkButton(
            input_frame,
            text="➕ Create Group",
            command=lambda: None,  # Will be set later
            height=35,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#00aa00",
            hover_color="#008800"
        )
        create_group_btn.pack(fill="x", pady=5)

        # RIGHT PANEL - Created groups
        right_frame = ctk.CTkFrame(main_frame, fg_color=DEEP_BASE)
        right_frame.pack(side="left", fill="both", expand=True, padx=5, pady=10)

        right_label = ctk.CTkLabel(
            right_frame,
            text="Created Groups",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=HIGHLIGHT
        )
        right_label.pack(pady=10)

        # Groups display
        groups_scroll = ctk.CTkScrollableFrame(
            right_frame,
            fg_color=ACCENT_DARK,
            height=300
        )
        groups_scroll.pack(fill="both", expand=True, padx=10, pady=10)

        # Data structures
        selected_villages = []  # List of currently selected village names
        village_buttons = {}  # {village_name: button_widget}
        selected_labels = {}  # {village_name: label_widget}

        # Functions
        def update_available_villages():
            """Refresh the available villages list"""
            # Clear existing
            for widget in available_scroll.winfo_children():
                widget.destroy()
            village_buttons.clear()

            # Get unmapped villages
            unmapped = [v for v in self.all_villages_list
                        if v not in self.village_mapping and v not in selected_villages]

            if not unmapped:
                no_villages_label = ctk.CTkLabel(
                    available_scroll,
                    text="(All villages mapped or selected)",
                    text_color="#888888"
                )
                no_villages_label.pack(pady=20)
                return

            # Add villages with plus buttons
            for village in sorted(unmapped):
                village_frame = ctk.CTkFrame(available_scroll, fg_color="transparent")
                village_frame.pack(fill="x", pady=2)

                plus_btn = ctk.CTkButton(
                    village_frame,
                    text="➕",
                    command=lambda v=village: move_to_selected(v),
                    width=30,
                    height=25,
                    fg_color="#4A90E2",
                    hover_color="#3A7BC8",
                    font=ctk.CTkFont(size=14)
                )
                plus_btn.pack(side="left", padx=(0, 5))

                village_label = ctk.CTkLabel(
                    village_frame,
                    text=village,
                    anchor="w",
                    font=ctk.CTkFont(size=12)
                )
                village_label.pack(side="left", fill="x", expand=True)

                village_buttons[village] = village_frame

        def update_selected_villages():
            """Refresh the selected villages list"""
            # Clear existing
            for widget in selected_scroll.winfo_children():
                widget.destroy()
            selected_labels.clear()

            if not selected_villages:
                no_selection_label = ctk.CTkLabel(
                    selected_scroll,
                    text="(Click ➕ to add villages)",
                    text_color="#888888"
                )
                no_selection_label.pack(pady=20)
                return

            # Add selected villages with remove buttons
            for village in selected_villages:
                village_frame = ctk.CTkFrame(selected_scroll, fg_color="#2B5B2B")
                village_frame.pack(fill="x", pady=2, padx=5)

                village_label = ctk.CTkLabel(
                    village_frame,
                    text=village,
                    anchor="w",
                    font=ctk.CTkFont(size=12)
                )
                village_label.pack(side="left", fill="x", expand=True, padx=10, pady=5)

                remove_btn = ctk.CTkButton(
                    village_frame,
                    text="❌",
                    command=lambda v=village: remove_from_selected(v),
                    width=30,
                    height=25,
                    fg_color="#cc0000",
                    hover_color="#aa0000",
                    font=ctk.CTkFont(size=12)
                )
                remove_btn.pack(side="right", padx=5, pady=5)

                selected_labels[village] = village_frame

        def move_to_selected(village):
            """Move village from available to selected"""
            if village not in selected_villages:
                selected_villages.append(village)
                update_available_villages()
                update_selected_villages()

        def remove_from_selected(village):
            """Move village from selected back to available"""
            if village in selected_villages:
                selected_villages.remove(village)
                update_available_villages()
                update_selected_villages()

        def create_group():
            """Create group from selected villages"""
            if not selected_villages:
                messagebox.showwarning("No Selection", "Please select at least one village to group.")
                return

            standard_name = group_name_entry.get().strip()
            if not standard_name:
                messagebox.showwarning("No Group Name", "Please enter a standard name for this group.")
                group_name_entry.focus()
                return

            # Create mappings
            count = len(selected_villages)
            for village in selected_villages:
                self.village_mapping[village] = standard_name

            # Clear selection
            selected_villages.clear()
            group_name_entry.delete(0, 'end')

            # Refresh displays
            update_available_villages()
            update_selected_villages()
            update_groups_display()

            self.add_log(f"  [OK] Created group '{standard_name}' with {count} villages", "success")

        # Set create group command
        create_group_btn.configure(command=create_group)

        # Bind Enter key to create group
        group_name_entry.bind('<Return>', lambda e: create_group())

        def update_groups_display():
            """Refresh the created groups display"""
            # Clear existing
            for widget in groups_scroll.winfo_children():
                widget.destroy()

            # Get groups (standard_name -> list of villages)
            groups = {}
            for village, standard in self.village_mapping.items():
                if standard not in groups:
                    groups[standard] = []
                groups[standard].append(village)

            if not groups:
                no_groups_label = ctk.CTkLabel(
                    groups_scroll,
                    text="(No groups created yet)",
                    text_color="#888888"
                )
                no_groups_label.pack(pady=20)
                return

            # Display each group
            for standard_name in sorted(groups.keys()):
                villages_list = sorted(groups[standard_name])

                group_frame = ctk.CTkFrame(groups_scroll, fg_color="#1a1a2e")
                group_frame.pack(fill="x", pady=5, padx=5)

                # Header with group name and buttons
                header_frame = ctk.CTkFrame(group_frame, fg_color="transparent")
                header_frame.pack(fill="x", padx=10, pady=(10, 5))

                group_label = ctk.CTkLabel(
                    header_frame,
                    text=f"📍 {standard_name} ({len(villages_list)} villages)",
                    font=ctk.CTkFont(size=13, weight="bold"),
                    text_color=HIGHLIGHT,
                    anchor="w"
                )
                group_label.pack(side="left", fill="x", expand=True)

                # Edit button
                edit_btn = ctk.CTkButton(
                    header_frame,
                    text="✏️ Edit",
                    command=lambda sn=standard_name: edit_group(sn),
                    width=70,
                    height=28,
                    fg_color="#4A90E2",
                    hover_color="#3A7BC8",
                    font=ctk.CTkFont(size=11)
                )
                edit_btn.pack(side="right", padx=2)

                # Delete button
                delete_btn = ctk.CTkButton(
                    header_frame,
                    text="🗑️ Delete",
                    command=lambda sn=standard_name: delete_group(sn),
                    width=70,
                    height=28,
                    fg_color="#cc0000",
                    hover_color="#aa0000",
                    font=ctk.CTkFont(size=11)
                )
                delete_btn.pack(side="right", padx=2)

                # Villages list
                villages_text = ", ".join(villages_list)
                villages_label = ctk.CTkLabel(
                    group_frame,
                    text=villages_text,
                    font=ctk.CTkFont(size=11),
                    text_color="#cccccc",
                    anchor="w",
                    wraplength=350
                )
                villages_label.pack(fill="x", padx=10, pady=(0, 10))

        def edit_group(standard_name):
            """Edit an existing group"""
            # Get villages in this group
            villages_in_group = [v for v, s in self.village_mapping.items() if s == standard_name]

            # Create edit dialog
            edit_dialog = ctk.CTkToplevel(dialog)
            edit_dialog.title(f"Edit Group: {standard_name}")
            edit_dialog.geometry("500x600")
            edit_dialog.configure(fg_color=DEEP_BASE)
            edit_dialog.grab_set()

            # Group name input
            name_label = ctk.CTkLabel(
                edit_dialog,
                text="Group Name:",
                font=ctk.CTkFont(size=14, weight="bold")
            )
            name_label.pack(pady=10)

            name_entry = ctk.CTkEntry(
                edit_dialog,
                width=400,
                height=35,
                font=ctk.CTkFont(size=13)
            )
            name_entry.insert(0, standard_name)
            name_entry.pack(pady=5)

            # Villages checklist
            villages_label = ctk.CTkLabel(
                edit_dialog,
                text="Villages in Group (check/uncheck to modify):",
                font=ctk.CTkFont(size=13)
            )
            villages_label.pack(pady=10)

            village_frame = ctk.CTkScrollableFrame(
                edit_dialog,
                fg_color=ACCENT_DARK,
                height=350
            )
            village_frame.pack(fill="both", expand=True, padx=20, pady=10)

            edit_checkboxes = {}

            # Show current villages (checked)
            for village in sorted(villages_in_group):
                var = ctk.BooleanVar(value=True)
                cb = ctk.CTkCheckBox(
                    village_frame,
                    text=village,
                    variable=var,
                    font=ctk.CTkFont(size=12)
                )
                cb.pack(anchor="w", pady=3)
                edit_checkboxes[village] = var

            # Show available villages (unchecked)
            available_for_add = [v for v in self.all_villages_list
                                 if v not in self.village_mapping or v in villages_in_group]

            for village in sorted(available_for_add):
                if village not in villages_in_group:
                    var = ctk.BooleanVar(value=False)
                    cb = ctk.CTkCheckBox(
                        village_frame,
                        text=village,
                        variable=var,
                        font=ctk.CTkFont(size=12)
                    )
                    cb.pack(anchor="w", pady=3)
                    edit_checkboxes[village] = var

            def save_edits():
                new_name = name_entry.get().strip()
                if not new_name:
                    messagebox.showwarning("No Name", "Please enter a group name.")
                    return

                # Remove old mappings
                for v in villages_in_group:
                    if v in self.village_mapping:
                        del self.village_mapping[v]

                # Add new mappings
                count = 0
                for village, var in edit_checkboxes.items():
                    if var.get():
                        self.village_mapping[village] = new_name
                        count += 1

                if count == 0:
                    messagebox.showwarning("No Villages", "Group must have at least one village.")
                    return

                # Refresh displays
                update_available_villages()
                update_groups_display()
                edit_dialog.destroy()

                self.add_log(f"  [OK] Updated group '{new_name}' with {count} villages", "success")

            save_btn = ctk.CTkButton(
                edit_dialog,
                text="💾 Save Changes",
                command=save_edits,
                height=35,
                font=ctk.CTkFont(size=13, weight="bold"),
                fg_color="#00aa00",
                hover_color="#008800"
            )
            save_btn.pack(pady=10)

        def delete_group(standard_name):
            """Delete a group"""
            villages_in_group = [v for v, s in self.village_mapping.items() if s == standard_name]

            result = messagebox.askyesno(
                "Delete Group",
                f"Delete group '{standard_name}'?\\n\\n{len(villages_in_group)} villages will return to the available list."
            )

            if result:
                # Remove mappings
                for village in villages_in_group:
                    if village in self.village_mapping:
                        del self.village_mapping[village]

                # Refresh displays
                update_available_villages()
                update_groups_display()

                self.add_log(f"  [OK] Deleted group '{standard_name}'", "success")

        # Bottom buttons (Packed FIRST with side="bottom" to ensure visibility)
        button_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        button_frame.pack(side="bottom", fill="x", padx=20, pady=20)

        def auto_map_all():
            """Auto-map remaining villages to themselves"""
            unmapped = [v for v in self.all_villages_list if v not in self.village_mapping]

            if not unmapped:
                messagebox.showinfo("Already Mapped", "All villages are already mapped!")
                return

            result = messagebox.askyesno(
                "Auto-Map Remaining",
                f"Auto-map {len(unmapped)} remaining villages to themselves?\\n\\n"
                f"Each village will use its own name as the standard name."
            )

            if result:
                for village in unmapped:
                    self.village_mapping[village] = village

                update_available_villages()
                update_groups_display()
                self.add_log(f"  [OK] Auto-mapped {len(unmapped)} villages", "success")

        auto_map_btn = ctk.CTkButton(
            button_frame,
            text="🔄 AUTO-MAP REMAINING",
            command=auto_map_all,
            height=40,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#FF8C00",
            hover_color="#CC7000"
        )
        auto_map_btn.pack(side="left", padx=5)

        def show_ai_suggestions(groups):
            if not groups:
                messagebox.showinfo(
                    "AI Suggestions",
                    "Gemini did not find high-confidence village groups to apply."
                )
                return

            preview_dialog = ctk.CTkToplevel(dialog)
            preview_dialog.title("AI Village Group Suggestions")
            preview_dialog.geometry("650x520")
            preview_dialog.configure(fg_color=DEEP_BASE)
            preview_dialog.grab_set()

            ctk.CTkLabel(
                preview_dialog,
                text=f"AI found {len(groups)} possible village group(s)",
                font=ctk.CTkFont(size=16, weight="bold"),
                text_color=HIGHLIGHT
            ).pack(pady=(18, 8))

            ctk.CTkLabel(
                preview_dialog,
                text="Review the suggestions. After applying, you can still edit or delete any group.",
                text_color="#cccccc",
                wraplength=580
            ).pack(padx=20, pady=(0, 10))

            suggestions_scroll = ctk.CTkScrollableFrame(preview_dialog, fg_color=ACCENT_DARK, height=330)
            suggestions_scroll.pack(fill="both", expand=True, padx=20, pady=10)

            for group in groups:
                group_frame = ctk.CTkFrame(suggestions_scroll, fg_color=DEEP_BASE)
                group_frame.pack(fill="x", padx=8, pady=6)

                standard_name = group.get("standard_name", "")
                villages = group.get("villages", [])
                ctk.CTkLabel(
                    group_frame,
                    text=f"Standard: {standard_name}",
                    font=ctk.CTkFont(size=13, weight="bold"),
                    text_color=HIGHLIGHT,
                    anchor="w"
                ).pack(fill="x", padx=10, pady=(8, 2))
                ctk.CTkLabel(
                    group_frame,
                    text=", ".join(villages),
                    text_color="#dddddd",
                    wraplength=560,
                    anchor="w",
                    justify="left"
                ).pack(fill="x", padx=10, pady=(0, 8))

            def apply_ai_suggestions():
                applied = 0
                for group in groups:
                    standard_name = str(group.get("standard_name", "")).strip()
                    if not standard_name:
                        continue
                    for village in group.get("villages", []):
                        if village in self.all_villages_list and village not in self.village_mapping:
                            self.village_mapping[village] = standard_name
                            applied += 1

                update_available_villages()
                update_selected_villages()
                update_groups_display()
                preview_dialog.destroy()
                self.add_log(f"  [OK] Applied {applied} AI village mappings", "success")

            action_frame = ctk.CTkFrame(preview_dialog, fg_color="transparent")
            action_frame.pack(fill="x", padx=20, pady=(0, 18))

            ctk.CTkButton(
                action_frame,
                text="APPLY SUGGESTIONS",
                command=apply_ai_suggestions,
                fg_color=SUCCESS_GREEN,
                text_color="black",
                height=38
            ).pack(side="left", expand=True, fill="x", padx=(0, 6))

            ctk.CTkButton(
                action_frame,
                text="CANCEL",
                command=preview_dialog.destroy,
                fg_color=ERROR_RED,
                height=38
            ).pack(side="left", expand=True, fill="x", padx=(6, 0))

        def request_ai_suggestions():
            api_key = self.get_selected_profile_gemini_key()
            if not api_key:
                messagebox.showwarning(
                    "Gemini API Key Missing",
                    "Select a saved profile with a Gemini API key to use AI village grouping."
                )
                return

            eligible = [
                v for v in self.all_villages_list
                if v not in self.village_mapping and v not in selected_villages
            ]
            if len(eligible) < 2:
                messagebox.showinfo("AI Suggestions", "Not enough unmapped villages for AI grouping.")
                return

            ai_suggest_btn.configure(state="disabled", text="AI WORKING...")
            self.add_log(f"Sending {len(eligible)} village names to Gemini for grouping...", "info")

            def worker():
                try:
                    groups = self.suggest_village_groups_with_gemini(eligible, api_key)
                    self.root.after(0, lambda: show_ai_suggestions(groups))
                except Exception as exc:
                    error_message = str(exc)
                    self.root.after(0, lambda: messagebox.showerror("Gemini Error", error_message))
                    self.root.after(0, lambda: self.add_log(f"Gemini village grouping failed: {error_message}", "warning"))
                finally:
                    def restore_button():
                        try:
                            ai_suggest_btn.configure(state="normal", text="AI SUGGEST GROUPS")
                        except Exception:
                            pass
                    self.root.after(0, restore_button)

            threading.Thread(target=worker, daemon=True).start()

        ai_suggest_state = "normal" if self.get_selected_profile_gemini_key() else "disabled"
        ai_suggest_btn = ctk.CTkButton(
            button_frame,
            text="AI SUGGEST GROUPS",
            command=request_ai_suggestions,
            height=40,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=HIGHLIGHT,
            hover_color="#357ABD",
            state=ai_suggest_state
        )
        ai_suggest_btn.pack(side="left", padx=5)

        def finish_mapping():
            """Finish mapping and close dialog"""
            unmapped = [v for v in self.all_villages_list if v not in self.village_mapping]

            if unmapped:
                result = messagebox.askyesno(
                    "Unmapped Villages",
                    f"{len(unmapped)} villages are still unmapped:\\n\\n" +
                    ", ".join(unmapped[:5]) + ("..." if len(unmapped) > 5 else "") +
                    "\\n\\nAuto-map them to themselves before finishing?"
                )

                if result:
                    for village in unmapped:
                        self.village_mapping[village] = village

            self.add_log(f"[OK] Village mapping complete: {len(self.village_mapping)} mappings", "success")

            # Export village mapping to Excel
            self.export_village_mapping_pdf()

            # Enable date mapping button
            self.date_map_btn.configure(state="normal")

            dialog.destroy()

        finish_btn = ctk.CTkButton(
            button_frame,
            text="✓ FINISH MAPPING",
            command=finish_mapping,
            height=40,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#00aa00",
            hover_color="#008800"
        )
        finish_btn.pack(side="right", padx=5)

        # Initialize displays
        update_available_villages()
        update_groups_display()
    def open_date_mapping_dialog(self):
        """Open dialog for date standardization"""
        # Create toplevel window
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Date Standardization")
        dialog.geometry("1000x700")
        dialog.configure(fg_color=DEEP_BASE)

        # Make it modal
        dialog.grab_set()
        dialog.focus()

        # Header
        header_label = ctk.CTkLabel(
            dialog,
            text="📅 DATE STANDARDIZATION",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=HIGHLIGHT
        )
        header_label.pack(pady=20)

        info_label = ctk.CTkLabel(
            dialog,
            text="Review detected dates and correct them to DD-MM-YYYY format.\nThe system will auto-convert most dates.",
            font=ctk.CTkFont(size=12),
            text_color="#cccccc",
            justify="center"
        )
        info_label.pack(pady=(0, 20))

        # Main container
        main_frame = ctk.CTkFrame(dialog, fg_color=ACCENT_DARK)
        main_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        # Header row
        header_frame = ctk.CTkFrame(main_frame, fg_color=DEEP_BASE, height=40)
        header_frame.pack(fill="x", padx=10, pady=(10, 0))
        header_frame.pack_propagate(False)

        ctk.CTkLabel(
            header_frame,
            text="Detected Date",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=HIGHLIGHT,
            width=350,
            anchor="w"
        ).pack(side="left", padx=10)

        ctk.CTkLabel(
            header_frame,
            text="Standardized (DD-MM-YYYY)",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=SUCCESS_GREEN,
            width=200,
            anchor="w"
        ).pack(side="left", padx=10)

        ctk.CTkLabel(
            header_frame,
            text="Status",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=WARNING_YELLOW,
            width=100,
            anchor="w"
        ).pack(side="left", padx=10)

        # Scrollable date list
        dates_scroll = ctk.CTkScrollableFrame(
            main_frame,
            fg_color=DEEP_BASE,
            border_width=2,
            border_color=HIGHLIGHT
        )
        dates_scroll.pack(fill="both", expand=True, padx=10, pady=10)

        # Store entry widgets for each date
        date_entries = {}

        def parse_date_smart(date_str):
            """Try to parse date intelligently"""
            try:
                # Handle pandas Timestamp string format
                if ' 00:00:00' in date_str:
                    date_str = date_str.replace(' 00:00:00', '')

                # Try different parsers
                # First try ISO format (YYYY-MM-DD)
                if '-' in date_str and len(date_str.split('-')[0]) == 4:
                    parts = date_str.split('-')
                    if len(parts) == 3:
                        year, month, day = parts
                        return f"{day.zfill(2)}-{month.zfill(2)}-{year}"

                # Try dateutil parser
                parsed = date_parser.parse(date_str, dayfirst=False)
                return parsed.strftime("%d-%m-%Y")

            except:
                return "ERROR"

        # Create row for each date
        for date_str in self.all_dates_list:
            row_frame = ctk.CTkFrame(dates_scroll, fg_color=ACCENT_DARK, height=40)
            row_frame.pack(fill="x", pady=2, padx=5)
            row_frame.pack_propagate(False)

            # Original date
            orig_label = ctk.CTkLabel(
                row_frame,
                text=date_str,
                font=ctk.CTkFont(size=12),
                text_color="#ffffff",
                width=350,
                anchor="w"
            )
            orig_label.pack(side="left", padx=10)

            # Standardized date entry
            standardized = parse_date_smart(date_str)
            date_entry = ctk.CTkEntry(
                row_frame,
                width=200,
                height=30,
                font=ctk.CTkFont(size=12),
                fg_color=DEEP_BASE if standardized != "ERROR" else "#3d1f1f"
            )
            date_entry.insert(0, standardized)
            date_entry.pack(side="left", padx=10)
            date_entries[date_str] = date_entry

            # Status indicator
            status_text = "✓ OK" if standardized != "ERROR" else "✗ MANUAL"
            status_color = SUCCESS_GREEN if standardized != "ERROR" else ERROR_RED
            status_label = ctk.CTkLabel(
                row_frame,
                text=status_text,
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=status_color,
                width=100,
                anchor="w"
            )
            status_label.pack(side="left", padx=10)

        # Bottom buttons
        button_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        button_frame.pack(fill="x", padx=20, pady=(0, 20))

        def validate_date_format(date_str):
            """Validate DD-MM-YYYY format"""
            try:
                parts = date_str.split('-')
                if len(parts) != 3:
                    return False
                day, month, year = parts
                if len(day) != 2 or len(month) != 2 or len(year) != 4:
                    return False
                day_int = int(day)
                month_int = int(month)
                year_int = int(year)
                if day_int < 1 or day_int > 31:
                    return False
                if month_int < 1 or month_int > 12:
                    return False
                if year_int < 1900 or year_int > 2100:
                    return False
                return True
            except:
                return False

        def apply_standardization():
            """Apply date standardization"""
            errors = []
            valid_count = 0

            for orig_date, entry in date_entries.items():
                standardized = entry.get().strip()

                # Validate format
                if not validate_date_format(standardized):
                    errors.append(f"{orig_date} → {standardized}")
                else:
                    self.date_mapping[orig_date] = standardized
                    valid_count += 1

            if errors:
                error_msg = "The following dates have invalid format:\n\n" + "\n".join(errors[:5])
                if len(errors) > 5:
                    error_msg += f"\n... and {len(errors) - 5} more"
                error_msg += "\n\nPlease correct them to DD-MM-YYYY format."
                messagebox.showerror("Invalid Dates", error_msg)
                return False

            return True

        def finish_mapping():
            """Finish date mapping"""
            if not apply_standardization():
                return

            # Log results
            self.add_log(f"\n✓ Date standardization complete!", "success")
            self.add_log(f"  Total dates: {len(self.all_dates_list)}", "info")
            self.add_log(f"  Standardized: {len(self.date_mapping)}", "info")

            # Show summary
            self.add_log(f"\n  Sample mappings:", "info")
            for i, (orig, std) in enumerate(list(self.date_mapping.items())[:5], 1):
                self.add_log(f"    {orig} → {std}", "info")

            if len(self.date_mapping) > 5:
                self.add_log(f"    ... and {len(self.date_mapping) - 5} more", "info")

            self.add_log(f"\n🎯 Phase 3 Complete! Ready for deposit configuration.", "success")

            # Enable deposit configuration (transactions already extracted)
            self.deposit_btn.configure(state="normal")

            dialog.destroy()

        def reset_all():
            """Reset all dates to auto-parsed values"""
            for date_str, entry in date_entries.items():
                standardized = parse_date_smart(date_str)
                entry.delete(0, 'end')
                entry.insert(0, standardized)
            self.add_log("  Reset all dates to auto-detected values", "info")

        # Buttons
        reset_btn = ctk.CTkButton(
            button_frame,
            text="🔄 RESET ALL",
            command=reset_all,
            height=40,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#FF8C00",
            hover_color="#CC7000"
        )
        reset_btn.pack(side="left", padx=5)

        info_btn = ctk.CTkButton(
            button_frame,
            text="ℹ️ FORMAT: DD-MM-YYYY",
            height=40,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=ACCENT_DARK,
            hover_color=ACCENT_DARK,
            state="disabled"
        )
        info_btn.pack(side="left", padx=5, expand=True, fill="x")

        finish_btn = ctk.CTkButton(
            button_frame,
            text="✓ FINISH STANDARDIZATION",
            command=finish_mapping,
            height=40,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=SUCCESS_GREEN,
            text_color="black",
            hover_color="#00cc00"
        )
        finish_btn.pack(side="right", padx=5)

    # ========== PHASE 4 & 5: DEPOSIT CONFIG & OUTPUT GENERATION ==========

    def configure_deposits(self):
        """Configure deposit periods with polished UI"""
        self.add_log(f"\n💰 Opening deposit configuration...", "info")
        # Open modal dialog
        self.root.after(100, self.open_deposit_configuration_dialog)

    def generate_outputs(self):
        """Generate all output files"""
        self.add_log(f"\n📊 Generating outputs...", "info")
        thread = threading.Thread(target=self.process_outputs, daemon=True)
        thread.start()

    # ============================================================================
    # NEW METHODS - INTEGRATION UPDATE
    # Added: 2025-10-30
    # ============================================================================



    def extract_transaction_data(self):
        """
        Extract transaction-level data for SADARSIHA/CASHBOOK/VILLAGEWARI
        Uses existing transaction_extractor.py
        """
        try:
            from transaction_extractor import extract_all_transactions

            self.add_log("\n📊 Extracting transaction-level data...", "info")

            # Extract transactions from working folder
            # Use empty string if no offline files (extractor will skip it safely)
            offline_file = self.offline_files[0] if self.offline_files else ""

            self.transactions_data = extract_all_transactions(
                portal_folder=str(self.working_folder),
                sample_input_file=offline_file
            )

            if len(self.transactions_data) == 0:
                self.add_log("  ⚠️ No transactions extracted!", "warning")
                return False

            # Apply village mapping (if exists)
            if self.village_mapping:
                def map_village(v):
                    v_str = str(v).strip().lower()
                    return self.village_mapping.get(v_str, v)

                self.transactions_data['village'] = self.transactions_data['village'].apply(map_village)
                self.add_log(f"  ✓ Applied village mapping", "success")

            self.add_log(f"✓ Extracted {len(self.transactions_data)} transactions", "success")
            self.add_log(f"  Date range: {self.transactions_data['date'].min()} to {self.transactions_data['date'].max()}", "info")
            self.add_log(f"  Unique villages: {self.transactions_data['village'].nunique()}", "info")

            return True

        except Exception as e:
            self.add_log(f"✗ Error extracting transaction data: {str(e)}", "error")
            import traceback
            self.add_log(traceback.format_exc(), "error")
            return False

    def delete_offline_files(self):
        """Delete all uploaded offline files"""
        if not self.offline_files:
            messagebox.showinfo("No Files", "No offline files to delete")
            return

        confirm = messagebox.askyesno(
            "Delete Files",
            f"Delete {len(self.offline_files)} uploaded file(s)?\n\nThis will remove them from processing."
        )

        if confirm:
            self.offline_files = []
            self.offline_data = []
            self.add_log("\n🗑️ All offline files deleted", "warning")
            self.delete_offline_btn.configure(state="disabled")
            messagebox.showinfo("Deleted", "All offline files removed from processing")

    def skip_offline_upload(self):
        """Skip offline file upload and proceed to village mapping"""
        confirm = messagebox.askyesno(
            "Skip Upload",
            "Skip offline file upload and proceed without offline collections?\n\n"
            "You can always come back and upload files later."
        )

        if confirm:
            self.add_log("\n⏭️ Skipping offline file upload", "info")
            self.add_log("   Proceeding with portal downloads only", "info")

            # Show file cleanup dialog (if any issues detected)
            self._show_duplicate_warning_dialog()

            # Enable village mapping (NOT extraction - that's already done)
            self.village_map_btn.configure(state="normal")
            self.add_log("\n🎯 Ready for village name mapping!", "success")

    def open_village_selection_dialog(self):
        """Show village selection dialog after extraction"""
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Select Villages to Download")
        dialog.geometry("700x650")
        dialog.configure(fg_color="#1C2B4B")  # DEEP_BASE
        dialog.grab_set()
        dialog.focus()

        # Header
        header = ctk.CTkLabel(
            dialog,
            text=f"🏘️ SELECT VILLAGES TO DOWNLOAD\n({len(self.villages)} villages found)",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#4A90E2"  # HIGHLIGHT
        )
        header.pack(pady=20)

        info = ctk.CTkLabel(
            dialog,
            text="Select which villages you want to download.\nYou can select all or choose specific villages.",
            font=ctk.CTkFont(size=12),
            text_color="#cccccc"
        )
        info.pack(pady=(0, 10))

        # Selection buttons
        top_btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        top_btn_frame.pack(fill="x", padx=40, pady=10)

        checkbox_vars = {}

        def select_all():
            for var in checkbox_vars.values():
                var.set(True)

        def select_none():
            for var in checkbox_vars.values():
                var.set(False)

        ctk.CTkButton(
            top_btn_frame,
            text="✓ SELECT ALL",
            command=select_all,
            width=120,
            fg_color="#00ff00",
            text_color="black",
            hover_color="#00cc00"
        ).pack(side="left", padx=5)

        ctk.CTkButton(
            top_btn_frame,
            text="✗ CLEAR ALL",
            command=select_none,
            width=120,
            fg_color="#ff0000",
            hover_color="#cc0000"
        ).pack(side="left", padx=5)

        # Village list with checkboxes
        village_scroll = ctk.CTkScrollableFrame(
            dialog,
            fg_color="#0E1B33",  # ACCENT_DARK
            border_width=2,
            border_color="#4A90E2"  # HIGHLIGHT
        )
        village_scroll.pack(fill="both", expand=True, padx=40, pady=10)

        for village in self.villages:
            var = ctk.BooleanVar(value=True)  # Default: all selected
            checkbox = ctk.CTkCheckBox(
                village_scroll,
                text=village['name'],
                variable=var,
                font=ctk.CTkFont(size=12),
                text_color="#ffffff"
            )
            checkbox.pack(anchor="w", pady=3, padx=10)
            checkbox_vars[village['value']] = var

        # Bottom buttons
        button_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        button_frame.pack(fill="x", padx=40, pady=20)

        def start_download():
            # Filter selected villages
            self.selected_villages = [
                v for v in self.villages
                if checkbox_vars[v['value']].get()
            ]

            if not self.selected_villages:
                messagebox.showwarning("No Selection", "Please select at least one village")
                return

            self.add_log(f"✓ Selected {len(self.selected_villages)} villages for download", "success")
            dialog.destroy()

            # Enable download button (only for login flow)
            self.download_btn.configure(state="normal")

        ctk.CTkButton(
            button_frame,
            text=f"⬇️ DOWNLOAD SELECTED VILLAGES",
            command=start_download,
            height=50,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#00ff00",
            text_color="black",
            hover_color="#00cc00"
        ).pack(fill="x")

    def download_villages_with_resume(self):
        """
        Prepares and starts the INITIAL download, with resume capability.
        This runs only ONCE. Subsequent runs will be retries.
        """
        try:
            # Enable sleep prevention during downloads
            prevent_sleep(enable=True)

            self.download_btn.configure(state="disabled", text="⏳ DOWNLOADING...")
            self.add_log("="*60, "info")
            self.add_log("STARTING INITIAL VILLAGE DOWNLOADS", "success")
            self.add_log("="*60, "info")
            self.add_log("🛡️ Sleep prevention ENABLED - computer will stay awake during downloads", "info")

            progress_file = self.working_folder / "download_progress.json"
            completed_villages = set()
            initial_completed = 0

            if progress_file.exists():
                try:
                    with open(progress_file, 'r') as f:
                        progress = json.load(f)
                        completed_villages = set(progress.get('completed', []))

                    if completed_villages:
                        # Update the in-memory status objects from the file
                        for v_val in completed_villages:
                            if v_val in self.village_statuses:
                                # We assume "completed" means "SUCCESS" or "NO_RECORDS"
                                # We can't know which, so just mark as SUCCESS to skip
                                self.village_statuses[v_val].status = "SUCCESS"

                        initial_completed = len(completed_villages)
                        self.add_log(f"Resuming download ({initial_completed} already completed)", "info")

                except Exception as e:
                    self.add_log(f"Warning: Could not read progress file: {e}", "warning")

            # Use ONLY selected_villages (set by selection dialog)
            if not hasattr(self, 'selected_villages') or not self.selected_villages:
                self.add_log("ERROR: No villages selected!", "error")
                messagebox.showerror("Error", "No villages selected. Please select villages first.")
                self.download_btn.configure(state="normal", text="START DOWNLOAD")
                return

            # Filter out completed villages
            villages_to_download = [
                v for v in self.selected_villages
                if v['value'] not in completed_villages
            ]

            total_villages = len(self.selected_villages)
            self.add_log(f"Total selected: {total_villages}", "info")
            self.add_log(f"Already completed: {initial_completed}", "info")
            self.add_log(f"Queueing {len(villages_to_download)} villages for download...", "info")

            # Call the new generic loop
            # This function will now handle all UI updates and button changes
            self._run_download_loop(villages_to_download, initial_completed)

        except Exception as e:
            self.add_log(f"✗ Critical Download error: {str(e)}", "error")
            import traceback
            self.add_log(traceback.format_exc(), "error")
            self.download_btn.configure(state="normal", text="🔄 RETRY DOWNLOAD")

    def _run_download_loop(self, villages_to_process, initial_completed=0):
        """
        Private helper to run the actual download loop for a given list of villages.
        This can be called by the initial download or the retry download.
        """
        if not villages_to_process:
            self.add_log("No villages in queue to process.", "info")
            # Still need to check for errors from previous runs

        # Get total number of villages we *ever* selected, for progress bar context
        total_selected_villages = len(self.selected_villages)

        # These are counters *for this batch only*
        batch_downloaded = 0
        batch_no_records = 0
        batch_errors = 0

        # Get the progress file to update it
        progress_file = self.working_folder / "download_progress.json"

        # We need the set of completed villages to add to it
        completed_villages = set()
        if progress_file.exists():
            try:
                with open(progress_file, 'r') as f:
                    progress = json.load(f)
                    completed_villages = set(progress.get('completed', []))
            except Exception as e:
                self.add_log(f"Warning: Could not read progress file: {e}", "warning")

        # This is the list we are actually looping over
        total_in_this_batch = len(villages_to_process)

        for idx, village in enumerate(villages_to_process, 1):
            status_obj = self.village_statuses[village['value']]
            try:
                # Update progress bar
                # Count *all* non-pending villages for the progress label
                current_processed = sum(1 for v in self.village_statuses.values() if v.status != "PENDING" and v.status != "DOWNLOADING")

                self.add_log(f"\n[{idx}/{total_in_this_batch} (Batch) | {current_processed}/{total_selected_villages} (Total)] Processing: {village['name']}", "info")

                status_obj.status = "DOWNLOADING"

                # Update global progress label
                self.progress_label.configure(
                    text=f"Total: {total_selected_villages} | Processing: {village['name']}..."
                )

                result = self.download_single_village(village)

                if result == "SUCCESS":
                    batch_downloaded += 1
                    status_obj.status = "SUCCESS"
                    completed_villages.add(village['value'])
                    self.add_log(f"  ✓ {village['name']} - Downloaded successfully", "success")
                elif result == "NO_RECORDS":
                    batch_no_records += 1
                    status_obj.status = "NO_RECORDS"
                    completed_villages.add(village['value'])
                    self.add_log(f"  ! {village['name']} - NO RECORDS FOUND", "warning")
                else:
                    batch_errors += 1
                    status_obj.status = "ERROR"
                    status_obj.error_msg = "Download failed (see log)" # Store error
                    self.add_log(f"  ✗ {village['name']} - Error occurred", "error")

                # Save progress immediately after each village
                try:
                    with open(progress_file, 'w') as f:
                        json.dump({'completed': list(completed_villages)}, f)
                except Exception as e:
                     self.add_log(f"Warning: Failed to save progress: {e}", "warning")

            except Exception as e:
                batch_errors += 1
                status_obj.status = "ERROR"
                status_obj.error_msg = str(e)
                self.add_log(f"  ✗ {village['name']} - Critical Exception: {str(e)}", "error")

        # --- Loop finished ---

        # Final count of ALL statuses from our "source of truth"
        final_success = sum(1 for v in self.village_statuses.values() if v.status == "SUCCESS")
        final_no_records = sum(1 for v in self.village_statuses.values() if v.status == "NO_RECORDS")
        final_errors = sum(1 for v in self.village_statuses.values() if v.status == "ERROR")
        total_processed = final_success + final_no_records + final_errors

        self.add_log("="*60, "info")
        self.add_log("BATCH DOWNLOAD COMPLETE!", "success" if final_errors == 0 else "warning")
        self.add_log(f"Total Processed (all time): {total_processed}/{total_selected_villages}", "info")
        self.add_log(f"✓ Downloaded: {final_success}", "success")
        self.add_log(f"! No Records: {final_no_records}", "warning")
        self.add_log(f"✗ Errors: {final_errors}", "error")
        self.add_log("="*60, "info")

        self.progress_label.configure(
            text=f"Total: {total_selected_villages} | Downloaded: {final_success} | No Data: {final_no_records} | Errors: {final_errors}"
        )

        # --- DYNAMIC BUTTON LOGIC ---
        if final_errors > 0:
            self.add_log(f"Found {final_errors} errors. Enable retry button.", "warning")
            self.download_btn.configure(
                text=f"🔄 RETRY {final_errors} ERROR(S)",
                command=self.start_retry_thread, # NEW command
                state="normal",
                fg_color=WARNING_YELLOW, # Yellow
                text_color="black",
                hover_color="#dd8800"
            )
        else:
            self.add_log("All villages processed successfully.", "success")
            self.download_btn.configure(
                text="✓ ALL DOWNLOADS COMPLETE",
                state="disabled",
                fg_color=SUCCESS_GREEN,
                text_color="black"
            )
            # All done, enable next step
            self.add_log("\n🎯 Ready for Data Processing!", "info")
            self.add_log("   You can upload offline files OR skip to proceed", "info")
            self.offline_btn.configure(state="normal")
            self.skip_upload_btn.configure(state="normal")

        # Disable sleep prevention, export log PDF, and play download complete audio
        prevent_sleep(enable=False)
        self.add_log("💤 Sleep prevention DISABLED - download complete", "info")
        self.export_download_log_pdf()
        play_audio("villagedownload.wav")

        return batch_downloaded, batch_no_records, batch_errors

    def open_deposit_configuration_dialog(self):
        """Polished deposit configuration dialog with Save/Load"""
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Deposit Configuration")
        dialog.geometry("800x750")
        dialog.configure(fg_color="#1C2B4B")  # DEEP_BASE
        dialog.grab_set()
        dialog.focus()

        # Make ENTIRE dialog scrollable
        main_scroll = ctk.CTkScrollableFrame(
            dialog,
            fg_color="#1C2B4B",
            scrollbar_button_color="#4A90E2"
        )
        main_scroll.pack(fill="both", expand=True, padx=0, pady=0)

        # Header
        header = ctk.CTkLabel(
            main_scroll,
            text="💰 DEPOSIT CONFIGURATION",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#4A90E2"  # HIGHLIGHT
        )
        header.pack(pady=15)

        # ============================================================================
        # SAVED CONFIGURATIONS SECTION
        # ============================================================================
        saved_frame = ctk.CTkFrame(main_scroll, fg_color="#0E1B33")
        saved_frame.pack(fill="x", padx=40, pady=10)

        ctk.CTkLabel(
            saved_frame,
            text="Saved Configurations",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#ffffff"
        ).pack(pady=(10, 5))

        # Dropdown for saved configs
        self.deposit_configs = self.load_deposit_config()
        config_names = list(self.deposit_configs.keys())
        
        select_config_var = ctk.StringVar(value="Select Saved Config..." if config_names else "No Saved Configs")

        config_dropdown = ctk.CTkOptionMenu(
            saved_frame,
            values=config_names if config_names else ["No Saved Configs"],
            variable=select_config_var,
            width=300,
            fg_color="#1C2B4B",
            button_color="#4A90E2",
            button_hover_color="#357ABD"
        )
        config_dropdown.pack(pady=5)

        btn_row = ctk.CTkFrame(saved_frame, fg_color="transparent")
        btn_row.pack(pady=10)

        # Forward declarations for UI update functions
        deposit_mode = ctk.StringVar(value="single")
        config_frame = ctk.CTkFrame(main_scroll, fg_color="#0E1B33") # Placeholder
        
        def update_config_ui():
            pass # Will be defined later

        def load_selected_config():
            name = select_config_var.get()
            if name in self.deposit_configs:
                config = self.deposit_configs[name]
                
                # Set mode
                mode = config.get('mode', 'single')
                deposit_mode.set(mode)
                
                # Update UI to reflect mode
                update_config_ui()
                
                # If multiple, set dates
                if mode == 'multiple':
                    saved_dates = config.get('dates', [])
                    # We need to wait for UI to update before setting checkboxes
                    # Access date_vars from config_frame
                    if hasattr(config_frame, 'date_vars'):
                        for date_str, var in config_frame.date_vars.items():
                            if date_str in saved_dates:
                                var.set(True)
                            else:
                                var.set(False)
                
                messagebox.showinfo("Loaded", f"Configuration '{name}' loaded!")
            else:
                messagebox.showwarning("Error", "Please select a valid configuration")

        def save_current_config_dialog():
            dialog = ctk.CTkInputDialog(text="Enter name for this configuration:", title="Save Configuration")
            name = dialog.get_input()
            if name:
                # Gather current state
                mode = deposit_mode.get()
                config_data = {'mode': mode}
                
                if mode == 'multiple':
                    if hasattr(config_frame, 'date_vars'):
                        selected_dates = [d for d, v in config_frame.date_vars.items() if v.get()]
                        config_data['dates'] = selected_dates
                
                self.save_deposit_config(name, config_data)
                
                # Refresh dropdown
                self.deposit_configs = self.load_deposit_config()
                new_values = list(self.deposit_configs.keys())
                config_dropdown.configure(values=new_values)
                select_config_var.set(name)
                messagebox.showinfo("Saved", f"Configuration '{name}' saved!")

        def delete_selected_config():
            name = select_config_var.get()
            if name in self.deposit_configs:
                if messagebox.askyesno("Confirm", f"Delete configuration '{name}'?"):
                    self.delete_deposit_config(name)
                    
                    # Refresh dropdown
                    self.deposit_configs = self.load_deposit_config()
                    new_values = list(self.deposit_configs.keys())
                    config_dropdown.configure(values=new_values if new_values else ["No Saved Configs"])
                    select_config_var.set(new_values[0] if new_values else "No Saved Configs")
            else:
                messagebox.showwarning("Error", "Please select a valid configuration")

        ctk.CTkButton(btn_row, text="📂 Load", command=load_selected_config, width=80, fg_color="#4A90E2").pack(side="left", padx=5)
        ctk.CTkButton(btn_row, text="💾 Save", command=save_current_config_dialog, width=80, fg_color="#00aa00").pack(side="left", padx=5)
        ctk.CTkButton(btn_row, text="🗑️ Delete", command=delete_selected_config, width=80, fg_color="#cc0000").pack(side="left", padx=5)

        # ============================================================================
        # MODE SELECTION
        # ============================================================================
        mode_frame = ctk.CTkFrame(main_scroll, fg_color="#0E1B33")
        mode_frame.pack(fill="x", padx=40, pady=10)

        mode_label = ctk.CTkLabel(
            mode_frame,
            text="Select Deposit Mode:",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#ffffff"
        )
        mode_label.pack(pady=10)

        # Single deposit option
        single_frame = ctk.CTkFrame(mode_frame, fg_color="transparent")
        single_frame.pack(fill="x", padx=20, pady=5)

        single_radio = ctk.CTkRadioButton(
            single_frame,
            text="",
            variable=deposit_mode,
            value="single",
            font=ctk.CTkFont(size=13)
        )
        single_radio.pack(side="left")

        single_label = ctk.CTkLabel(
            single_frame,
            text="📌 SINGLE DEPOSIT (Most Common)\n   All collections deposited on last transaction date",
            font=ctk.CTkFont(size=13),
            text_color="#ffffff",
            justify="left"
        )
        single_label.pack(side="left", padx=10)

        # Multiple deposits option
        multiple_frame = ctk.CTkFrame(mode_frame, fg_color="transparent")
        multiple_frame.pack(fill="x", padx=20, pady=5)

        multiple_radio = ctk.CTkRadioButton(
            multiple_frame,
            text="",
            variable=deposit_mode,
            value="multiple",
            font=ctk.CTkFont(size=13)
        )
        multiple_radio.pack(side="left")

        multiple_label = ctk.CTkLabel(
            multiple_frame,
            text="📌 MULTIPLE DEPOSITS\n   Collections deposited on different dates throughout the period",
            font=ctk.CTkFont(size=13),
            text_color="#ffffff",
            justify="left"
        )
        multiple_label.pack(side="left", padx=10)

        # ============================================================================
        # CONFIGURATION AREA
        # ============================================================================
        # Re-create config_frame properly attached to parent
        config_frame.destroy() # Destroy placeholder
        config_frame = ctk.CTkFrame(main_scroll, fg_color="#0E1B33")
        config_frame.pack(fill="x", padx=40, pady=10)

        def update_config_ui_impl():
            """Update UI based on selected mode"""
            # Clear config frame
            for widget in config_frame.winfo_children():
                widget.destroy()

            if deposit_mode.get() == "single":
                # SINGLE DEPOSIT MODE
                info = ctk.CTkLabel(
                    config_frame,
                    text="System will automatically use the LAST TRANSACTION DATE as deposit date.",
                    font=ctk.CTkFont(size=13),
                    text_color="#cccccc"
                )
                info.pack(pady=30)

                # Get last date from transactions
                if hasattr(self, 'transactions_data') and len(self.transactions_data) > 0:
                    last_date = self.transactions_data['date'].max()
                    last_date_str = last_date.strftime('%d-%m-%Y')
                else:
                    last_date_str = self.to_date  # Fallback to user input

                date_display = ctk.CTkFrame(config_frame, fg_color="#1C2B4B")
                date_display.pack(pady=20, padx=40, fill="x")

                ctk.CTkLabel(
                    date_display,
                    text=f"📅 Deposit Date: {last_date_str}",
                    font=ctk.CTkFont(size=18, weight="bold"),
                    text_color="#00ff00"
                ).pack(pady=15)

                # Show what will be generated
                outputs_frame = ctk.CTkFrame(config_frame, fg_color="#1C2B4B")
                outputs_frame.pack(pady=20, padx=40, fill="x")

                ctk.CTkLabel(
                    outputs_frame,
                    text="Generated Outputs:",
                    font=ctk.CTkFont(size=13, weight="bold"),
                    text_color="#ffffff"
                ).pack(pady=10)

                outputs = [
                    f"✓ 1 I-FORM ({self.from_date} to {last_date_str})",
                    f"✓ 1 SADARSIHA (deposit on {last_date_str})",
                    f"✓ 1 CASHBOOK (deposit on {last_date_str})",
                    f"✓ 1 VILLAGEWARI (deposit on {last_date_str})"
                ]

                for output in outputs:
                    ctk.CTkLabel(
                        outputs_frame,
                        text=output,
                        font=ctk.CTkFont(size=12),
                        text_color="#00ff00",
                        anchor="w"
                    ).pack(anchor="w", padx=20, pady=2)

            else:
                # MULTIPLE DEPOSITS MODE
                info = ctk.CTkLabel(
                    config_frame,
                    text="Select deposit dates from available transaction dates:",
                    font=ctk.CTkFont(size=13),
                    text_color="#cccccc"
                )
                info.pack(pady=15)

                # Use dates from date matching (already standardized by user)
                unique_dates = []
                if hasattr(self, 'date_mapping') and self.date_mapping:
                    # Get the standardized dates from date mapping
                    from datetime import datetime
                    for standardized_date_str in self.date_mapping.values():
                        try:
                            # Parse DD-MM-YYYY to date object
                            date_obj = datetime.strptime(standardized_date_str, '%d-%m-%Y').date()
                            unique_dates.append(date_obj)
                        except:
                            pass
                    unique_dates = sorted(set(unique_dates))
                elif hasattr(self, 'transactions_data') and len(self.transactions_data) > 0:
                    # Fallback: extract from transactions
                    unique_dates = sorted(self.transactions_data['date'].dt.date.unique())
                else:
                    # No dates available
                    unique_dates = []

                # Scrollable list of dates with checkboxes
                dates_scroll = ctk.CTkScrollableFrame(
                    config_frame,
                    fg_color="#1C2B4B",
                    height=200
                )
                dates_scroll.pack(fill="both", expand=False, padx=20, pady=10)

                date_vars = {}

                for date in unique_dates:
                    date_str = date.strftime('%d-%m-%Y')
                    var = ctk.BooleanVar(value=False)
                    checkbox = ctk.CTkCheckBox(
                        dates_scroll,
                        text=date_str,
                        variable=var,
                        font=ctk.CTkFont(size=12),
                        text_color="#ffffff"
                    )
                    checkbox.pack(anchor="w", pady=3, padx=10)
                    date_vars[date_str] = var

                config_frame.date_vars = date_vars

                # Show summary
                def update_summary():
                    selected_count = sum(1 for v in date_vars.values() if v.get())
                    summary_text = f"Selected: {selected_count} deposit dates\n\n"
                    summary_text += f"Generated Outputs:\n"
                    summary_text += f"✓ {selected_count} I-FORMs (one per deposit period)\n"
                    summary_text += f"✓ 1 SADARSIHA (with {selected_count} deposit resets)\n"
                    summary_text += f"✓ 1 CASHBOOK (with {selected_count} deposit resets)\n"
                    summary_text += f"✓ 1 VILLAGEWARI (with {selected_count} deposit resets)"
                    summary_label.configure(text=summary_text)

                # Summary frame (outside scrollable area)
                summary_frame = ctk.CTkFrame(config_frame, fg_color="#1C2B4B")
                summary_frame.pack(pady=10, padx=20, fill="x")

                summary_label = ctk.CTkLabel(
                    summary_frame,
                    text="Selected: 0 deposit dates",
                    font=ctk.CTkFont(size=12),
                    text_color="#ffaa00",
                    justify="left"
                )
                summary_label.pack(pady=10)

                # Update summary when checkboxes change
                for var in date_vars.values():
                    var.trace_add("write", lambda *args: update_summary())

        # Bind the implementation to the forward declaration
        update_config_ui = update_config_ui_impl

        # Update UI when mode changes
        single_radio.configure(command=update_config_ui)
        multiple_radio.configure(command=update_config_ui)

        # Initialize UI
        update_config_ui()

        # Bottom buttons (inside scrollable frame so always accessible)
        button_frame = ctk.CTkFrame(main_scroll, fg_color="transparent")
        button_frame.pack(fill="x", padx=40, pady=20)

        def save_deposit_config():
            """Save deposit configuration"""
            mode = deposit_mode.get()

            if mode == "single":
                # Single deposit mode
                if hasattr(self, 'transactions_data') and len(self.transactions_data) > 0:
                    last_date = self.transactions_data['date'].max()
                    last_date_str = last_date.strftime('%Y-%m-%d')
                else:
                    # Convert DD-MM-YYYY to YYYY-MM-DD
                    parts = self.to_date.split('-')
                    last_date_str = f"{parts[2]}-{parts[1]}-{parts[0]}"

                self.deposit_periods = [last_date_str]
                self.deposit_mode = 'single'

                self.add_log(f"✓ Single deposit configured: {last_date_str}", "success")

            else:
                # Multiple deposits mode
                selected_dates = [
                    date_str for date_str, var in config_frame.date_vars.items()
                    if var.get()
                ]

                if not selected_dates:
                    messagebox.showerror("No Deposits", "Please select at least one deposit date")
                    return

                # Convert DD-MM-YYYY to YYYY-MM-DD
                self.deposit_periods = []
                for date_str in selected_dates:
                    parts = date_str.split('-')
                    yyyy_mm_dd = f"{parts[2]}-{parts[1]}-{parts[0]}"
                    self.deposit_periods.append(yyyy_mm_dd)

                self.deposit_periods = sorted(self.deposit_periods)
                self.deposit_mode = 'multiple'

                self.add_log(f"✓ Multiple deposits configured: {len(self.deposit_periods)} dates", "success")
                for dep in self.deposit_periods:
                    self.add_log(f"    • {dep}", "info")

            # Enable output generation
            self.generate_btn.configure(state="normal")
            self.add_log("\n🎯 Deposit configuration complete! Ready to generate outputs.", "success")

            # Export deposit dates to PDF
            self.export_deposit_dates_pdf()

            dialog.destroy()

        ctk.CTkButton(
            button_frame,
            text="✓ SAVE & CONTINUE",
            command=save_deposit_config,
            height=50,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#00ff00",
            text_color="black",
            hover_color="#00cc00"
        ).pack(fill="x")



    def process_outputs(self):
        """Process and generate all outputs using standalone generators"""
        try:
            self.generate_btn.configure(state="disabled", text="⏳ GENERATING...")

            # Ensure we have transaction data
            if not hasattr(self, 'transactions_data') or len(self.transactions_data) == 0:
                self.add_log("  ⚠️ No transaction data! Extracting now...", "warning")
                success = self.extract_transaction_data()
                if not success:
                    raise Exception("Failed to extract transaction data")

            self.add_log("\n" + "="*60, "info")
            self.add_log("GENERATING ALL OUTPUTS", "success")
            self.add_log("="*60, "info")

            # Import standalone generators
            from final_correct_iform import consolidate_all_data, group_by_village, calculate_derived_fields, generate_iform_excel
            from sadarsiha_generator import generate_sadarsiha
            from cashbook_generator import generate_cashbook
            from villagewari_generator import generate_villagewari

            # Prepare deposit dates
            deposit_dates = self.deposit_periods if hasattr(self, 'deposit_periods') else []
            deposit_mode = getattr(self, 'deposit_mode', 'single')

            output_files = []
            output_folder = self.get_generated_output_folder() or self.working_folder

            # Generate outputs based on deposit mode
            if deposit_mode == 'single':
                # SINGLE DEPOSIT MODE
                self.add_log("\nMode: SINGLE DEPOSIT", "info")
                self.add_log(f"Deposit Date: {deposit_dates[0] if deposit_dates else 'Last transaction date'}", "info")

                # 1. Generate I-FORM (entire period)
                self.add_log("\n1️⃣ Generating I-FORM...", "info")
                iform_file = output_folder / "I-FORM.xlsx"

                # Group transactions by village for I-FORM
                village_summary = self.transactions_data.groupby('village').agg({
                    'lr_arrear': 'sum',
                    'lr_current': 'sum',
                    'cess_arrear': 'sum',
                    'cess_current': 'sum',
                    'ncess_arrear': 'sum',
                    'ncess_current': 'sum',
                    'cbwr_arrear': 'sum',
                    'cbwr_current': 'sum',
                    'fwr_arrear': 'sum',
                    'fwr_current': 'sum',
                    'mr_arrear': 'sum',
                    'mr_current': 'sum',
                    'lr_interest': 'sum',
                    'cbwr_interest': 'sum',
                    'fwr_interest': 'sum',
                    'cess_interest': 'sum',
                    'ncess_interest': 'sum',
                    'dfees': 'sum',
                    'others': 'sum'
                }).reset_index()

                # Calculate derived fields
                village_summary['lr_interest_total'] = (
                    village_summary['lr_interest'] +
                    village_summary['cbwr_interest'] +
                    village_summary['fwr_interest']
                )
                village_summary['cess_interest_total'] = (
                    village_summary['cess_interest'] +
                    village_summary['ncess_interest']
                )
                village_summary['grand_total_calculated'] = (
                    village_summary['lr_arrear'] + village_summary['lr_current'] +
                    village_summary['cess_arrear'] + village_summary['cess_current'] +
                    village_summary['ncess_arrear'] + village_summary['ncess_current'] +
                    village_summary['cbwr_arrear'] + village_summary['cbwr_current'] +
                    village_summary['fwr_arrear'] + village_summary['fwr_current'] +
                    village_summary['mr_arrear'] + village_summary['mr_current'] +
                    village_summary['lr_interest_total'] + village_summary['cess_interest_total'] +
                    village_summary['dfees'] + village_summary['others']
                )

                generate_iform_excel(village_summary, str(iform_file))
                output_files.append(iform_file.name)
                self.add_log(f"   ✓ {iform_file.name}", "success")

                # 2. Generate SADARSIHA
                self.add_log("\n2️⃣ Generating SADARSIHA...", "info")
                sadarsiha_file = output_folder / "SADARSIHA.xlsx"
                generate_sadarsiha(self.transactions_data, deposit_dates, str(sadarsiha_file))
                output_files.append(sadarsiha_file.name)
                self.add_log(f"   ✓ {sadarsiha_file.name}", "success")

                # 3. Generate CASHBOOK
                self.add_log("\n3️⃣ Generating CASHBOOK...", "info")
                cashbook_file = output_folder / "CASHBOOK.xlsx"
                generate_cashbook(self.transactions_data, deposit_dates, str(cashbook_file))
                output_files.append(cashbook_file.name)
                self.add_log(f"   ✓ {cashbook_file.name}", "success")

                # 4. Generate VILLAGEWARI
                self.add_log("\n4️⃣ Generating VILLAGEWARI...", "info")
                villagewari_file = output_folder / "VILLAGEWARI.xlsx"
                generate_villagewari(self.transactions_data, deposit_dates, str(villagewari_file))
                output_files.append(villagewari_file.name)
                self.add_log(f"   ✓ {villagewari_file.name}", "success")

            else:
                # MULTIPLE DEPOSITS MODE
                self.add_log("\nMode: MULTIPLE DEPOSITS", "info")
                self.add_log(f"Deposit Dates: {len(deposit_dates)}", "info")

                # 1. Generate MULTIPLE I-FORMs (one per deposit period)
                self.add_log("\n1️⃣ Generating I-FORMs (one per deposit period)...", "info")

                # Convert deposit dates to datetime
                deposit_dates_dt = [pd.to_datetime(d) for d in deposit_dates]
                from_date_dt = self.transactions_data['date'].min()

                for idx, deposit_dt in enumerate(deposit_dates_dt, 1):
                    # Filter transactions for this period
                    to_date_dt = deposit_dt
                    period_transactions = self.transactions_data[
                        (self.transactions_data['date'] >= from_date_dt) &
                        (self.transactions_data['date'] <= to_date_dt)
                    ]

                    # Group by village
                    village_summary = period_transactions.groupby('village').agg({
                        'lr_arrear': 'sum',
                        'lr_current': 'sum',
                        'cess_arrear': 'sum',
                        'cess_current': 'sum',
                        'ncess_arrear': 'sum',
                        'ncess_current': 'sum',
                        'cbwr_arrear': 'sum',
                        'cbwr_current': 'sum',
                        'fwr_arrear': 'sum',
                        'fwr_current': 'sum',
                        'mr_arrear': 'sum',
                        'mr_current': 'sum',
                        'lr_interest': 'sum',
                        'cbwr_interest': 'sum',
                        'fwr_interest': 'sum',
                        'cess_interest': 'sum',
                        'ncess_interest': 'sum',
                        'dfees': 'sum',
                        'others': 'sum'
                    }).reset_index()

                    # Calculate derived fields
                    village_summary['lr_interest_total'] = (
                        village_summary['lr_interest'] +
                        village_summary['cbwr_interest'] +
                        village_summary['fwr_interest']
                    )
                    village_summary['cess_interest_total'] = (
                        village_summary['cess_interest'] +
                        village_summary['ncess_interest']
                    )
                    village_summary['grand_total_calculated'] = (
                        village_summary['lr_arrear'] + village_summary['lr_current'] +
                        village_summary['cess_arrear'] + village_summary['cess_current'] +
                        village_summary['ncess_arrear'] + village_summary['ncess_current'] +
                        village_summary['cbwr_arrear'] + village_summary['cbwr_current'] +
                        village_summary['fwr_arrear'] + village_summary['fwr_current'] +
                        village_summary['mr_arrear'] + village_summary['mr_current'] +
                        village_summary['lr_interest_total'] + village_summary['cess_interest_total'] +
                        village_summary['dfees'] + village_summary['others']
                    )

                    # Generate I-FORM for this period
                    iform_file = output_folder / f"I-FORM-PERIOD-{idx}.xlsx"
                    generate_iform_excel(village_summary, str(iform_file))
                    output_files.append(iform_file.name)
                    self.add_log(f"   ✓ {iform_file.name}", "success")

                    # Next period starts from day after this deposit
                    from_date_dt = to_date_dt + timedelta(days=1)

                # 2. Generate SADARSIHA (single file, multiple deposit resets)
                self.add_log("\n2️⃣ Generating SADARSIHA...", "info")
                sadarsiha_file = output_folder / "SADARSIHA.xlsx"
                generate_sadarsiha(self.transactions_data, deposit_dates, str(sadarsiha_file))
                output_files.append(sadarsiha_file.name)
                self.add_log(f"   ✓ {sadarsiha_file.name}", "success")

                # 3. Generate CASHBOOK (single file, multiple deposit resets)
                self.add_log("\n3️⃣ Generating CASHBOOK...", "info")
                cashbook_file = output_folder / "CASHBOOK.xlsx"
                generate_cashbook(self.transactions_data, deposit_dates, str(cashbook_file))
                output_files.append(cashbook_file.name)
                self.add_log(f"   ✓ {cashbook_file.name}", "success")

                # 4. Generate VILLAGEWARI (single file, multiple deposit resets)
                self.add_log("\n4️⃣ Generating VILLAGEWARI...", "info")
                villagewari_file = output_folder / "VILLAGEWARI.xlsx"
                generate_villagewari(self.transactions_data, deposit_dates, str(villagewari_file))
                output_files.append(villagewari_file.name)
                self.add_log(f"   ✓ {villagewari_file.name}", "success")

            # Final summary
            self.add_log("\n" + "="*60, "info")
            self.add_log("✅ ALL OUTPUTS GENERATED SUCCESSFULLY!", "success")
            self.add_log("="*60, "info")
            self.add_log(f"\n📁 Output Location:\n   {output_folder}", "success")
            self.add_log(f"\n📊 Files Generated: {len(output_files)}", "success")
            for filename in output_files:
                self.add_log(f"  ✓ {filename}", "info")
            self.add_log("="*60, "info")

            self.generate_btn.configure(text="✓ OUTPUTS GENERATED")

            # Play outputs complete audio
            play_audio("output2.wav")

            # Show completion message
            messagebox.showinfo(
                "Success!",
                f"All outputs generated successfully!\n\n"
                f"Location: {output_folder}\n\n"
                f"Files created: {len(output_files)}"
            )

        except Exception as e:
            self.add_log(f"\n✗ Error generating outputs: {str(e)}", "error")
            import traceback
            self.add_log(traceback.format_exc(), "error")
            self.generate_btn.configure(state="normal", text="🔄 RETRY GENERATION")

    def consolidate_data(self):
        """Consolidate all data sources - calls the main consolidation function"""
        try:
            # Call the comprehensive consolidation function
            self.consolidated_data = self.consolidate_all_data()

            if self.consolidated_data is None or len(self.consolidated_data) == 0:
                raise Exception("No data to consolidate. Please ensure portal downloads or offline files are available.")

        except Exception as e:
            self.add_log(f"  ✗ Error consolidating data: {str(e)}", "error")
            raise

    def generate_i_form(self, output_path, period_index):
        """Generate I-Form with Abstract - 18 columns + Abstract section"""
        try:
            if self.consolidated_data is None or len(self.consolidated_data) == 0:
                self.add_log("  ⚠ No data to generate I-Form", "warning")
                return

            # Filter data by period if needed
            df = self.consolidated_data.copy()

            # Determine period dates
            if period_index > 0 and self.deposit_periods:
                # This is a specific deposit period
                if period_index == 1:
                    start_date = pd.to_datetime(self.from_date, format='%d-%m-%Y')
                    end_date = pd.to_datetime(self.deposit_periods[0], format='%d-%m-%Y')
                else:
                    start_date = pd.to_datetime(self.deposit_periods[period_index - 2], format='%d-%m-%Y') + pd.Timedelta(days=1)
                    end_date = pd.to_datetime(self.deposit_periods[period_index - 1], format='%d-%m-%Y')

                df['Payment Date'] = pd.to_datetime(df['Payment Date'])
                df = df[(df['Payment Date'] >= start_date) & (df['Payment Date'] <= end_date)]
                period_label = f"{start_date.strftime('%d-%m-%Y')} to {end_date.strftime('%d-%m-%Y')}"
            else:
                # Full period
                period_label = f"{self.from_date} to {self.to_date}"

            if len(df) == 0:
                self.add_log(f"  ⚠ No data for period {period_index}", "warning")
                return

            # Create rows list
            rows = []

            # Header rows
            rows.append(['DESGINED BY SUSHANT'] + [''] * 17)  # 18 cols total
            rows.append([f'I FORM FOR THE MONTH OF {period_label}'] + [''] * 17)
            rows.append([''] * 18)

            # Column headers
            headers = ['Village', 'RENT ARREAR', 'RENT CURRENT', '.CESS ARREAR', '.CESS CURRENT',
                      '.NCESS ARREAR', '.NCESS CURRENT', '.CBWR ARREAR', '.CBWR CURRENT',
                      'FWR ARREAR', 'FWR CURRENT', '.MR ARREAR', '.MR CURRENT',
                      '.LR INTREST', '.CESS INTREST', '.DFEES', '.OTHERS', '.TOTAL']
            rows.append(headers)

            # Group by village and sum
            villages = df['Village'].unique()

            # Initialize totals for grand total row
            grand_totals = [0] * 17  # All columns except Village

            for village in sorted(villages):
                village_data = df[df['Village'] == village]

                # Calculate sums for each column
                rent_arr = village_data['RENT ARREAR'].fillna(0).sum()
                rent_curr = village_data['RENT CURRENT'].fillna(0).sum()
                cess_arr = village_data['CESS ARREAR'].fillna(0).sum()
                cess_curr = village_data['CESS CURRENT'].fillna(0).sum()
                ncess_arr = village_data['NCESS ARREAR'].fillna(0).sum()
                ncess_curr = village_data['NCESS CURRENT'].fillna(0).sum()
                cbwr_arr = village_data['CBWR ARREAR'].fillna(0).sum()
                cbwr_curr = village_data['CBWR CURRENT'].fillna(0).sum()
                fwr_arr = village_data['FWR ARREAR'].fillna(0).sum()
                fwr_curr = village_data['FWR CURRENT'].fillna(0).sum()
                mr_arr = village_data['MR ARREAR'].fillna(0).sum()
                mr_curr = village_data.get('MR CURRENT', village_data.get('MR CURRENT ', pd.Series([0]))).fillna(0).sum()

                # LR Interest = Rent Interest + CBWR Interest + FWR Interest
                lr_intrest = village_data.apply(lambda x: self._safe_sum([
                    x.get('RENT INTEREST', 0),
                    x.get('LR INTREST', 0),
                    x.get('CBWR INTEREST', 0),
                    x.get('FWR INTEREST', 0)
                ]), axis=1).sum()

                # CESS Interest = Cess Interest + Ncess Interest
                cess_intrest = village_data.apply(lambda x: self._safe_sum([
                    x.get('CESS INTEREST', 0),
                    x.get('CESS INTREST', 0),
                    x.get('NCESS INTEREST', 0)
                ]), axis=1).sum()

                dfees = village_data['DFEES'].fillna(0).sum()
                others = village_data['OTHERS'].fillna(0).sum()
                total = village_data['Grand Total'].fillna(0).sum()

                village_row = [village, rent_arr, rent_curr, cess_arr, cess_curr,
                              ncess_arr, ncess_curr, cbwr_arr, cbwr_curr,
                              fwr_arr, fwr_curr, mr_arr, mr_curr,
                              lr_intrest, cess_intrest, dfees, others, total]
                rows.append(village_row)

                # Add to grand totals
                for i in range(17):
                    grand_totals[i] += village_row[i + 1]

            # Add Grand Total row
            grand_total_row = ['Grand Total'] + grand_totals
            rows.append(grand_total_row)

            # Add blank rows
            rows.append([''] * 18)
            rows.append([''] * 18)

            # Add ABSTRACT section
            rows.append(['', 'ABSTRACT'] + [''] * 16)
            abstract_headers = ['', 'items', 'ARREAR', 'CURRENT', 'OTHER', 'TOTAL'] + [''] * 12
            rows.append(abstract_headers)

            # Calculate Abstract rows
            lr_arr = grand_totals[0]  # RENT ARREAR
            lr_curr = grand_totals[1]  # RENT CURRENT
            lr_other = grand_totals[12]  # .LR INTREST
            lr_total = lr_arr + lr_curr + lr_other

            cess_arr = grand_totals[2] + grand_totals[4]  # .CESS ARREAR + .NCESS ARREAR
            cess_curr = grand_totals[3] + grand_totals[5]  # .CESS CURRENT + .NCESS CURRENT
            cess_other = grand_totals[13]  # .CESS INTREST
            cess_total = cess_arr + cess_curr + cess_other

            ncess_arr = grand_totals[4]  # .NCESS ARREAR
            ncess_curr = grand_totals[5]  # .NCESS CURRENT
            ncess_other = 0
            ncess_total = ncess_arr + ncess_curr

            cbwr_arr = grand_totals[6]  # .CBWR ARREAR
            cbwr_curr = grand_totals[7]  # .CBWR CURRENT
            cbwr_other = 0
            cbwr_total = cbwr_arr + cbwr_curr

            fwr_arr = grand_totals[8]  # FWR ARREAR
            fwr_curr = grand_totals[9]  # FWR CURRENT
            fwr_other = 0
            fwr_total = fwr_arr + fwr_curr

            mr_arr = grand_totals[10]  # .MR ARREAR
            mr_curr = grand_totals[11]  # .MR CURRENT
            mr_other = 0
            mr_total = mr_arr + mr_curr

            interest_arr = 0
            interest_curr = 0
            interest_other = grand_totals[12] + grand_totals[13]  # LR + CESS interest
            interest_total = interest_other

            others_arr = 0
            others_curr = 0
            others_other = grand_totals[14] + grand_totals[15]  # DFEES + OTHERS
            others_total = others_other

            abstract_total_arr = lr_arr + cess_arr + cbwr_arr + fwr_arr + mr_arr
            abstract_total_curr = lr_curr + cess_curr + cbwr_curr + fwr_curr + mr_curr
            abstract_total_other = lr_other + cess_other + interest_other + others_other
            abstract_grand_total = abstract_total_arr + abstract_total_curr + abstract_total_other

            # Add abstract rows
            rows.append(['', '1', 'L.R', lr_arr, lr_curr, lr_other, lr_total] + [''] * 12)
            rows.append(['', '2', 'CESS', cess_arr, cess_curr, cess_other, cess_total] + [''] * 12)
            rows.append(['', '3', 'NCESS', ncess_arr, ncess_curr, ncess_other, ncess_total] + [''] * 12)
            rows.append(['', '4', 'CBWR', cbwr_arr, cbwr_curr, cbwr_other, cbwr_total] + [''] * 12)
            rows.append(['', '5', 'FWR', fwr_arr, fwr_curr, fwr_other, fwr_total] + [''] * 12)
            rows.append(['', '6', 'MR', mr_arr, mr_curr, mr_other, mr_total] + [''] * 12)
            rows.append(['', '7', 'Interest', interest_arr, interest_curr, interest_other, interest_total] + [''] * 12)
            rows.append(['', '8', 'Others', others_arr, others_curr, others_other, others_total] + [''] * 12)
            rows.append(['', '', 'Grand Total', abstract_total_arr, abstract_total_curr, abstract_total_other, abstract_grand_total] + [''] * 12)

            # Create DataFrame and save
            output_df = pd.DataFrame(rows)
            output_df.to_excel(output_path, index=False, header=False)

            self.add_log(f"  ✓ I-Form created for {len(villages)} villages (period {period_index})", "success")

        except Exception as e:
            self.add_log(f"  ✗ Error creating I-Form: {str(e)}", "error")
            import traceback
            self.add_log(f"  Traceback: {traceback.format_exc()}", "error")
            raise

    def generate_cashbook(self, output_path):
        """Generate Cashbook - 4 rows per day with amount in words"""
        try:
            if self.consolidated_data is None or len(self.consolidated_data) == 0:
                self.add_log("  ⚠ No data to generate Cashbook", "warning")
                return

            # Create rows list
            rows = []

            # Header rows
            rows.append(['', 'DESGINED BY SUSHANT'] + [''] * 7)  # 9 cols total
            rows.append([''] * 9)
            rows.append([''] * 9)

            # Column headers
            headers = ['', 'Date', 'Collection Details', '', 'Amount', 'Date', 'Expense Details', 'Amount', 'Remarks']
            rows.append(headers)

            # Sort data by date
            df = self.consolidated_data.copy()
            df['Payment Date'] = pd.to_datetime(df['Payment Date'])
            df = df.sort_values('Payment Date')

            # Group by date
            dates = df['Payment Date'].dt.date.unique()

            # Running balance tracking with deposit logic
            running_balance = 0

            for date in dates:
                date_data = df[df['Payment Date'].dt.date == date]
                today_collection = date_data['Grand Total'].fillna(0).sum()

                # Calculate opening balance (previous day's closing OR 0 if reset)
                opening_balance = running_balance

                # Calculate closing balance
                closing_balance = opening_balance + today_collection

                # Check if deposit on this date
                deposited = 0
                date_str = date.strftime('%d-%m-%Y')
                if self.deposit_periods and date_str in self.deposit_periods:
                    deposited = closing_balance
                    # Next day will start with 0
                    running_balance = 0
                else:
                    running_balance = closing_balance

                # Convert amount to words
                try:
                    amount_words = num2words(int(closing_balance), lang='en').title()
                    # Clean up the words
                    amount_words = amount_words.replace(',', '')
                    amount_words = amount_words.replace('-', ' ')
                    amount_words = amount_words + " Ruppes"
                except:
                    amount_words = f"{int(closing_balance)} Ruppes"

                # Row 1: Opening balance / Expense
                row1 = ['', pd.to_datetime(date), 'Opening Balance', '', opening_balance,
                       pd.to_datetime(date), 'Expense', 0, '']
                rows.append(row1)

                # Row 2: Collection / Closing balance
                row2 = ['', '', 'Collection as per Sadarsiha', '', today_collection,
                       '', 'Closing Balance', closing_balance, '']
                rows.append(row2)

                # Row 3: G.Total / G.Total
                row3 = ['', '', 'G.Total', '', closing_balance,
                       '', 'G.Total', closing_balance, '']
                rows.append(row3)

                # Row 4: Amount in words
                row4 = ['', '', amount_words, '', '', '', '', '', '']
                rows.append(row4)

            # Create DataFrame and save
            output_df = pd.DataFrame(rows)
            output_df.to_excel(output_path, index=False, header=False)

            self.add_log(f"  ✓ Cashbook created for {len(dates)} days", "success")

        except Exception as e:
            self.add_log(f"  ✗ Error creating Cashbook: {str(e)}", "error")
            import traceback
            self.add_log(f"  Traceback: {traceback.format_exc()}", "error")
            raise

    def generate_sadarsiha(self, output_path):
        """Generate Sadarsiha - Transaction-level register with daily totals"""
        try:
            if self.consolidated_data is None or len(self.consolidated_data) == 0:
                self.add_log("  ⚠ No data to generate Sadarsiha", "warning")
                return

            # Create rows list (we'll build row by row)
            rows = []

            # Header rows
            rows.append(['DESGINED BY SUSHANT'] + [''] * 14)  # 15 cols total
            rows.append([''] * 15)
            rows.append([''] * 15)

            # Column headers (15 cols with blank col 0)
            headers = ['', 'date', 'Mr no', 'Village', 'RENT', '.CBWR', 'FWR', '.CESS', '.NCESS',
                      '.MR ARREAR', '.MR CURRENT', 'RENT INTREST', '.CESS INTREST', '.OTHERS2', '.TOTAL']
            rows.append(headers)

            # Sort data by date
            df = self.consolidated_data.copy()
            df['Payment Date'] = pd.to_datetime(df['Payment Date'])
            df = df.sort_values('Payment Date')

            # Group by date for daily totals
            dates = df['Payment Date'].dt.date.unique()

            for date in dates:
                date_data = df[df['Payment Date'].dt.date == date]

                # Add each transaction
                for idx, row_data in date_data.iterrows():
                    # Calculate values
                    rent_total = self._safe_sum([
                        row_data.get('RENT ARREAR', 0),
                        row_data.get('RENT CURRENT', 0)
                    ])

                    cbwr_total = self._safe_sum([
                        row_data.get('CBWR ARREAR', 0),
                        row_data.get('CBWR CURRENT', 0)
                    ])

                    fwr_total = self._safe_sum([
                        row_data.get('FWR ARREAR', 0),
                        row_data.get('FWR CURRENT', 0)
                    ])

                    cess_total = self._safe_sum([
                        row_data.get('CESS ARREAR', 0),
                        row_data.get('CESS CURRENT', 0)
                    ])

                    ncess_total = self._safe_sum([
                        row_data.get('NCESS ARREAR', 0),
                        row_data.get('NCESS CURRENT', 0)
                    ])

                    rent_interest = self._safe_sum([
                        row_data.get('RENT INTEREST', 0),
                        row_data.get('LR INTREST', 0),
                        row_data.get('CBWR INTEREST', 0),
                        row_data.get('FWR INTEREST', 0)
                    ])

                    cess_interest = self._safe_sum([
                        row_data.get('CESS INTEREST', 0),
                        row_data.get('CESS INTREST', 0),
                        row_data.get('NCESS INTEREST', 0)
                    ])

                    others = self._safe_sum([
                        row_data.get('DFEES', 0),
                        row_data.get('OTHERS', 0)
                    ])

                    transaction_row = [
                        '',  # Blank col 0
                        pd.to_datetime(row_data['Payment Date']),
                        row_data.get('Receipt Number', ''),
                        row_data.get('Village', ''),
                        rent_total,
                        cbwr_total,
                        fwr_total,
                        cess_total,
                        ncess_total,
                        row_data.get('MR ARREAR', 0),
                        row_data.get('MR CURRENT', row_data.get('MR CURRENT ', 0)),  # Handle space in column name
                        rent_interest,
                        cess_interest,
                        others,
                        row_data.get('Grand Total', 0)
                    ]
                    rows.append(transaction_row)

                # Add daily total row
                daily_total = [
                    '',  # Blank col 0
                    f"{date.strftime('%d-%m-%Y')} Total",
                    '', '',
                    date_data.apply(lambda x: self._safe_sum([x.get('RENT ARREAR', 0), x.get('RENT CURRENT', 0)]), axis=1).sum(),
                    date_data.apply(lambda x: self._safe_sum([x.get('CBWR ARREAR', 0), x.get('CBWR CURRENT', 0)]), axis=1).sum(),
                    date_data.apply(lambda x: self._safe_sum([x.get('FWR ARREAR', 0), x.get('FWR CURRENT', 0)]), axis=1).sum(),
                    date_data.apply(lambda x: self._safe_sum([x.get('CESS ARREAR', 0), x.get('CESS CURRENT', 0)]), axis=1).sum(),
                    date_data.apply(lambda x: self._safe_sum([x.get('NCESS ARREAR', 0), x.get('NCESS CURRENT', 0)]), axis=1).sum(),
                    date_data['MR ARREAR'].fillna(0).sum(),
                    date_data.get('MR CURRENT', date_data.get('MR CURRENT ', pd.Series([0]))).fillna(0).sum(),
                    date_data.apply(lambda x: self._safe_sum([x.get('RENT INTEREST', 0), x.get('LR INTREST', 0),
                                                               x.get('CBWR INTEREST', 0), x.get('FWR INTEREST', 0)]), axis=1).sum(),
                    date_data.apply(lambda x: self._safe_sum([x.get('CESS INTEREST', 0), x.get('CESS INTREST', 0),
                                                               x.get('NCESS INTEREST', 0)]), axis=1).sum(),
                    date_data.apply(lambda x: self._safe_sum([x.get('DFEES', 0), x.get('OTHERS', 0)]), axis=1).sum(),
                    date_data['Grand Total'].fillna(0).sum()
                ]
                rows.append(daily_total)

            # Create DataFrame and save
            output_df = pd.DataFrame(rows)
            output_df.to_excel(output_path, index=False, header=False)

            self.add_log(f"  ✓ Sadarsiha created with {len(df)} transactions", "success")

        except Exception as e:
            self.add_log(f"  ✗ Error creating Sadarsiha: {str(e)}", "error")
            import traceback
            self.add_log(f"  Traceback: {traceback.format_exc()}", "error")
            raise

    def _safe_sum(self, values):
        """Safely sum values, handling None and NaN"""
        return sum([float(v) if pd.notna(v) and v != '' else 0 for v in values])

    def generate_villagewari(self, output_path):
        """Generate Villagewari Siha - Transaction-level register grouped by village"""
        try:
            if self.consolidated_data is None or len(self.consolidated_data) == 0:
                self.add_log("  ⚠ No data to generate Villagewari", "warning")
                return

            # Create rows list
            rows = []

            # Header rows
            rows.append(['DESGINED BY SUSHANT'] + [''] * 18)  # 19 cols total
            rows.append([''] * 19)

            # Column headers (19 cols with blank col 0)
            headers = ['', 'Village', 'Date', 'Mr no', 'Khata no',
                      'RENT  ARREAR', 'RENT CURRENT', 'RENT TOTAL',
                      'CESS ARREAR', 'CESS CURRENT', 'CESS',
                      'NCESS ARREAR', 'NCESS CURRENT', 'NCESS',
                      'CBWR ARREAR', 'CBWR CURRENT', 'CBWR',
                      'LR INTREST', 'CESS INTREST', 'TOTAL']
            rows.append(headers)

            # Sort data by village, then date
            df = self.consolidated_data.copy()
            df['Payment Date'] = pd.to_datetime(df['Payment Date'])
            df = df.sort_values(['Village', 'Payment Date'])

            # Group by village
            villages = df['Village'].unique()

            for village in villages:
                village_data = df[df['Village'] == village]

                # Group by date within village
                dates = village_data['Payment Date'].dt.date.unique()

                for date in dates:
                    date_data = village_data[village_data['Payment Date'].dt.date == date]

                    # Add each transaction
                    for idx, row_data in date_data.iterrows():
                        rent_arr = row_data.get('RENT ARREAR', 0)
                        rent_curr = row_data.get('RENT CURRENT', 0)
                        rent_total = self._safe_sum([rent_arr, rent_curr])

                        cess_arr = row_data.get('CESS ARREAR', 0)
                        cess_curr = row_data.get('CESS CURRENT', 0)
                        cess_total = self._safe_sum([cess_arr, cess_curr])

                        ncess_arr = row_data.get('NCESS ARREAR', 0)
                        ncess_curr = row_data.get('NCESS CURRENT', 0)
                        ncess_total = self._safe_sum([ncess_arr, ncess_curr])

                        cbwr_arr = row_data.get('CBWR ARREAR', 0)
                        cbwr_curr = row_data.get('CBWR CURRENT', 0)
                        cbwr_total = self._safe_sum([cbwr_arr, cbwr_curr])

                        lr_interest = self._safe_sum([
                            row_data.get('RENT INTEREST', 0),
                            row_data.get('LR INTREST', 0),
                            row_data.get('CBWR INTEREST', 0),
                            row_data.get('FWR INTEREST', 0)
                        ])

                        cess_interest = self._safe_sum([
                            row_data.get('CESS INTEREST', 0),
                            row_data.get('CESS INTREST', 0),
                            row_data.get('NCESS INTEREST', 0)
                        ])

                        transaction_row = [
                            '',  # Blank col 0
                            village,
                            pd.to_datetime(row_data['Payment Date']),
                            row_data.get('Receipt Number', ''),
                            row_data.get('Khatiyan', row_data.get('Khata no', '')),
                            rent_arr, rent_curr, rent_total,
                            cess_arr, cess_curr, cess_total,
                            ncess_arr, ncess_curr, ncess_total,
                            cbwr_arr, cbwr_curr, cbwr_total,
                            lr_interest,
                            cess_interest,
                            row_data.get('Grand Total', 0)
                        ]
                        rows.append(transaction_row)

                    # Add daily total for this village-date
                    daily_total = [
                        '', village,
                        f"{date.strftime('%d-%m-%Y')} Total",
                        '', '',
                        date_data['RENT ARREAR'].fillna(0).sum(),
                        date_data['RENT CURRENT'].fillna(0).sum(),
                        date_data.apply(lambda x: self._safe_sum([x.get('RENT ARREAR', 0), x.get('RENT CURRENT', 0)]), axis=1).sum(),
                        date_data['CESS ARREAR'].fillna(0).sum(),
                        date_data['CESS CURRENT'].fillna(0).sum(),
                        date_data.apply(lambda x: self._safe_sum([x.get('CESS ARREAR', 0), x.get('CESS CURRENT', 0)]), axis=1).sum(),
                        date_data['NCESS ARREAR'].fillna(0).sum(),
                        date_data['NCESS CURRENT'].fillna(0).sum(),
                        date_data.apply(lambda x: self._safe_sum([x.get('NCESS ARREAR', 0), x.get('NCESS CURRENT', 0)]), axis=1).sum(),
                        date_data['CBWR ARREAR'].fillna(0).sum(),
                        date_data['CBWR CURRENT'].fillna(0).sum(),
                        date_data.apply(lambda x: self._safe_sum([x.get('CBWR ARREAR', 0), x.get('CBWR CURRENT', 0)]), axis=1).sum(),
                        date_data.apply(lambda x: self._safe_sum([x.get('RENT INTEREST', 0), x.get('LR INTREST', 0),
                                                                   x.get('CBWR INTEREST', 0), x.get('FWR INTEREST', 0)]), axis=1).sum(),
                        date_data.apply(lambda x: self._safe_sum([x.get('CESS INTEREST', 0), x.get('CESS INTREST', 0),
                                                                   x.get('NCESS INTEREST', 0)]), axis=1).sum(),
                        date_data['Grand Total'].fillna(0).sum()
                    ]
                    rows.append(daily_total)

                # Add village grand total
                village_total = [
                    '', village, '', '', '',
                    village_data['RENT ARREAR'].fillna(0).sum(),
                    village_data['RENT CURRENT'].fillna(0).sum(),
                    village_data.apply(lambda x: self._safe_sum([x.get('RENT ARREAR', 0), x.get('RENT CURRENT', 0)]), axis=1).sum(),
                    village_data['CESS ARREAR'].fillna(0).sum(),
                    village_data['CESS CURRENT'].fillna(0).sum(),
                    village_data.apply(lambda x: self._safe_sum([x.get('CESS ARREAR', 0), x.get('CESS CURRENT', 0)]), axis=1).sum(),
                    village_data['NCESS ARREAR'].fillna(0).sum(),
                    village_data['NCESS CURRENT'].fillna(0).sum(),
                    village_data.apply(lambda x: self._safe_sum([x.get('NCESS ARREAR', 0), x.get('NCESS CURRENT', 0)]), axis=1).sum(),
                    village_data['CBWR ARREAR'].fillna(0).sum(),
                    village_data['CBWR CURRENT'].fillna(0).sum(),
                    village_data.apply(lambda x: self._safe_sum([x.get('CBWR ARREAR', 0), x.get('CBWR CURRENT', 0)]), axis=1).sum(),
                    village_data.apply(lambda x: self._safe_sum([x.get('RENT INTEREST', 0), x.get('LR INTREST', 0),
                                                                 x.get('CBWR INTEREST', 0), x.get('FWR INTEREST', 0)]), axis=1).sum(),
                    village_data.apply(lambda x: self._safe_sum([x.get('CESS INTEREST', 0), x.get('CESS INTREST', 0),
                                                                 x.get('NCESS INTEREST', 0)]), axis=1).sum(),
                    village_data['Grand Total'].fillna(0).sum()
                ]
                rows.append(village_total)

            # Create DataFrame and save
            output_df = pd.DataFrame(rows)
            output_df.to_excel(output_path, index=False, header=False)

            self.add_log(f"  ✓ Villagewari created with {len(df)} transactions", "success")

        except Exception as e:
            self.add_log(f"  ✗ Error creating Villagewari: {str(e)}", "error")
            import traceback
            self.add_log(f"  Traceback: {traceback.format_exc()}", "error")
            raise

    def run(self):
        """Start the application"""
        self.root.mainloop()

def launch_main_app():
    """Launch main application after splash screen"""
    app = RevenueCollectionApp()
    app.run()

if __name__ == "__main__":
    # Show splash screen first
    import sys
    from splash_screen import show_splash

    if len(sys.argv) > 1 and sys.argv[1] == "--no-splash":
        # Allow skipping splash for testing
        launch_main_app()
    else:
        # Show splash animation, then launch app
        show_splash(str(resource_path("animation logo.mp4")), launch_main_app)
