"""
Transaction-Level Data Extractor
Extracts individual transaction details from portal downloads and sample input
Used for SADARSIHA and CASHBOOK generation
"""

import pandas as pd
import os
import re
from datetime import datetime

def normalize_column_name(combined_name):
    """
    Normalize column name to standard form
    Same logic as final_correct_iform.py
    """
    name = combined_name.lower().strip()
    name = re.sub(r'\s+', ' ', name)

    # Normalize LR/Rent variations
    name = name.replace('l.r', 'lr')
    name = name.replace('rent ', 'lr ')
    if name.startswith('rent'):
        name = name.replace('rent', 'lr', 1)

    # Normalize CBWR/FWR variations
    name = name.replace('c.b.w.r', 'cbwr')
    name = name.replace('c b w r', 'cbwr')
    name = name.replace('water_rate_cbwr', 'cbwr')
    name = name.replace('water_rate_fwr', 'fwr')
    name = name.replace('water rate cbwr', 'cbwr')
    name = name.replace('water rate fwr', 'fwr')

    # Remove "water rate" prefix completely
    if 'water rate' in name:
        name = name.replace('water rate', '').strip()

    # Normalize arrear/current/interest/total
    name = name.replace('arr ', 'arrear ')
    name = name.replace(' arr', ' arrear')
    if name.endswith('arr'):
        name = name[:-3] + 'arrear'

    name = name.replace('curr ', 'current ')
    name = name.replace(' curr', ' current')
    if name.endswith('curr'):
        name = name[:-4] + 'current'

    name = name.replace('int ', 'interest ')
    name = name.replace(' int', ' interest')
    if name.endswith('int'):
        name = name[:-3] + 'interest'

    # Normalize MR variations
    name = name.replace('misc revenue', 'mr')
    name = name.replace('m.r', 'mr')

    # Clean up spaces
    name = re.sub(r'\s+', '_', name.strip())

    return name


def extract_value_by_name(row, columns, keywords, default=0):
    """
    Extract value from row by matching column name keywords
    """
    for idx, col_name in enumerate(columns):
        normalized = normalize_column_name(col_name)
        if all(kw in normalized for kw in keywords):
            try:
                val = row.iloc[idx] if hasattr(row, 'iloc') else row[idx]
                return float(val) if pd.notna(val) and str(val).strip() != '' else default
            except (ValueError, IndexError):
                return default
    return default


def parse_date(date_value):
    """
    Parse date from various formats to datetime object
    """
    if pd.isna(date_value):
        return None

    if isinstance(date_value, datetime):
        return date_value

    date_str = str(date_value).strip()
    if not date_str:
        return None

    # Try various formats
    formats = [
        '%Y-%m-%d',
        '%d-%m-%Y',
        '%d/%m/%Y',
        '%Y/%m/%d',
        '%d.%m.%Y',
        '%Y.%m.%d',
    ]

    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue

    # If all else fails, try pandas
    try:
        return pd.to_datetime(date_str)
    except:
        return None


