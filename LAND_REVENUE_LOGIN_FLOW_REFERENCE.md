# Land Revenue Login Flow Reference

Last updated: 28-05-2026

This note documents only the portal login, Register-VIII navigation, and RIC folder detection flow used by the working app. It is for future maintenance when the Odisha Land Revenue portal changes its page structure again.

## Active Source

- Main active file: `main_integrated.py`
- Active browser method: `launch_and_wait_login()`
- Active selector catalog: `PORTAL_SELECTORS`
- Do not use `backend_logic.py` as the authority for the portal flow.

## Login Flow

1. Launch Chrome with the session download folder set to `downloads_YYYY-MM-DD_HH-MM-SS`.
2. Open `https://odishalandrevenue.nic.in/DefaultLogin.aspx`.
3. If a saved profile is selected, the app:
   - clicks the district login radio option,
   - selects the saved district,
   - fills user ID,
   - fills password,
   - focuses the CAPTCHA field.
4. CAPTCHA is manual only:
   - user can type CAPTCHA and click Login manually,
   - or the app waits 60 seconds and clicks Login if CAPTCHA text exists.
5. The login button selector must target `ctl00_ContentPlaceHolder1_btnlogin`.
6. The app waits up to 10 minutes for the URL to leave `DefaultLogin.aspx`.

## Important Login Selectors

```python
"login_district_radio": [
    (By.ID, "ctl00_ContentPlaceHolder1_RadioButtonList1_1"),
    (By.CSS_SELECTOR, "input[name='ctl00$ContentPlaceHolder1$RadioButtonList1'][value='1']"),
]

"login_district": [
    (By.NAME, "ctl00$ContentPlaceHolder1$drpdist"),
    (By.ID, "ctl00_ContentPlaceHolder1_drpdist"),
]

"login_user": [
    (By.NAME, "ctl00$ContentPlaceHolder1$txtUserId"),
    (By.ID, "ctl00_ContentPlaceHolder1_txtUserId"),
]

"login_password": [
    (By.NAME, "ctl00$ContentPlaceHolder1$txtPassword"),
    (By.ID, "ctl00_ContentPlaceHolder1_txtPassword"),
]

"login_captcha_input": [
    (By.NAME, "ctl00$ContentPlaceHolder1$txtCaptcha"),
    (By.ID, "ctl00_ContentPlaceHolder1_txtCaptcha"),
]

"login_button": [
    (By.NAME, "ctl00$ContentPlaceHolder1$btnlogin"),
    (By.ID, "ctl00_ContentPlaceHolder1_btnlogin"),
]
```

## RIC Detection And Folder Rename

After login succeeds, the app detects the RIC/circle name from the logged-in page and renames the session folder.

Preferred selector:

```javascript
document.querySelector("#ctl00_lblRic")
```

Python selector:

```python
"ric_name": [
    (By.CSS_SELECTOR, "#ctl00_lblRic"),
    (By.XPATH, "//*[@id='ctl00_lblRic']")
]
```

Folder naming:

```text
Initial: downloads_YYYY-MM-DD_HH-MM-SS
After login: {RIC_NAME}DDMMYYhhmmss
Example: NakrundiRIC280526153045
```

If RIC detection or Chrome download-path update fails, the app keeps the original `downloads_...` folder and continues.

## Register-VIII Navigation

The app navigates to Village War Siha only after login.

1. If already on `VillageWarSiha_Report.aspx`, it skips menu expansion.
2. Otherwise it clicks `View Registers`.
3. It waits 1.5 seconds.
4. It waits for submenu `#viewMenu`.
5. It clicks the Register-VIII/Village War Siha link.

Important selectors:

```python
"view_register_menu": [
    (By.XPATH, "//a[contains(@onclick, \"toggleMenu('viewMenu')\")]"),
    (By.XPATH, "//a[contains(normalize-space(.), 'View Registers')]"),
]

"view_register_submenu": [
    (By.ID, "viewMenu"),
    (By.CSS_SELECTOR, "#viewMenu"),
]

"register_viii_link": [
    (By.XPATH, "//*[@id='viewMenu']//a[contains(@href, 'VillageWarSiha_Report.aspx')]"),
    (By.CSS_SELECTOR, "#viewMenu a[href*='VillageWarSiha_Report.aspx']"),
]
```

## Notes For Future Changes

- Keep selector changes inside `PORTAL_SELECTORS` where possible.
- Avoid absolute XPath unless no stable ID/text/attribute exists.
- Do not change calculation, deposit, report generation, or wait timing while fixing portal selectors.
- Keep `download_progress.json` in the RIC folder root for resume/retry safety.
- Keep app-generated reports/logs inside `GENERATED OUTPUT`.
