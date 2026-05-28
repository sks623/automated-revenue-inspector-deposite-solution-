"""
SADARSIHA Generator
Generates daily transaction register with deposit reset logic
"""

import pandas as pd
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from datetime import datetime
from transaction_extractor import extract_all_transactions


def calculate_sadarsiha_columns(transaction):
    """
    Calculate SADARSIHA columns from transaction data
    Returns dictionary with calculated values
    """
    return {
        'date': transaction['date'],
        'receipt_no': transaction['receipt_no'],
        'village': transaction['village'],

        # Combined columns (arrear + current)
        'rent': transaction['lr_arrear'] + transaction['lr_current'],
        'cbwr': transaction['cbwr_arrear'] + transaction['cbwr_current'],
        'fwr': transaction['fwr_arrear'] + transaction['fwr_current'],
        'cess': transaction['cess_arrear'] + transaction['cess_current'],
        'ncess': transaction['ncess_arrear'] + transaction['ncess_current'],

        # Separate MR columns
        'mr_arrear': transaction['mr_arrear'],
        'mr_current': transaction['mr_current'],

        # Interest totals (calculated formulas)
        'rent_interest': transaction['lr_interest'] + transaction['cbwr_interest'] + transaction['fwr_interest'],
        'cess_interest': transaction['cess_interest'] + transaction['ncess_interest'],

        # Others
        'others': transaction['others'] + transaction['dfees'],

        # Total
        'total': (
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
    }


def generate_sadarsiha(transactions_df, deposit_dates, output_file):
    """
    Generate SADARSIHA Excel file with deposit reset logic

    Args:
        transactions_df: DataFrame with all transactions
        deposit_dates: List of dates when deposits were made (e.g., ['2024-11-12', '2024-11-21'])
        output_file: Output Excel file path
    """

    # Convert deposit dates to datetime objects for comparison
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

    # Create workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'sadarsiha'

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
    ws.merge_cells('A1:O1')
    ws['A1'] = 'DESGINED BY SUSHANT '
    ws['A1'].fill = yellow_fill
    ws['A1'].font = bold_font
    ws['A1'].alignment = center_align

    # Row 2-3: Empty

    # Row 4: Column headers
    headers = [
        '', 'date', 'Mr no', 'Village', 'RENT', '.CBWR ', 'FWR ', '.CESS',
        '.NCESS', '.MR ARREAR', '.MR CURRENT', 'RENT INTREST', '.CESS INTREST',
        '.OTHERS2', '.TOTAL'
    ]

    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=4, column=col_idx)
        cell.value = header
        cell.fill = yellow_fill
        cell.font = bold_font
        cell.alignment = center_align
        cell.border = thin_border

    # Process transactions by date
    current_row = 5
    previous_total = 0
    last_deposit_date = None

    # Track headwise running totals (for Previous Total row)
    previous_headwise = {
        'rent': 0,
        'cbwr': 0,
        'fwr': 0,
        'cess': 0,
        'ncess': 0,
        'mr_arrear': 0,
        'mr_current': 0,
        'rent_interest': 0,
        'cess_interest': 0,
        'others': 0
    }

    # Group transactions by date
    transactions_df['date_only'] = pd.to_datetime(transactions_df['date']).dt.date
    grouped = transactions_df.groupby('date_only')

    for date, group in sorted(grouped):
        date_dt = datetime.combine(date, datetime.min.time())

        # Check if previous total should reset (if last_deposit_date is yesterday)
        if last_deposit_date:
            # If deposit was made on previous date, reset previous_total
            if last_deposit_date.date() < date:
                previous_total = 0
                last_deposit_date = None  # Clear deposit marker

        # Add all transactions for this date
        daily_total = 0

        for idx, transaction in group.iterrows():
            calc = calculate_sadarsiha_columns(transaction)

            # Write transaction row
            # Format date as DD-MM-YYYY string (no time)
            date_str_transaction = calc['date'].strftime('%d-%m-%Y') if isinstance(calc['date'], datetime) else str(calc['date'])

            row_data = [
                '',  # Column A empty
                date_str_transaction,
                calc['receipt_no'],
                calc['village'],
                calc['rent'],
                calc['cbwr'],
                calc['fwr'],
                calc['cess'],
                calc['ncess'],
                calc['mr_arrear'],
                calc['mr_current'],
                calc['rent_interest'],
                calc['cess_interest'],
                calc['others'],
                calc['total']
            ]

            for col_idx, value in enumerate(row_data, start=1):
                cell = ws.cell(row=current_row, column=col_idx)

                # For TOTAL column (col 15), use SUM formula instead of value
                if col_idx == 15:
                    # SUM(E[row]:N[row]) - from RENT to OTHERS
                    cell.value = f"=SUM(E{current_row}:N{current_row})"
                    cell.number_format = '0.00'
                else:
                    cell.value = value

                cell.border = thin_border

                # Format numeric columns with 2 decimal places (columns 5-14)
                if col_idx >= 5 and col_idx <= 14 and isinstance(value, (int, float)):
                    cell.number_format = '0.00'

            daily_total += calc['total']
            current_row += 1

        # Calculate daily headwise totals
        daily_headwise = {
            'rent': 0,
            'cbwr': 0,
            'fwr': 0,
            'cess': 0,
            'ncess': 0,
            'mr_arrear': 0,
            'mr_current': 0,
            'rent_interest': 0,
            'cess_interest': 0,
            'others': 0
        }

        for idx, transaction in group.iterrows():
            calc = calculate_sadarsiha_columns(transaction)
            daily_headwise['rent'] += calc['rent']
            daily_headwise['cbwr'] += calc['cbwr']
            daily_headwise['fwr'] += calc['fwr']
            daily_headwise['cess'] += calc['cess']
            daily_headwise['ncess'] += calc['ncess']
            daily_headwise['mr_arrear'] += calc['mr_arrear']
            daily_headwise['mr_current'] += calc['mr_current']
            daily_headwise['rent_interest'] += calc['rent_interest']
            daily_headwise['cess_interest'] += calc['cess_interest']
            daily_headwise['others'] += calc['others']

        # Add date total row
        date_str = date.strftime('%d-%m-%Y')
        ws.cell(row=current_row, column=2).value = f"{date_str} Total"
        ws.cell(row=current_row, column=2).font = bold_font
        ws.cell(row=current_row, column=2).border = thin_border

        # Add borders to all columns in total row
        for col in range(1, 16):
            ws.cell(row=current_row, column=col).border = thin_border

        # Calculate range for SUM formulas
        first_tx_row = current_row - len(group)
        last_tx_row = current_row - 1

        # Add SUM formulas for ALL revenue columns (E through O)
        # Column E (5) = RENT
        ws.cell(row=current_row, column=5).value = f"=SUM(E{first_tx_row}:E{last_tx_row})"
        ws.cell(row=current_row, column=5).font = bold_font
        ws.cell(row=current_row, column=5).number_format = '0.00'

        # Column F (6) = CBWR
        ws.cell(row=current_row, column=6).value = f"=SUM(F{first_tx_row}:F{last_tx_row})"
        ws.cell(row=current_row, column=6).font = bold_font
        ws.cell(row=current_row, column=6).number_format = '0.00'

        # Column G (7) = FWR
        ws.cell(row=current_row, column=7).value = f"=SUM(G{first_tx_row}:G{last_tx_row})"
        ws.cell(row=current_row, column=7).font = bold_font
        ws.cell(row=current_row, column=7).number_format = '0.00'

        # Column H (8) = CESS
        ws.cell(row=current_row, column=8).value = f"=SUM(H{first_tx_row}:H{last_tx_row})"
        ws.cell(row=current_row, column=8).font = bold_font
        ws.cell(row=current_row, column=8).number_format = '0.00'

        # Column I (9) = NCESS
        ws.cell(row=current_row, column=9).value = f"=SUM(I{first_tx_row}:I{last_tx_row})"
        ws.cell(row=current_row, column=9).font = bold_font
        ws.cell(row=current_row, column=9).number_format = '0.00'

        # Column J (10) = MR ARREAR
        ws.cell(row=current_row, column=10).value = f"=SUM(J{first_tx_row}:J{last_tx_row})"
        ws.cell(row=current_row, column=10).font = bold_font
        ws.cell(row=current_row, column=10).number_format = '0.00'

        # Column K (11) = MR CURRENT
        ws.cell(row=current_row, column=11).value = f"=SUM(K{first_tx_row}:K{last_tx_row})"
        ws.cell(row=current_row, column=11).font = bold_font
        ws.cell(row=current_row, column=11).number_format = '0.00'

        # Column L (12) = RENT INTEREST
        ws.cell(row=current_row, column=12).value = f"=SUM(L{first_tx_row}:L{last_tx_row})"
        ws.cell(row=current_row, column=12).font = bold_font
        ws.cell(row=current_row, column=12).number_format = '0.00'

        # Column M (13) = CESS INTEREST
        ws.cell(row=current_row, column=13).value = f"=SUM(M{first_tx_row}:M{last_tx_row})"
        ws.cell(row=current_row, column=13).font = bold_font
        ws.cell(row=current_row, column=13).number_format = '0.00'

        # Column N (14) = OTHERS
        ws.cell(row=current_row, column=14).value = f"=SUM(N{first_tx_row}:N{last_tx_row})"
        ws.cell(row=current_row, column=14).font = bold_font
        ws.cell(row=current_row, column=14).number_format = '0.00'

        # Column O (15) = TOTAL
        ws.cell(row=current_row, column=15).value = f"=SUM(O{first_tx_row}:O{last_tx_row})"
        ws.cell(row=current_row, column=15).font = bold_font
        ws.cell(row=current_row, column=15).number_format = '0.00'
        current_row += 1

        # Add "Previous Total" row with headwise values
        ws.cell(row=current_row, column=2).value = "Previous Total"
        ws.cell(row=current_row, column=2).font = bold_font
        ws.cell(row=current_row, column=2).border = thin_border

        # Add borders to all columns
        for col in range(1, 16):
            ws.cell(row=current_row, column=col).border = thin_border

        # Add previous totals for EACH column
        ws.cell(row=current_row, column=5).value = previous_headwise['rent']
        ws.cell(row=current_row, column=5).font = bold_font
        ws.cell(row=current_row, column=5).number_format = '0.00'

        ws.cell(row=current_row, column=6).value = previous_headwise['cbwr']
        ws.cell(row=current_row, column=6).font = bold_font
        ws.cell(row=current_row, column=6).number_format = '0.00'

        ws.cell(row=current_row, column=7).value = previous_headwise['fwr']
        ws.cell(row=current_row, column=7).font = bold_font
        ws.cell(row=current_row, column=7).number_format = '0.00'

        ws.cell(row=current_row, column=8).value = previous_headwise['cess']
        ws.cell(row=current_row, column=8).font = bold_font
        ws.cell(row=current_row, column=8).number_format = '0.00'

        ws.cell(row=current_row, column=9).value = previous_headwise['ncess']
        ws.cell(row=current_row, column=9).font = bold_font
        ws.cell(row=current_row, column=9).number_format = '0.00'

        ws.cell(row=current_row, column=10).value = previous_headwise['mr_arrear']
        ws.cell(row=current_row, column=10).font = bold_font
        ws.cell(row=current_row, column=10).number_format = '0.00'

        ws.cell(row=current_row, column=11).value = previous_headwise['mr_current']
        ws.cell(row=current_row, column=11).font = bold_font
        ws.cell(row=current_row, column=11).number_format = '0.00'

        ws.cell(row=current_row, column=12).value = previous_headwise['rent_interest']
        ws.cell(row=current_row, column=12).font = bold_font
        ws.cell(row=current_row, column=12).number_format = '0.00'

        ws.cell(row=current_row, column=13).value = previous_headwise['cess_interest']
        ws.cell(row=current_row, column=13).font = bold_font
        ws.cell(row=current_row, column=13).number_format = '0.00'

        ws.cell(row=current_row, column=14).value = previous_headwise['others']
        ws.cell(row=current_row, column=14).font = bold_font
        ws.cell(row=current_row, column=14).number_format = '0.00'

        ws.cell(row=current_row, column=15).value = previous_total
        ws.cell(row=current_row, column=15).font = bold_font
        ws.cell(row=current_row, column=15).number_format = '0.00'

        prev_total_row = current_row
        current_row += 1

        # Add "G.Total" row with headwise formulas
        ws.cell(row=current_row, column=2).value = "Grand Total" if current_row < 30 else "G.Total"
        ws.cell(row=current_row, column=2).font = bold_font
        ws.cell(row=current_row, column=2).border = thin_border

        # Add borders to all columns
        for col in range(1, 16):
            ws.cell(row=current_row, column=col).border = thin_border

        # Add formulas for EACH column: Date Total + Previous Total
        ws.cell(row=current_row, column=5).value = f"=E{current_row-2}+E{current_row-1}"
        ws.cell(row=current_row, column=5).font = bold_font
        ws.cell(row=current_row, column=5).number_format = '0.00'

        ws.cell(row=current_row, column=6).value = f"=F{current_row-2}+F{current_row-1}"
        ws.cell(row=current_row, column=6).font = bold_font
        ws.cell(row=current_row, column=6).number_format = '0.00'

        ws.cell(row=current_row, column=7).value = f"=G{current_row-2}+G{current_row-1}"
        ws.cell(row=current_row, column=7).font = bold_font
        ws.cell(row=current_row, column=7).number_format = '0.00'

        ws.cell(row=current_row, column=8).value = f"=H{current_row-2}+H{current_row-1}"
        ws.cell(row=current_row, column=8).font = bold_font
        ws.cell(row=current_row, column=8).number_format = '0.00'

        ws.cell(row=current_row, column=9).value = f"=I{current_row-2}+I{current_row-1}"
        ws.cell(row=current_row, column=9).font = bold_font
        ws.cell(row=current_row, column=9).number_format = '0.00'

        ws.cell(row=current_row, column=10).value = f"=J{current_row-2}+J{current_row-1}"
        ws.cell(row=current_row, column=10).font = bold_font
        ws.cell(row=current_row, column=10).number_format = '0.00'

        ws.cell(row=current_row, column=11).value = f"=K{current_row-2}+K{current_row-1}"
        ws.cell(row=current_row, column=11).font = bold_font
        ws.cell(row=current_row, column=11).number_format = '0.00'

        ws.cell(row=current_row, column=12).value = f"=L{current_row-2}+L{current_row-1}"
        ws.cell(row=current_row, column=12).font = bold_font
        ws.cell(row=current_row, column=12).number_format = '0.00'

        ws.cell(row=current_row, column=13).value = f"=M{current_row-2}+M{current_row-1}"
        ws.cell(row=current_row, column=13).font = bold_font
        ws.cell(row=current_row, column=13).number_format = '0.00'

        ws.cell(row=current_row, column=14).value = f"=N{current_row-2}+N{current_row-1}"
        ws.cell(row=current_row, column=14).font = bold_font
        ws.cell(row=current_row, column=14).number_format = '0.00'

        ws.cell(row=current_row, column=15).value = f"=O{current_row-2}+O{current_row-1}"
        ws.cell(row=current_row, column=15).font = bold_font
        ws.cell(row=current_row, column=15).number_format = '0.00'

        gtotal_row = current_row
        current_row += 1

        # Check if deposit was made on this date
        if date_dt in deposit_dates_parsed:
            # Calculate deposit amount (daily_total + previous_total)
            deposit_amount = daily_total + previous_total

            # Convert amount to words
            try:
                amount_int = int(deposit_amount)
                from num2words import num2words
                words = num2words(amount_int, lang='en_IN')
                words = words[0].upper() + words[1:]  # Capitalize first letter
            except:
                words = "in words"

            # Add deposit note row
            deposit_note = f"Deposited an amount of {deposit_amount:.2f} ({words} Ruppes) At Tahasil office on dated {date_str} Vide Mr no "
            ws.cell(row=current_row, column=2).value = deposit_note
            ws.cell(row=current_row, column=2).font = italic_font
            ws.cell(row=current_row, column=2).border = thin_border

            # Add borders to all columns in deposit note row
            for col in range(1, 16):
                ws.cell(row=current_row, column=col).border = thin_border

            current_row += 1

            # Mark that deposit happened (next date will reset previous_total)
            last_deposit_date = date_dt

            # Reset headwise running totals after deposit
            for key in previous_headwise:
                previous_headwise[key] = 0
            # Reset previous_total as well
            previous_total = 0

        # Update running totals for next iteration (ONLY if NOT a deposit date)
        if date_dt not in deposit_dates_parsed:
            # Normal flow: accumulate values
            previous_headwise['rent'] += daily_headwise['rent']
            previous_headwise['cbwr'] += daily_headwise['cbwr']
            previous_headwise['fwr'] += daily_headwise['fwr']
            previous_headwise['cess'] += daily_headwise['cess']
            previous_headwise['ncess'] += daily_headwise['ncess']
            previous_headwise['mr_arrear'] += daily_headwise['mr_arrear']
            previous_headwise['mr_current'] += daily_headwise['mr_current']
            previous_headwise['rent_interest'] += daily_headwise['rent_interest']
            previous_headwise['cess_interest'] += daily_headwise['cess_interest']
            previous_headwise['others'] += daily_headwise['others']
            previous_total = daily_total + previous_total
        # If deposit: leave previous_headwise at 0 (already reset above), leave previous_total at 0

    # Adjust column widths
    ws.column_dimensions['A'].width = 2
    ws.column_dimensions['B'].width = 25
    ws.column_dimensions['C'].width = 20
    ws.column_dimensions['D'].width = 15
    for col in ['E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O']:
        ws.column_dimensions[col].width = 12

    # Save workbook
    wb.save(output_file)
    print(f"SADARSIHA generated successfully: {output_file}")
    print(f"Total rows: {current_row - 1}")


if __name__ == "__main__":
    # Extract transactions
    print("=== SADARSIHA GENERATOR ===\n")

    portal_folder = "sample download"
    sample_input_file = "SAMPLE INPUT.xlsx"

    print("Step 1: Extracting transactions...")
    transactions_df = extract_all_transactions(portal_folder, sample_input_file)

    if len(transactions_df) == 0:
        print("Error: No transactions found!")
        exit(1)

    # Test deposit dates (from sample outputs analysis)
    # Adjust these based on actual data dates
    deposit_dates = ['2025-10-15', '2025-10-18']  # Example dates

    print(f"\nStep 2: Generating SADARSIHA with deposit dates: {deposit_dates}...")
    output_file = "SADARSIHA_GENERATED.xlsx"

    generate_sadarsiha(transactions_df, deposit_dates, output_file)

    print("\nDone! Please review the generated file.")
