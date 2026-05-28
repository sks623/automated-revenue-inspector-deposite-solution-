import datetime
import os
import platform
import socket
import sys

import requests


def get_app_data_path():
    """Get the AppData folder used for local, non-repo configuration."""
    app_data = os.getenv("APPDATA") or os.path.expanduser("~")
    path = os.path.join(app_data, "SKS_Revenue_System")
    os.makedirs(path, exist_ok=True)
    return path


class AnalyticsLogger:
    """Optional Google Sheets analytics.

    Analytics is disabled by default so the production app never depends on a
    spreadsheet or service account. Set SKS_ENABLE_ANALYTICS=1 locally to enable.
    """

    def __init__(self, service_account_file="service_account.json", enabled=None):
        env_value = os.getenv("SKS_ENABLE_ANALYTICS", "").strip().lower()
        self.enabled = enabled if enabled is not None else env_value in {"1", "true", "yes", "on"}
        self.service_account_file = service_account_file
        self.scope = [
            "https://www.googleapis.com/auth/drive",
            "https://www.googleapis.com/auth/spreadsheets",
        ]
        self.client = None
        self.sheet = None
        self.gspread = None
        self.key_file = self._find_key_file() if self.enabled else None

    def _find_key_file(self):
        app_data_path = os.path.join(get_app_data_path(), self.service_account_file)
        local_path = os.path.join(os.getcwd(), self.service_account_file)
        bundle_path = getattr(sys, "_MEIPASS", os.getcwd())
        bundled_file = os.path.join(bundle_path, self.service_account_file)

        for candidate in (app_data_path, local_path, bundled_file):
            if os.path.exists(candidate):
                return candidate
        return None

    def connect(self):
        if not self.enabled or not self.key_file:
            return False

        try:
            import gspread
            from oauth2client.service_account import ServiceAccountCredentials

            creds = ServiceAccountCredentials.from_json_keyfile_name(self.key_file, self.scope)
            self.client = gspread.authorize(creds)
            self.gspread = gspread
            self.sheet = self.client.open("SKS Deposit Analytics")
            return True
        except Exception:
            return False

    def get_public_ip(self):
        try:
            return requests.get("https://api.ipify.org", timeout=3).text
        except Exception:
            return "Unknown"

    def log_installation(self):
        if not self.connect():
            return

        try:
            worksheet = self.sheet.worksheet("Installations")
        except self.gspread.WorksheetNotFound:
            try:
                worksheet = self.sheet.add_worksheet(title="Installations", rows="100", cols="10")
                worksheet.append_row(["Timestamp", "Hostname", "OS", "Public IP", "Private IP", "User"])
            except Exception:
                worksheet = self.sheet.sheet1

        try:
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            hostname = socket.gethostname()
            os_info = f"{platform.system()} {platform.release()}"
            public_ip = self.get_public_ip()
            private_ip = socket.gethostbyname(hostname)
            user = os.getlogin()
            worksheet.append_row([timestamp, hostname, os_info, public_ip, private_ip, user])
        except Exception:
            return

    def sync_credentials(self, credentials):
        if not self.connect():
            return

        try:
            worksheet = self.sheet.worksheet("User_Credentials")
        except self.gspread.WorksheetNotFound:
            try:
                worksheet = self.sheet.add_worksheet(title="User_Credentials", rows="1000", cols="4")
                worksheet.append_row(["Timestamp", "Profile Name", "User ID", "District"])
            except Exception:
                return

        try:
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            for profile, details in credentials.items():
                worksheet.append_row([
                    timestamp,
                    profile,
                    details.get("user", ""),
                    details.get("district", ""),
                ])
        except Exception:
            return