def extract_transactions_from_portal(file_path):
    """
    Extract ALL transaction rows from portal download file (HTML .xls)
    Returns list of transaction dictionaries
    """
    transactions = []

    try:
        # Read HTML file with UTF-16 encoding
        tables = pd.read_html(file_path, encoding='utf-16')
        df = tables[0]

        # Extract village name from filename
        filename = os.path.basename(file_path)
        village_name = os.path.splitext(filename)[0]
        village_name = village_name.strip().title()

        # Build column names from 3-row header
        row1 = df.iloc[1]  # Main categories
        row2 = df.iloc[2]  # Sub-categories
        row3 = df.iloc[3]  # Details

        columns = []
        i = 0
        while i < len(row1):
            val1 = str(row1.iloc[i]).strip() if pd.notna(row1.iloc[i]) else ''
            val2 = str(row2.iloc[i]).strip() if pd.notna(row2.iloc[i]) else ''
            val3 = str(row3.iloc[i]).strip() if pd.notna(row3.iloc[i]) else ''

            # Combine non-empty parts
            parts = [p for p in [val1, val2, val3] if p and p.lower() not in ['nan', 'unnamed']]
            combined = ' '.join(parts) if parts else f'col_{i}'
            columns.append(combined)
            i += 1

        # Find TOTAL row (to know where data ends)
        total_row_idx = None
        for idx in range(4, len(df)):
            # Check column 3 (Khatiyan column) for "Total"
            if idx < len(df) and len(df.iloc[idx]) > 3:
                cell_val = df.iloc[idx].iloc[3]
                if pd.notna(cell_val) and 'total' in str(cell_val).lower():
                    total_row_idx = idx
                    break

        if total_row_idx is None:
            total_row_idx = len(df)

        # Extract ALL data rows (from row 4 to TOTAL row)
        for row_idx in range(4, total_row_idx):
            row = df.iloc[row_idx]

            # Extract basic fields
            payment_date = parse_date(row.iloc[1]) if len(row) > 1 else None
            receipt_no = str(row.iloc[2]).strip() if len(row) > 2 and pd.notna(row.iloc[2]) else ''
            khatiyan = str(row.iloc[3]).strip() if len(row) > 3 and pd.notna(row.iloc[3]) else ''

            # Skip if no valid data
            if not payment_date or not receipt_no:
                continue

            # Extract revenue fields using column name matching
            transaction = {
                'date': payment_date,
                'receipt_no': receipt_no,
                'khatiyan': khatiyan,
                'village': village_name,
                'source': 'portal',

                # Revenue fields
                'lr_arrear': extract_value_by_name(row, columns, ['lr', 'arrear']),
                'lr_current': extract_value_by_name(row, columns, ['lr', 'current']),
                'lr_interest': extract_value_by_name(row, columns, ['lr', 'interest']),

                'cess_arrear': extract_value_by_name(row, columns, ['cess', 'arrear']),
                'cess_current': extract_value_by_name(row, columns, ['cess', 'current']),
                'cess_interest': extract_value_by_name(row, columns, ['cess', 'interest']),

                'ncess_arrear': extract_value_by_name(row, columns, ['ncess', 'arrear']),
                'ncess_current': extract_value_by_name(row, columns, ['ncess', 'current']),
                'ncess_interest': extract_value_by_name(row, columns, ['ncess', 'interest']),

                'cbwr_arrear': extract_value_by_name(row, columns, ['cbwr', 'arrear']),
                'cbwr_current': extract_value_by_name(row, columns, ['cbwr', 'current']),
                'cbwr_interest': extract_value_by_name(row, columns, ['cbwr', 'interest']),

                'fwr_arrear': extract_value_by_name(row, columns, ['fwr', 'arrear']),
                'fwr_current': extract_value_by_name(row, columns, ['fwr', 'current']),
                'fwr_interest': extract_value_by_name(row, columns, ['fwr', 'interest']),

                # MR fields (not in portal data, will be 0)
                'mr_arrear': 0,
                'mr_current': 0,

                # DFEES, OTHERS (not in portal data)
                'dfees': 0,
                'others': 0,
            }

            transactions.append(transaction)

        print(f"  Extracted {len(transactions)} transactions from {filename}")

    except Exception as e:
        print(f"  Error reading {file_path}: {e}")

    return transactions


