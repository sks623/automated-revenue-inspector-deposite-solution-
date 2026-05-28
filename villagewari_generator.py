"""
VILLAGEWARI SIHA Generator
Generates village-wise transaction register grouped by Village → Date
With deposit reset logic (same as SADARSIHA but per village)
"""

import pandas as pd
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from datetime import datetime
from num2words import num2words
from transaction_extractor import extract_all_transactions


def calculate_villagewari_columns(transaction):
    """
    Calculate VILLAGEWARI columns from transaction data
    Returns dictionary with calculated values (expanded format with ARREAR, CURRENT, TOTAL)
    """
    return {
        'village': transaction['village'],
        'date': transaction['date'],
        'receipt_no': transaction['receipt_no'],
        'khatiyan': transaction['khatiyan'],

        # RENT (expanded: ARREAR, CURRENT, TOTAL)
        'rent_arrear': transaction['lr_arrear'],
        'rent_current': transaction['lr_current'],
        'rent_total': transaction['lr_arrear'] + transaction['lr_current'],

        # CESS (expanded: ARREAR, CURRENT, TOTAL)
        'cess_arrear': transaction['cess_arrear'],
        'cess_current': transaction['cess_current'],
        'cess_total': transaction['cess_arrear'] + transaction['cess_current'],

        # NCESS (expanded: ARREAR, CURRENT, TOTAL)
        'ncess_arrear': transaction['ncess_arrear'],
        'ncess_current': transaction['ncess_current'],
        'ncess_total': transaction['ncess_arrear'] + transaction['ncess_current'],

        # CBWR (expanded: ARREAR, CURRENT, TOTAL - no interest)
        'cbwr_arrear': transaction['cbwr_arrear'],
        'cbwr_current': transaction['cbwr_current'],
        'cbwr_total': transaction['cbwr_arrear'] + transaction['cbwr_current'],

        # FWR (expanded: ARREAR, CURRENT, TOTAL - no interest)
        'fwr_arrear': transaction['fwr_arrear'],
        'fwr_current': transaction['fwr_current'],
        'fwr_total': transaction['fwr_arrear'] + transaction['fwr_current'],

        # Interest totals (calculated formulas)
        'lr_interest': transaction['lr_interest'] + transaction['cbwr_interest'] + transaction['fwr_interest'],
        'cess_interest': transaction['cess_interest'] + transaction['ncess_interest'],

        # Total - Use TOTAL columns only (not ARREAR + CURRENT + TOTAL)
        # This avoids double counting
        'total': (
            (transaction['lr_arrear'] + transaction['lr_current']) +  # RENT TOTAL
            (transaction['cess_arrear'] + transaction['cess_current']) +  # CESS TOTAL
            (transaction['ncess_arrear'] + transaction['ncess_current']) +  # NCESS TOTAL
            (transaction['cbwr_arrear'] + transaction['cbwr_current']) +  # CBWR TOTAL
            (transaction['fwr_arrear'] + transaction['fwr_current']) +  # FWR TOTAL
            transaction['lr_interest'] + transaction['cbwr_interest'] + transaction['fwr_interest'] +
            transaction['cess_interest'] + transaction['ncess_interest']
        )
    }


