"""
CASHBOOK Generator
Generates daily cash flow register with DEPOSIT RESET LOGIC (same as SADARSIHA)
"""

import pandas as pd
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from datetime import datetime
from num2words import num2words
from transaction_extractor import extract_all_transactions


def amount_to_words(amount):
    """
    Convert amount to Indian English words
    Match the format from SAMPLE OUTPUTS.xlsx
    """
    try:
        amount_int = int(amount)
        words = num2words(amount_int, lang='en_IN')
        # Capitalize first letter
        words = words[0].upper() + words[1:]
        # Add "Ruppes" (note: spelling from sample output)
        words = words + " Ruppes"
        return words
    except:
        return ""


def generate_cashbook(transactions_df, deposit_dates, output_file):
    """
    Generate CASHBOOK Excel file with deposit reset logic (SAME AS SADARSIHA)

    Args:
        transactions_df: DataFrame with all transactions
        deposit_dates: List of deposit dates - RESETS opening balance to 0 next day
        output_file: Output Excel file path
    """

    # Convert deposit dates to datetime objects
    deposit_dates_parsed = []
    for date_str in deposit_dates:
        try:
            dt = datetime.strptime(date_str, '%Y-%m-%d')
            deposit_dates_parsed.append(dt)
        except ValueError:
            try:
                dt = datetime.strptime(date_str, '%d-%m-%Y')
                deposit_dates_parsed.append(dt)
            except:
                print(f"Warning: Could not parse deposit date: {date_str}")

    # Sort deposit dates
    deposit_dates_parsed = sorted(deposit_dates_parsed)

    # Group transactions by date and calculate daily totals
    transactions_df['date_only'] = pd.to_datetime(transactions_df['date']).dt.date
    grouped = transactions_df.groupby('date_only')

    daily_collections = {}
    for date, group in grouped:
        # Calculate total for this date (sum all transaction totals)
        daily_total = 0
        for idx, transaction in group.iterrows():
            transaction_total = (
                transaction['lr_arrear'] + transaction['lr_current'] +
                transaction['cbwr_arrear'] + transaction['cbwr_current'] +
                transaction['fwr_arrear'] + transaction['fwr_current'] +
                transaction['cess_arrear'] + transaction['cess_current'] +
                transaction['ncess_arrear'] + transaction['ncess_current'] +
                transaction['mr_arrear'] + transaction['mr_current'] +
                transaction['lr_interest'] + transaction['cbwr_interest'] + transaction['fwr_interest'] +
                transaction['cess_interest'] + transaction['ncess_interest'] +
                transaction['others'] + transaction['dfees']
            )
            daily_total += transaction_total

        daily_collections[date] = daily_total

    # Create workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'cashbook'

    # Define styles
    yellow_fill = PatternFill(start_color='FFFF00', end_color='FFFF00', fill_type='solid')
    bold_font = Font(bold=True)
    italic_font = Font(italic=True)
    center_align = Alignment(horizontal='center', vertical='center')
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    # Row 1: "DESGINED BY SUSHANT " (merged, yellow)
    ws.merge_cells('A1:I1')
    ws['A1'] = 'DESGINED BY SUSHANT '
    ws['A1'].fill = yellow_fill
    ws['A1'].font = bold_font
    ws['A1'].alignment = center_align

    # Row 2-3: Empty

    # Row 4: Column headers
    headers = [
        '', 'Date', 'Collection Details', '', 'Amount', 'Date', 'Expense Details', 'Amount', 'Remarks'
    ]

    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=4, column=col_idx)
        cell.value = header
        cell.fill = yellow_fill
        cell.font = bold_font
        cell.alignment = center_align
        cell.border = thin_border

    # Process each date WITH DEPOSIT RESET LOGIC
    current_row = 5
    opening_balance = 0
    last_deposit_date = None

    for date in sorted(daily_collections.keys()):
        date_dt = datetime.combine(date, datetime.min.time())
        collection = daily_collections[date]

        # DEPOSIT RESET LOGIC: If previous date had deposit, reset opening balance to 0
        if last_deposit_date:
            if last_deposit_date.date() < date:
                opening_balance = 0
                last_deposit_date = None  # Clear deposit marker

        # Row 1 of 4: Opening Balance and Expense
        # Format date as DD-MM-YYYY (no time)
        date_str = date.strftime('%d-%m-%Y')

        ws.cell(row=current_row, column=2).value = date_str
        ws.cell(row=current_row, column=2).border = thin_border

        ws.cell(row=current_row, column=3).value = 'Opening Balance'
        ws.cell(row=current_row, column=3).font = bold_font
        ws.cell(row=current_row, column=3).border = thin_border

        ws.cell(row=current_row, column=4).border = thin_border

        ws.cell(row=current_row, column=5).value = opening_balance
        ws.cell(row=current_row, column=5).border = thin_border
        ws.cell(row=current_row, column=5).number_format = '0.00'

        ws.cell(row=current_row, column=6).value = date_str
        ws.cell(row=current_row, column=6).border = thin_border

        ws.cell(row=current_row, column=7).value = 'Expense'
        ws.cell(row=current_row, column=7).font = bold_font
        ws.cell(row=current_row, column=7).border = thin_border

        ws.cell(row=current_row, column=8).value = 0
        ws.cell(row=current_row, column=8).border = thin_border
        ws.cell(row=current_row, column=8).number_format = '0.00'

        ws.cell(row=current_row, column=9).border = thin_border

        opening_row = current_row
        current_row += 1

        # Row 2 of 4: Collection as per Sadarsiha and Closing Balance
        ws.cell(row=current_row, column=2).border = thin_border

        ws.cell(row=current_row, column=3).value = 'Collection as per Sadarsiha'
        ws.cell(row=current_row, column=3).border = thin_border

        ws.cell(row=current_row, column=4).border = thin_border

        ws.cell(row=current_row, column=5).value = collection
        ws.cell(row=current_row, column=5).border = thin_border
        ws.cell(row=current_row, column=5).number_format = '0.00'

        ws.cell(row=current_row, column=6).border = thin_border

        ws.cell(row=current_row, column=7).value = 'Closing Balance'
        ws.cell(row=current_row, column=7).font = bold_font
        ws.cell(row=current_row, column=7).border = thin_border

        # Closing Balance formula: =E[gtotal_row]
        ws.cell(row=current_row, column=8).value = f"=E{current_row + 1}"
        ws.cell(row=current_row, column=8).border = thin_border
        ws.cell(row=current_row, column=8).number_format = '0.00'

        ws.cell(row=current_row, column=9).border = thin_border

        closing_row = current_row
        current_row += 1

        # Row 3 of 4: G.Total
        ws.cell(row=current_row, column=2).border = thin_border

        ws.cell(row=current_row, column=3).value = 'G.Total'
        ws.cell(row=current_row, column=3).font = bold_font
        ws.cell(row=current_row, column=3).border = thin_border

        ws.cell(row=current_row, column=4).border = thin_border

        # G.Total = Opening Balance + Collection
        gtotal = opening_balance + collection
        ws.cell(row=current_row, column=5).value = gtotal
        ws.cell(row=current_row, column=5).border = thin_border
        ws.cell(row=current_row, column=5).number_format = '0.00'

        ws.cell(row=current_row, column=6).border = thin_border

        ws.cell(row=current_row, column=7).value = 'G.Total'
        ws.cell(row=current_row, column=7).font = bold_font
        ws.cell(row=current_row, column=7).border = thin_border

        # G.Total (Expense side) formula: =H[closing_row]
        ws.cell(row=current_row, column=8).value = f"=H{closing_row}"
        ws.cell(row=current_row, column=8).border = thin_border
        ws.cell(row=current_row, column=8).number_format = '0.00'

        ws.cell(row=current_row, column=9).border = thin_border

        gtotal_row = current_row
        current_row += 1

        # Row 4 of 4: Amount in words
        ws.cell(row=current_row, column=2).border = thin_border

        words = amount_to_words(gtotal)
        ws.cell(row=current_row, column=3).value = words
        ws.cell(row=current_row, column=3).font = italic_font
        ws.cell(row=current_row, column=3).border = thin_border

        ws.cell(row=current_row, column=4).border = thin_border
        ws.cell(row=current_row, column=5).border = thin_border
        ws.cell(row=current_row, column=6).border = thin_border
        ws.cell(row=current_row, column=7).border = thin_border
        ws.cell(row=current_row, column=8).border = thin_border
        ws.cell(row=current_row, column=9).border = thin_border

        current_row += 1

        # Check if deposit was made on this date
        if date_dt in deposit_dates_parsed:
            # Calculate deposit amount
            deposit_amount = gtotal

            # Add deposit note row
            deposit_note = f"Deposited an amount of {deposit_amount:.2f} ({words}) At Tahasil office on dated {date_str} Vide Mr no "
            ws.cell(row=current_row, column=2).value = deposit_note
            ws.cell(row=current_row, column=2).font = italic_font
            ws.cell(row=current_row, column=2).border = thin_border

            for col in range(3, 10):
                ws.cell(row=current_row, column=col).border = thin_border

            current_row += 1

            # Mark that deposit happened (next date will reset opening_balance to 0)
            last_deposit_date = date_dt

        # Update opening balance for next date
        # If deposit happened, this will be reset to 0 at top of next iteration
        opening_balance = gtotal

    # Adjust column widths
    ws.column_dimensions['A'].width = 2
    ws.column_dimensions['B'].width = 20
    ws.column_dimensions['C'].width = 30
    ws.column_dimensions['D'].width = 2
    ws.column_dimensions['E'].width = 12
    ws.column_dimensions['F'].width = 20
    ws.column_dimensions['G'].width = 20
    ws.column_dimensions['H'].width = 12
    ws.column_dimensions['I'].width = 12

    # Save workbook
    wb.save(output_file)
    print(f"CASHBOOK generated successfully: {output_file}")
    print(f"Total rows: {current_row - 1}")
    print(f"Date range: {min(daily_collections.keys())} to {max(daily_collections.keys())}")
    print(f"Final balance: {opening_balance}")


if __name__ == "__main__":
    # Extract transactions
    print("=== CASHBOOK GENERATOR ===\n")

    portal_folder = "sample download"
    sample_input_file = "SAMPLE INPUT.xlsx"

    print("Step 1: Extracting transactions...")
    transactions_df = extract_all_transactions(portal_folder, sample_input_file)

    if len(transactions_df) == 0:
        print("Error: No transactions found!")
        exit(1)

    # Test deposit dates (same as SADARSIHA)
    deposit_dates = ['2025-10-15', '2025-10-18']

    print(f"\nStep 2: Generating CASHBOOK with deposit dates: {deposit_dates}...")
    output_file = "CASHBOOK_GENERATED.xlsx"

    generate_cashbook(transactions_df, deposit_dates, output_file)

    print("\nDone! Please review the generated file.")