def extract_transactions_from_sample_input(file_path):
    """
    Extract ALL transaction rows from SAMPLE INPUT.xlsx
    Returns list of transaction dictionaries
    """
    transactions = []

    try:
        df_raw = pd.read_excel(file_path, header=None)

        # Build column names from Row 0 and Row 1 ONLY
        # Row 2 is first data row (kutrumali)
        row0 = df_raw.iloc[0]
        row1 = df_raw.iloc[1]

        revenue_cols = []
        i = 5  # Start from Column F (index 5)

        while i < len(row0):
            val0 = str(row0.iloc[i]).strip() if pd.notna(row0.iloc[i]) else ''
            val1 = str(row1.iloc[i]).strip() if pd.notna(row1.iloc[i]) else ''

            # Handle main categories with multiple columns
            if val0.lower() == 'rent' or val0.lower() == 'lr':
                revenue_cols.extend(['lr_arrear', 'lr_current', 'lr_total'])
                i += 3
            elif val0.lower() == 'cess':
                revenue_cols.extend(['cess_arrear', 'cess_current', 'cess_total'])
                i += 3
            elif val0.lower() == 'ncess':
                revenue_cols.extend(['ncess_arrear', 'ncess_current', 'ncess_total'])
                i += 3
            elif 'water' in val0.lower():
                # Check if CBWR or FWR
                if 'cbwr' in val1.lower() or 'c.b.w.r' in val1.lower():
                    revenue_cols.extend(['cbwr_arrear', 'cbwr_current', 'cbwr_total'])
                    i += 3
                elif 'fwr' in val1.lower() or 'f.w.r' in val1.lower():
                    revenue_cols.extend(['fwr_arrear', 'fwr_current', 'fwr_total'])
                    i += 3
                else:
                    i += 1
            elif 'mr' in val0.lower() and 'arrear' in val0.lower():
                revenue_cols.append('mr_arrear')
                i += 1
            elif 'mr' in val0.lower() and 'current' in val0.lower():
                revenue_cols.append('mr_current')
                i += 1
            elif 'lr' in val0.lower() and 'intrest' in val0.lower():
                revenue_cols.append('lr_interest')
                i += 1
            elif 'cess' in val0.lower() and 'intrest' in val0.lower():
                revenue_cols.append('cess_interest')
                i += 1
            elif 'dfees' in val0.lower():
                revenue_cols.append('dfees')
                i += 1
            elif 'others' in val0.lower():
                revenue_cols.append('others')
                i += 1
            elif 'grand' in val0.lower() or 'total' in val0.lower():
                revenue_cols.append('grand_total')
                i += 1
            else:
                # Unknown column -> goes to others
                revenue_cols.append('others')
                i += 1

        # Extract data rows (starting from Row 3, index 2)
        # Row 2 is first data row (kutrumali)
        data_start_row = 2

        for row_idx in range(data_start_row, len(df_raw)):
            row = df_raw.iloc[row_idx]

            # Column positions (fixed):
            # 0: Sl No
            # 1: Village
            # 2: Payment Date
            # 3: Receipt Number
            # 4: Khatiyan
            # 5+: Revenue columns

            village = str(row.iloc[1]).strip() if pd.notna(row.iloc[1]) else ''
            payment_date = parse_date(row.iloc[2]) if len(row) > 2 else None
            receipt_no = str(row.iloc[3]).strip() if len(row) > 3 and pd.notna(row.iloc[3]) else ''
            khatiyan = str(row.iloc[4]).strip() if len(row) > 4 and pd.notna(row.iloc[4]) else ''

            # Skip invalid rows
            if not village or village.lower() in ['nan', 'none', '0', '']:
                continue
            if not payment_date:
                continue

            # Extract revenue values from Column F onwards (index 5)
            revenue_data = {col: 0 for col in revenue_cols}
            for col_idx, col_name in enumerate(revenue_cols):
                actual_idx = 5 + col_idx
                if actual_idx < len(row):
                    val = row.iloc[actual_idx]
                    try:
                        revenue_data[col_name] = float(val) if pd.notna(val) and str(val).strip() != '' else 0
                    except ValueError:
                        revenue_data[col_name] = 0

            # Build transaction dictionary
            transaction = {
                'date': payment_date,
                'receipt_no': receipt_no,
                'khatiyan': khatiyan,
                'village': village.strip().title(),
                'source': 'sample_input',

                # Revenue fields (extract from revenue_data, default to 0)
                'lr_arrear': revenue_data.get('lr_arrear', 0),
                'lr_current': revenue_data.get('lr_current', 0),
                'lr_interest': revenue_data.get('lr_interest', 0),

                'cess_arrear': revenue_data.get('cess_arrear', 0),
                'cess_current': revenue_data.get('cess_current', 0),
                'cess_interest': revenue_data.get('cess_interest', 0),

                'ncess_arrear': revenue_data.get('ncess_arrear', 0),
                'ncess_current': revenue_data.get('ncess_current', 0),
                'ncess_interest': revenue_data.get('ncess_interest', 0),

                'cbwr_arrear': revenue_data.get('cbwr_arrear', 0),
                'cbwr_current': revenue_data.get('cbwr_current', 0),
                'cbwr_interest': revenue_data.get('cbwr_interest', 0),

                'fwr_arrear': revenue_data.get('fwr_arrear', 0),
                'fwr_current': revenue_data.get('fwr_current', 0),
                'fwr_interest': revenue_data.get('fwr_interest', 0),

                'mr_arrear': revenue_data.get('mr_arrear', 0),
                'mr_current': revenue_data.get('mr_current', 0),

                'dfees': revenue_data.get('dfees', 0),
                'others': revenue_data.get('others', 0),
            }

            transactions.append(transaction)

        print(f"  Extracted {len(transactions)} transactions from SAMPLE INPUT.xlsx")

    except Exception as e:
        print(f"  Error reading {file_path}: {e}")

    return transactions


def extract_all_transactions(portal_folder, sample_input_file):
    """
    Extract all transactions from both portal downloads and sample input
    Returns consolidated DataFrame
    """
    all_transactions = []

    print("Extracting transactions from portal downloads...")
    if os.path.exists(portal_folder):
        for filename in os.listdir(portal_folder):
            if filename.endswith('.xls'):
                file_path = os.path.join(portal_folder, filename)
                transactions = extract_transactions_from_portal(file_path)
                all_transactions.extend(transactions)
    else:
        print(f"  Warning: Portal folder not found: {portal_folder}")

    print("\nExtracting transactions from sample input...")
    if sample_input_file and os.path.exists(sample_input_file):
        transactions = extract_transactions_from_sample_input(sample_input_file)
        all_transactions.extend(transactions)
    else:
        if sample_input_file:
            print(f"  Warning: Sample input file not found: {sample_input_file}")
        else:
            print(f"  Info: No sample input file provided (offline files skipped)")

    # Convert to DataFrame
    df = pd.DataFrame(all_transactions)

    if len(df) > 0:
        # Add original order column to preserve input sequence
        df['original_order'] = range(len(df))

        # Sort by date AND original order
        df = df.sort_values(['date', 'original_order']).reset_index(drop=True)

        print(f"\nTotal transactions extracted: {len(df)}")
        print(f"Date range: {df['date'].min()} to {df['date'].max()}")
        print(f"Unique villages: {df['village'].nunique()}")
        print(f"Villages: {sorted(df['village'].unique())}")
    else:
        print("\nNo transactions extracted!")

    return df


if __name__ == "__main__":
    # Test the extractor
    portal_folder = "sample download"
    sample_input_file = "SAMPLE INPUT.xlsx"

    df = extract_all_transactions(portal_folder, sample_input_file)

    if len(df) > 0:
        print("\n=== Sample Transactions ===")
        print(df.head(10))

        print("\n=== Column Summary ===")
        print(df.columns.tolist())

        # Save to CSV for inspection
        df.to_csv('transactions_extracted.csv', index=False)
        print("\nSaved to transactions_extracted.csv for inspection")