def generate_villagewari(transactions_df, deposit_dates, output_file):
    """
    Generate VILLAGEWARI Excel file with village grouping and deposit reset logic

    Args:
        transactions_df: DataFrame with all transactions
        deposit_dates: List of dates when deposits were made (e.g., ['2025-10-15', '2025-10-18'])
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
    ws.title = 'VILLAGEWARI '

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
    ws.merge_cells('A1:S1')  # 19 columns
    ws['A1'] = 'DESGINED BY SUSHANT '
    ws['A1'].fill = yellow_fill
    ws['A1'].font = bold_font
    ws['A1'].alignment = center_align

    # Row 2: Empty

    # Row 3: Column headers
    headers = [
        'Village', 'Date', 'Mr no', 'Khata no',
        'RENT ARREAR', 'RENT CURRENT', 'RENT TOTAL',
        'CESS ARREAR', 'CESS CURRENT', 'CESS',
        'NCESS ARREAR', 'NCESS CURRENT', 'NCESS',
        'CBWR ARREAR', 'CBWR CURRENT', 'CBWR',
        'FWR ARREAR', 'FWR CURRENT', 'FWR',
        'LR INTREST', 'CESS INTREST',
        'TOTAL'
    ]

    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=3, column=col_idx)
        cell.value = header
        cell.fill = yellow_fill
        cell.font = bold_font
        cell.alignment = center_align
        cell.border = thin_border

    # Process transactions by VILLAGE first, then by DATE within each village
    current_row = 4

    # Group by village
    transactions_df['date_only'] = pd.to_datetime(transactions_df['date']).dt.date
    # CRITICAL: Sort by village then date BEFORE grouping
    # Added 'original_order' to preserve input sequence for same-date transactions
    if 'original_order' in transactions_df.columns:
        transactions_df = transactions_df.sort_values(by=['village', 'date_only', 'original_order'])
    else:
        transactions_df = transactions_df.sort_values(by=['village', 'date_only'])
    grouped_by_village = transactions_df.groupby('village')

    for village_name, village_group in grouped_by_village:
        # Get all transaction dates for this village
        transaction_dates = sorted(village_group['date_only'].unique())

        # Create complete date timeline (transactions + deposits)
        all_dates_set = set(transaction_dates)
        for dep_dt in deposit_dates_parsed:
            all_dates_set.add(dep_dt.date())
        all_dates = sorted(all_dates_set)

        # Initialize headwise running totals for this village
        previous_total = 0
        previous_headwise = {
            'rent_arrear': 0, 'rent_current': 0, 'rent_total': 0,
            'cess_arrear': 0, 'cess_current': 0, 'cess': 0,
            'ncess_arrear': 0, 'ncess_current': 0, 'ncess': 0,
            'cbwr_arrear': 0, 'cbwr_current': 0, 'cbwr': 0,
            'fwr_total': 0,
            'lr_interest': 0, 'cess_interest': 0
        }

        # DATE-DRIVEN LOOP: Process ALL dates (transactions + deposits)
        for current_date in all_dates:
            date_dt = datetime.combine(current_date, datetime.min.time())

            # CASE 1: Check if there are transactions on this date
            if current_date in transaction_dates:
                # YES - Get transactions for this date
                date_group = village_group[village_group['date_only'] == current_date]

                # Add all transactions for this date
                daily_total = 0
                first_transaction = True

                # Initialize daily headwise totals
                daily_headwise = {
                    'rent_arrear': 0, 'rent_current': 0, 'rent_total': 0,
                    'cess_arrear': 0, 'cess_current': 0, 'cess': 0,
                    'ncess_arrear': 0, 'ncess_current': 0, 'ncess': 0,
                    'cbwr_arrear': 0, 'cbwr_current': 0, 'cbwr': 0,
                    'fwr_total': 0,
                    'lr_interest': 0, 'cess_interest': 0
                }

                for idx, transaction in date_group.iterrows():
                    calc = calculate_villagewari_columns(transaction)

                    # Format date as DD-MM-YYYY string (only for first transaction, blank for rest)
                    date_str_transaction = calc['date'].strftime('%d-%m-%Y') if isinstance(calc['date'], datetime) and first_transaction else ''

                    row_data = [
                        village_name,  # Village (shown on every row)
                        date_str_transaction,  # Date (only first transaction)
                        calc['receipt_no'],
                        calc['khatiyan'],
                        calc['rent_arrear'],
                        calc['rent_current'],
                        calc['rent_total'],
                        calc['cess_arrear'],
                        calc['cess_current'],
                        calc['cess_total'],
                        calc['ncess_arrear'],
                        calc['ncess_current'],
                        calc['ncess_total'],
                        calc['cbwr_arrear'],
                        calc['cbwr_current'],
                        calc['cbwr_total'],
                        calc['fwr_arrear'],
                        calc['fwr_current'],
                        calc['fwr_total'],
                        calc['lr_interest'],
                        calc['cess_interest'],
                        calc['total']
                    ]

                    for col_idx, value in enumerate(row_data, start=1):
                        cell = ws.cell(row=current_row, column=col_idx)

                        # For TOTAL column (col 22), use formula that sums only TOTAL columns
                        if col_idx == 22:
                            # Sum only TOTAL columns to avoid double counting
                            # G=RENT TOTAL (7), J=CESS TOTAL (10), M=NCESS TOTAL (13), P=CBWR TOTAL (16)
                            # S=FWR TOTAL (19), T=LR INTEREST (20), U=CESS INTEREST (21)
                            # Total = RENT + CESS + NCESS + CBWR + FWR + LR_INT + CESS_INT
                            cell.value = f"=G{current_row}+J{current_row}+M{current_row}+P{current_row}+S{current_row}+T{current_row}+U{current_row}"
                            cell.number_format = '0.00'
                        else:
                            cell.value = value

                        cell.border = thin_border

                        # Format numeric columns with 2 decimal places (columns 5-21)
                        if col_idx >= 5 and col_idx <= 21 and isinstance(value, (int, float)):
                            cell.number_format = '0.00'

                    daily_total += calc['total']

                    # Accumulate daily headwise totals
                    daily_headwise['rent_arrear'] += calc['rent_arrear']
                    daily_headwise['rent_current'] += calc['rent_current']
                    daily_headwise['rent_total'] += calc['rent_total']
                    daily_headwise['cess_arrear'] += calc['cess_arrear']
                    daily_headwise['cess_current'] += calc['cess_current']
                    daily_headwise['cess'] += calc['cess_total']
                    daily_headwise['ncess_arrear'] += calc['ncess_arrear']
                    daily_headwise['ncess_current'] += calc['ncess_current']
                    daily_headwise['ncess'] += calc['ncess_total']
                    daily_headwise['cbwr_arrear'] += calc['cbwr_arrear']
                    daily_headwise['cbwr_current'] += calc['cbwr_current']
                    daily_headwise['cbwr'] += calc['cbwr_total']
                    daily_headwise['fwr_total'] += calc['fwr_total']
                    daily_headwise['lr_interest'] += calc['lr_interest']
                    daily_headwise['cess_interest'] += calc['cess_interest']

                    first_transaction = False
                    current_row += 1

                # Add date total row
                date_str = current_date.strftime('%d-%m-%Y')
                ws.cell(row=current_row, column=1).value = village_name
                ws.cell(row=current_row, column=1).border = thin_border

                ws.cell(row=current_row, column=2).value = f"{date_str} Total"
                ws.cell(row=current_row, column=2).font = bold_font
                ws.cell(row=current_row, column=2).border = thin_border

                # Add borders to all columns in total row
                for col in range(1, 23):
                    ws.cell(row=current_row, column=col).border = thin_border

                # Calculate range for SUM formulas
                first_tx_row = current_row - len(date_group)
                last_tx_row = current_row - 1

                # Add SUM formulas for ALL revenue columns (E through V)
                # RENT ARREAR to TOTAL (columns 5-22)
                revenue_columns = {
                    5: 'E',   # RENT ARREAR
                    6: 'F',   # RENT CURRENT
                    7: 'G',   # RENT TOTAL
                    8: 'H',   # CESS ARREAR
                    9: 'I',   # CESS CURRENT
                    10: 'J',  # CESS TOTAL
                    11: 'K',  # NCESS ARREAR
                    12: 'L',  # NCESS CURRENT
                    13: 'M',  # NCESS TOTAL
                    14: 'N',  # CBWR ARREAR
                    15: 'O',  # CBWR CURRENT
                    16: 'P',  # CBWR TOTAL
                    17: 'Q',  # LR INTEREST
                    18: 'R',  # CESS INTEREST
                    19: 'S',  # DFEES (if present)
                    20: 'T',  # MR ARREAR
                    21: 'U',  # MR CURRENT
                    22: 'V'   # TOTAL
                }

                for col_num, col_letter in revenue_columns.items():
                    ws.cell(row=current_row, column=col_num).value = f"=SUM({col_letter}{first_tx_row}:{col_letter}{last_tx_row})"
                    ws.cell(row=current_row, column=col_num).font = bold_font
                    ws.cell(row=current_row, column=col_num).number_format = '0.00'

                current_row += 1

                # Add "Previous Total" row
                # IMPORTANT: Don't show village name in Previous Total row (blank as per sample)
                ws.cell(row=current_row, column=1).border = thin_border  # Village column blank

                ws.cell(row=current_row, column=2).value = "Previous Total"
                ws.cell(row=current_row, column=2).font = bold_font
                ws.cell(row=current_row, column=2).border = thin_border

                # Add borders to all columns in previous total row
                for col in range(1, 23):
                    ws.cell(row=current_row, column=col).border = thin_border

                # Write headwise previous totals (columns 5-21)
                ws.cell(row=current_row, column=5).value = previous_headwise['rent_arrear']
                ws.cell(row=current_row, column=5).font = bold_font
                ws.cell(row=current_row, column=5).number_format = '0.00'

                ws.cell(row=current_row, column=6).value = previous_headwise['rent_current']
                ws.cell(row=current_row, column=6).font = bold_font
                ws.cell(row=current_row, column=6).number_format = '0.00'

                ws.cell(row=current_row, column=7).value = previous_headwise['rent_total']
                ws.cell(row=current_row, column=7).font = bold_font
                ws.cell(row=current_row, column=7).number_format = '0.00'

                ws.cell(row=current_row, column=8).value = previous_headwise['cess_arrear']
                ws.cell(row=current_row, column=8).font = bold_font
                ws.cell(row=current_row, column=8).number_format = '0.00'

                ws.cell(row=current_row, column=9).value = previous_headwise['cess_current']
                ws.cell(row=current_row, column=9).font = bold_font
                ws.cell(row=current_row, column=9).number_format = '0.00'

                ws.cell(row=current_row, column=10).value = previous_headwise['cess']
                ws.cell(row=current_row, column=10).font = bold_font
                ws.cell(row=current_row, column=10).number_format = '0.00'

                ws.cell(row=current_row, column=11).value = previous_headwise['ncess_arrear']
                ws.cell(row=current_row, column=11).font = bold_font
                ws.cell(row=current_row, column=11).number_format = '0.00'

                ws.cell(row=current_row, column=12).value = previous_headwise['ncess_current']
                ws.cell(row=current_row, column=12).font = bold_font
                ws.cell(row=current_row, column=12).number_format = '0.00'

                ws.cell(row=current_row, column=13).value = previous_headwise['ncess']
                ws.cell(row=current_row, column=13).font = bold_font
                ws.cell(row=current_row, column=13).number_format = '0.00'

                ws.cell(row=current_row, column=14).value = previous_headwise['cbwr_arrear']
                ws.cell(row=current_row, column=14).font = bold_font
                ws.cell(row=current_row, column=14).number_format = '0.00'

                ws.cell(row=current_row, column=15).value = previous_headwise['cbwr_current']
                ws.cell(row=current_row, column=15).font = bold_font
                ws.cell(row=current_row, column=15).number_format = '0.00'

                ws.cell(row=current_row, column=16).value = previous_headwise['cbwr']
                ws.cell(row=current_row, column=16).font = bold_font
                ws.cell(row=current_row, column=16).number_format = '0.00'

                # FWR columns (17-19) - only TOTAL tracked
                ws.cell(row=current_row, column=19).value = previous_headwise['fwr_total']
                ws.cell(row=current_row, column=19).font = bold_font
                ws.cell(row=current_row, column=19).number_format = '0.00'

                ws.cell(row=current_row, column=20).value = previous_headwise['lr_interest']
                ws.cell(row=current_row, column=20).font = bold_font
                ws.cell(row=current_row, column=20).number_format = '0.00'

                ws.cell(row=current_row, column=21).value = previous_headwise['cess_interest']
                ws.cell(row=current_row, column=21).font = bold_font
                ws.cell(row=current_row, column=21).number_format = '0.00'

                ws.cell(row=current_row, column=22).value = previous_total
                ws.cell(row=current_row, column=22).font = bold_font
                ws.cell(row=current_row, column=22).number_format = '0.00'
                prev_total_row = current_row
                current_row += 1

                # Add "G.Total" row with formulas
                # IMPORTANT: Don't show village name in G.Total row (blank as per sample)
                ws.cell(row=current_row, column=1).border = thin_border  # Village column blank

                ws.cell(row=current_row, column=2).value = "G.Total"
                ws.cell(row=current_row, column=2).font = bold_font
                ws.cell(row=current_row, column=2).border = thin_border

                # Add borders to all columns in G.Total row
                for col in range(1, 23):
                    ws.cell(row=current_row, column=col).border = thin_border

                # Add formulas for ALL headwise columns (E through V)
                # Formula: =[Daily Total] + [Previous Total]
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

                ws.cell(row=current_row, column=16).value = f"=P{current_row-2}+P{current_row-1}"
                ws.cell(row=current_row, column=16).font = bold_font
                ws.cell(row=current_row, column=16).number_format = '0.00'

                # FWR columns (17-19)
                ws.cell(row=current_row, column=19).value = f"=S{current_row-2}+S{current_row-1}"
                ws.cell(row=current_row, column=19).font = bold_font
                ws.cell(row=current_row, column=19).number_format = '0.00'

                ws.cell(row=current_row, column=20).value = f"=T{current_row-2}+T{current_row-1}"
                ws.cell(row=current_row, column=20).font = bold_font
                ws.cell(row=current_row, column=20).number_format = '0.00'

                ws.cell(row=current_row, column=21).value = f"=U{current_row-2}+U{current_row-1}"
                ws.cell(row=current_row, column=21).font = bold_font
                ws.cell(row=current_row, column=21).number_format = '0.00'

                # TOTAL column
                ws.cell(row=current_row, column=22).value = f"=V{current_row-2}+V{current_row-1}"
                ws.cell(row=current_row, column=22).font = bold_font
                ws.cell(row=current_row, column=22).number_format = '0.00'
                gtotal_row = current_row
                current_row += 1

                # Check if deposit was made on this date for this village
                if date_dt in deposit_dates_parsed:
                    # Calculate deposit amount (daily_total + previous_total)
                    deposit_amount = daily_total + previous_total

                    # Convert amount to words
                    try:
                        amount_int = int(deposit_amount)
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
                    for col in range(1, 23):
                        ws.cell(row=current_row, column=col).border = thin_border

                    current_row += 1

                    # Reset ALL headwise totals + previous_total immediately after deposit
                    previous_total = 0
                    for key in previous_headwise:
                        previous_headwise[key] = 0

                # Update running totals for next iteration (ONLY if NOT a deposit date)
                if date_dt not in deposit_dates_parsed:
                    # Normal flow: accumulate values
                    previous_total = daily_total + previous_total
                    previous_headwise['rent_arrear'] += daily_headwise['rent_arrear']
                    previous_headwise['rent_current'] += daily_headwise['rent_current']
                    previous_headwise['rent_total'] += daily_headwise['rent_total']
                    previous_headwise['cess_arrear'] += daily_headwise['cess_arrear']
                    previous_headwise['cess_current'] += daily_headwise['cess_current']
                    previous_headwise['cess'] += daily_headwise['cess']
                    previous_headwise['ncess_arrear'] += daily_headwise['ncess_arrear']
                    previous_headwise['ncess_current'] += daily_headwise['ncess_current']
                    previous_headwise['ncess'] += daily_headwise['ncess']
                    previous_headwise['cbwr_arrear'] += daily_headwise['cbwr_arrear']
                    previous_headwise['cbwr_current'] += daily_headwise['cbwr_current']
                    previous_headwise['cbwr'] += daily_headwise['cbwr']
                    previous_headwise['fwr_total'] += daily_headwise['fwr_total']
                    previous_headwise['lr_interest'] += daily_headwise['lr_interest']
                    previous_headwise['cess_interest'] += daily_headwise['cess_interest']
                # If deposit: leave previous_total and previous_headwise at 0 (already reset above)

            # CASE 2: No transactions on this date, but check for deposit-only date
            elif date_dt in deposit_dates_parsed:
                # Deposit on date with NO transactions
                # Only write deposit statement if there are accumulated amounts
                if previous_total > 0 or any(v > 0 for v in previous_headwise.values()):
                    deposit_amount = previous_total
                    date_str = current_date.strftime('%d-%m-%Y')

                    # Convert amount to words
                    try:
                        amount_int = int(deposit_amount)
                        words = num2words(amount_int, lang='en_IN')
                        words = words[0].upper() + words[1:]  # Capitalize first letter
                    except:
                        words = "in words"

                    # Add deposit note row WITHOUT transaction/total rows
                    # (since there were no transactions on this date)
                    deposit_note = f"Deposited an amount of {deposit_amount:.2f} ({words} Ruppes) At Tahasil office on dated {date_str} Vide Mr no "
                    ws.cell(row=current_row, column=1).value = village_name
                    ws.cell(row=current_row, column=1).border = thin_border

                    ws.cell(row=current_row, column=2).value = deposit_note
                    ws.cell(row=current_row, column=2).font = italic_font
                    ws.cell(row=current_row, column=2).border = thin_border

                    # Add borders to all columns in deposit note row
                    for col in range(1, 23):
                        ws.cell(row=current_row, column=col).border = thin_border

                    current_row += 1

                    # Reset ALL headwise totals + previous_total after deposit
                    previous_total = 0
                    for key in previous_headwise:
                        previous_headwise[key] = 0

        # End of village - move to next village (previous_total resets to 0 automatically)

    # Adjust column widths
    ws.column_dimensions['A'].width = 15  # Village
    ws.column_dimensions['B'].width = 20  # Date
    ws.column_dimensions['C'].width = 20  # Mr no
    ws.column_dimensions['D'].width = 12  # Khata no
    for col in ['E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V']:
        ws.column_dimensions[col].width = 12

    # Save workbook
    wb.save(output_file)
    print(f"VILLAGEWARI generated successfully: {output_file}")
    print(f"Total rows: {current_row - 1}")


if __name__ == "__main__":
    # Extract transactions
    print("=== VILLAGEWARI GENERATOR ===\n")

    portal_folder = "sample download"
    sample_input_file = "SAMPLE INPUT.xlsx"

    print("Step 1: Extracting transactions...")
    transactions_df = extract_all_transactions(portal_folder, sample_input_file)

    if len(transactions_df) == 0:
        print("Error: No transactions found!")
        exit(1)

    # Test deposit dates (same as SADARSIHA)
    deposit_dates = ['2025-10-15', '2025-10-18']

    print(f"\nStep 2: Generating VILLAGEWARI with deposit dates: {deposit_dates}...")
    output_file = "VILLAGEWARI_FINAL.xlsx"

    generate_villagewari(transactions_df, deposit_dates, output_file)

    print("\nDone! Please review the generated file.")
