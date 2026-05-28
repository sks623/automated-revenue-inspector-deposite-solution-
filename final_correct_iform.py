"""
FINAL CORRECT I-FORM GENERATOR
Based on complete understanding:

1. Village name from filename (portal) or column value (sample input)
2. Sample Input: Extract from Column F onwards (position-based)
3. Portal: Extract from Rent Arrear onwards (hardcoded)
4. Merge column variations (water_rate_cbwr_arrear = cbwr_arrear)
5. CBWR = CBWR ARREAR + CBWR CURRENT (no interest)
6. FWR = FWR ARREAR + FWR CURRENT (no interest)
7. Recalculate ALL totals
8. Dynamic columns
9. Exact formatting
"""

import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
import os
import re

# =============================================================================
# COLUMN NAME NORMALIZATION
# =============================================================================

def normalize_column_name(combined_name):
    """
    Normalize column name to standard form

    Key normalizations:
    - water_rate_cbwr_arrear → cbwr_arrear
    - water_rate_fwr_current → fwr_current
    - Rent Arr → lr_arrear
    - LR Arrear → lr_arrear
    - Rent curr → lr_current
    """
    name = combined_name.lower().strip()

    # Remove extra spaces
    name = re.sub(r'\s+', ' ', name)

    # Normalize LR/Rent (they are the same)
    name = name.replace('l.r', 'lr')
    name = name.replace('rent ', 'lr ')
    name = name.replace(' rent', ' lr')
    name = name.replace('rent_', 'lr_')

    # Normalize Arr/Arrear
    if 'arr' in name and 'current' not in name and 'arrear' not in name:
        name = name.replace(' arr', ' arrear')
        name = name.replace('arr ', 'arrear ')
        name = name.replace('_arr', '_arrear')

    # Normalize curr/current
    if 'curr' in name and 'current' not in name:
        name = name.replace('curr', 'current')

    # Normalize interest/intrest
    name = name.replace('intrest', 'interest')

    # CRITICAL: Remove water_rate prefix completely
    name = name.replace('water_rate_cbwr', 'cbwr')
    name = name.replace('water_rate_fwr', 'fwr')
    name = name.replace('water_rate', '')
    name = name.replace('water rate', '')

    # Normalize CBWR/FWR variations
    name = name.replace('c.b.w.r', 'cbwr')
    name = name.replace('f.w.r', 'fwr')
    name = name.replace('c b w r', 'cbwr')
    name = name.replace('f w r', 'fwr')

    # Replace spaces with underscores
    name = name.replace(' ', '_')

    # Clean up double underscores
    while '__' in name:
        name = name.replace('__', '_')

    # Remove leading/trailing underscores
    name = name.strip('_')

    return name

def build_column_names_from_3_rows(row0, row1, row2):
    """
    Build column names from 3-row header structure
    """
    columns = []

    for i in range(len(row0)):
        parts = []

        # Get values from each row
        val0 = str(row0[i]).strip() if pd.notna(row0[i]) and str(row0[i]).strip().lower() not in ['nan', ''] else ''
        val1 = str(row1[i]).strip() if pd.notna(row1[i]) and str(row1[i]).strip().lower() not in ['nan', ''] else ''
        val2 = str(row2[i]).strip() if pd.notna(row2[i]) and str(row2[i]).strip().lower() not in ['nan', ''] else ''

        # Combine non-empty parts
        if val0: parts.append(val0)
        if val1 and val1 != val0: parts.append(val1)
        if val2 and val2 not in parts: parts.append(val2)

        combined = ' '.join(parts)
        normalized = normalize_column_name(combined) if combined else f'col_{i}'
        columns.append(normalized)

    return columns

# =============================================================================
# DATA EXTRACTION - PORTAL DOWNLOADS
# =============================================================================

def extract_portal_download(file_path):
    """
    Extract data from portal download file
    Village name from FILENAME
    Extract from Rent Arrear onwards (hardcoded)
    """
    print(f"  Reading {os.path.basename(file_path)}...")

    # Village name from filename
    village_name = os.path.splitext(os.path.basename(file_path))[0]
    print(f"    Village: {village_name}")

    # Read HTML table
    tables = pd.read_html(file_path, encoding='utf-16')
    df = tables[0]

    # Build column names from rows 1, 2, 3 (0 is title)
    row0 = df.iloc[1]
    row1 = df.iloc[2]
    row2 = df.iloc[3]

    column_names = build_column_names_from_3_rows(row0, row1, row2)

    # Extract data rows (skip first 4 rows which are headers)
    data_rows = []

    for idx in range(4, len(df)):
        row = df.iloc[idx]

        # Skip TOTAL row
        if pd.notna(row.iloc[3]) and 'total' in str(row.iloc[3]).lower():
            print(f"    Found TOTAL row at index {idx}, skipping...")
            continue

        # Extract values
        row_dict = {'village': village_name}

        for col_idx, col_name in enumerate(column_names):
            if col_idx < len(row):
                val = row.iloc[col_idx]
                if pd.notna(val):
                    try:
                        row_dict[col_name] = float(val)
                    except:
                        row_dict[col_name] = val
                else:
                    row_dict[col_name] = 0

        data_rows.append(row_dict)

    print(f"    Extracted {len(data_rows)} transaction rows")

    return pd.DataFrame(data_rows)

# =============================================================================
# DATA EXTRACTION - SAMPLE INPUT
# =============================================================================

def extract_sample_input(file_path):
    """
    Extract data from SAMPLE INPUT.xlsx
    Village name from COLUMN VALUE (not calculated)
    Extract from COLUMN F onwards (position-based, not name-based)
    """
    print(f"  Reading {os.path.basename(file_path)}...")

    # Read file without header
    df_raw = pd.read_excel(file_path, header=None)

    # Detect header structure
    row0_str = ' '.join([str(x).lower() for x in df_raw.iloc[0].tolist() if pd.notna(x)])

    # Check if 3-row structure
    if 'sl no' in row0_str or 'village' in row0_str or 'payment' in row0_str:
        print("    Detected 3-row header structure")

        # Build column names from rows 0 and 1 ONLY (Row 2 is first data row!)
        row0 = df_raw.iloc[0]
        row1 = df_raw.iloc[1]

        # For first 5 columns (A-E): Sl No, Village, Payment Date, Receipt Number, Khatiyan
        base_cols = []
        for i in range(5):
            val = str(row0[i]).strip() if pd.notna(row0[i]) else f'col_{i}'
            base_cols.append(normalize_column_name(val))

        # For Column F onwards (index 5+): Build from Row 0 and Row 1
        # Row 0 has main categories: Rent, Cess, Ncess, Water Rate, MR ARREAR, MR CURRENT, etc.
        # Row 1 has sub-categories: CBWR, FWR (under Water Rate)

        revenue_cols = []
        i = 5  # Start from column F

        while i < len(df_raw.columns):
            val0 = str(row0[i]).strip() if pd.notna(row0[i]) else ''
            val1 = str(row1[i]).strip() if pd.notna(row1[i]) else ''

            # Special handling for multi-column categories
            if val0.lower() == 'rent':
                # Rent has 3 columns: Arr, curr, Total
                revenue_cols.append('lr_arrear')
                revenue_cols.append('lr_current')
                revenue_cols.append('lr_total')
                i += 3
            elif val0.lower() == 'cess':
                # Cess has 3 columns: Arr, curr, Total
                revenue_cols.append('cess_arrear')
                revenue_cols.append('cess_current')
                revenue_cols.append('cess_total')
                i += 3
            elif val0.lower() == 'ncess':
                # Ncess has 3 columns: Arr, curr, Total
                revenue_cols.append('ncess_arrear')
                revenue_cols.append('ncess_current')
                revenue_cols.append('ncess_total')
                i += 3
            elif val0.lower() == 'water rate':
                # Water Rate has CBWR (Arr, curr) and FWR (Arr, curr, Total) = 5 columns
                revenue_cols.append('cbwr_arrear')
                revenue_cols.append('cbwr_current')
                revenue_cols.append('fwr_arrear')
                revenue_cols.append('fwr_current')
                revenue_cols.append('fwr_total')  # or water_rate_total
                i += 5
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
            elif 'grand' in val0.lower() and 'total' in val0.lower():
                revenue_cols.append('grand_total')
                i += 1
            else:
                # Unknown column - use raw name
                revenue_cols.append(normalize_column_name(val0))
                i += 1

        column_names = base_cols + revenue_cols
        data_start_row = 3  # Data starts from row 3 (row 2 is kutrumali data)
    else:
        print("    Detected 1-row header structure")
        column_names = [normalize_column_name(str(x)) if pd.notna(x) else f'col_{i}'
                       for i, x in enumerate(df_raw.iloc[0])]
        data_start_row = 1

    print(f"    Column names (first 10): {column_names[:10]}")

    # Extract data rows
    data_rows = []

    for idx in range(data_start_row, len(df_raw)):
        row = df_raw.iloc[idx]

        # Skip empty rows
        if row.isna().all():
            continue

        row_dict = {}

        # Extract from COLUMN F onwards (index 5+) for revenue data
        for col_idx, col_name in enumerate(column_names):
            if col_idx < len(row):
                val = row.iloc[col_idx]
                if pd.notna(val):
                    try:
                        row_dict[col_name] = float(val)
                    except:
                        row_dict[col_name] = val
                else:
                    row_dict[col_name] = 0

        # Only add if has village name
        if 'village' in row_dict and pd.notna(row_dict['village']):
            village_str = str(row_dict['village']).strip().lower()
            if village_str and village_str not in ['nan', 'village', '']:
                data_rows.append(row_dict)

    print(f"    Extracted {len(data_rows)} transaction rows")

    return pd.DataFrame(data_rows)

# =============================================================================
# DATA CONSOLIDATION
# =============================================================================

def consolidate_all_data(portal_folder, sample_input_file):
    """
    Consolidate all data from portal + sample input
    """
    print("\n" + "="*80)
    print("STEP 1: EXTRACTING DATA FROM ALL SOURCES")
    print("="*80)

    all_data = []

    # Extract from portal downloads
    print("\nExtracting from portal downloads:")
    if os.path.exists(portal_folder):
        for filename in sorted(os.listdir(portal_folder)):
            if filename.endswith('.xls'):
                file_path = os.path.join(portal_folder, filename)
                try:
                    df = extract_portal_download(file_path)
                    all_data.append(df)
                except Exception as e:
                    print(f"    ERROR reading {filename}: {e}")

    # Extract from sample input
    print("\nExtracting from sample input:")
    if os.path.exists(sample_input_file):
        try:
            df = extract_sample_input(sample_input_file)
            all_data.append(df)
        except Exception as e:
            print(f"    ERROR reading sample input: {e}")

    # Combine all data
    print("\nCombining all data...")
    combined_df = pd.concat(all_data, ignore_index=True, sort=False)

    # Fill NaN with 0 for numeric columns
    for col in combined_df.columns:
        if col not in ['village', 'payment_date', 'receipt_number', 'khatiyan', 'sl_no', 'sl_no.']:
            combined_df[col] = combined_df[col].fillna(0)

    print(f"Total transactions: {len(combined_df)}")
    print(f"Total unique columns: {len(combined_df.columns)}")

    return combined_df

def group_by_village(df):
    """
    Group by village name (string) and sum all revenue columns
    Normalize village names: lowercase, strip spaces, filter invalid
    """
    print("\n" + "="*80)
    print("STEP 2: GROUPING BY VILLAGE")
    print("="*80)

    # Normalize village names
    df['village_normalized'] = df['village'].apply(lambda x: str(x).strip().title() if pd.notna(x) else '')

    # Filter out invalid villages
    df = df[df['village_normalized'] != '']
    df = df[~df['village_normalized'].isin(['0', 'Nan', 'None', ''])]

    print(f"  Filtered invalid villages")
    print(f"  Remaining villages: {df['village_normalized'].unique().tolist()}")

    # Identify numeric columns to sum
    exclude_cols = ['village', 'village_normalized', 'payment_date', 'receipt_number', 'khatiyan', 'sl_no', 'sl_no.']
    numeric_cols = [col for col in df.columns if col not in exclude_cols]

    # Group by normalized village name and sum
    village_summary = df.groupby('village_normalized')[numeric_cols].sum().reset_index()
    village_summary.rename(columns={'village_normalized': 'village'}, inplace=True)

    print(f"Total villages: {len(village_summary)}")
    try:
        print(f"Villages: {village_summary['village'].tolist()}")
    except:
        print("Villages: (list contains non-ASCII characters)")

    return village_summary

# =============================================================================
# CALCULATE DERIVED FIELDS
# =============================================================================

def calculate_derived_fields(df):
    """
    Calculate:
    - LR INTREST = RENT INTREST + CBWR INTREST + FWR INTREST
    - CESS INTREST = CESS INTREST + NCESS INTREST
    - CBWR TOTAL = CBWR ARREAR + CBWR CURRENT (no interest!)
    - FWR TOTAL = FWR ARREAR + FWR CURRENT (no interest!)
    - TOTAL OF CBWR AND FWR = CBWR TOTAL + FWR TOTAL
    - GRAND TOTAL = Sum of all revenue columns
    """
    print("\n" + "="*80)
    print("STEP 3: CALCULATING DERIVED FIELDS")
    print("="*80)

    # LR INTREST
    lr_interest_components = ['lr_interest', 'rent_interest', 'cbwr_interest', 'fwr_interest']
    df['lr_interest_total'] = 0
    for comp in lr_interest_components:
        if comp in df.columns:
            df['lr_interest_total'] += df[comp]
            print(f"  Adding {comp} to LR INTREST")

    # CESS INTREST
    cess_interest_components = ['cess_interest', 'ncess_interest']
    df['cess_interest_total'] = 0
    for comp in cess_interest_components:
        if comp in df.columns:
            df['cess_interest_total'] += df[comp]
            print(f"  Adding {comp} to CESS INTREST")

    # CBWR TOTAL = CBWR ARREAR + CBWR CURRENT (NO INTEREST)
    if 'cbwr_arrear' in df.columns and 'cbwr_current' in df.columns:
        df['cbwr_total'] = df['cbwr_arrear'] + df['cbwr_current']
        print(f"  Calculated CBWR TOTAL = CBWR ARREAR + CBWR CURRENT")

    # FWR TOTAL = FWR ARREAR + FWR CURRENT (NO INTEREST)
    if 'fwr_arrear' in df.columns and 'fwr_current' in df.columns:
        df['fwr_total'] = df['fwr_arrear'] + df['fwr_current']
        print(f"  Calculated FWR TOTAL = FWR ARREAR + FWR CURRENT")

    # TOTAL OF CBWR AND FWR
    if 'cbwr_total' in df.columns and 'fwr_total' in df.columns:
        df['cbwr_fwr_total'] = df['cbwr_total'] + df['fwr_total']
        print(f"  Calculated TOTAL OF CBWR AND FWR")

    # Initialize OTHERS column if not exists
    if 'others' not in df.columns:
        df['others'] = 0

    # Initialize DFEES column if not exists
    if 'dfees' not in df.columns:
        df['dfees'] = 0

    # GRAND TOTAL = Sum of ONLY the 18 standard columns (excluding intermediate calculations)
    # Use the exact columns that will appear in I-Form output
    total_components = [
        'lr_arrear', 'lr_current', 'cess_arrear', 'cess_current',
        'ncess_arrear', 'ncess_current', 'cbwr_arrear', 'cbwr_current',
        'fwr_arrear', 'fwr_current', 'mr_arrear', 'mr_current',
        'lr_interest_total', 'cess_interest_total', 'dfees', 'others'
    ]

    df['grand_total_calculated'] = 0
    for col in total_components:
        if col in df.columns:
            df['grand_total_calculated'] += df[col].fillna(0)

    print(f"  Calculated GRAND TOTAL from 16 revenue columns")

    return df

# =============================================================================
# GENERATE I-FORM EXCEL
# =============================================================================

def generate_iform_excel(df, output_file, sample_outputs_file='SAMPLE OUTPUTS.xlsx'):
    """
    Generate I-Form Excel with exact formatting from SAMPLE OUTPUTS.xlsx
    """
    print("\n" + "="*80)
    print("STEP 4: GENERATING I-FORM EXCEL")
    print("="*80)

    # Read SAMPLE OUTPUTS to copy formatting
    try:
        wb_sample = openpyxl.load_workbook(sample_outputs_file)
        ws_sample = wb_sample['iform']
        print("  Loaded SAMPLE OUTPUTS.xlsx for formatting reference")
    except:
        ws_sample = None
        print("  WARNING: Could not load SAMPLE OUTPUTS.xlsx, using default formatting")

    # Create workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "iform"

    # Define styles (matching SAMPLE OUTPUTS)
    header_font = Font(bold=True, size=11)
    title_font = Font(bold=True, size=12)
    border = Border(left=Side(style='thin'), right=Side(style='thin'),
                    top=Side(style='thin'), bottom=Side(style='thin'))

    # Define fills (colors from SAMPLE OUTPUTS)
    header_fill = PatternFill(start_color='FFFF00', end_color='FFFF00', fill_type='solid')  # Yellow
    abstract_header_fill = PatternFill(start_color='00B0F0', end_color='00B0F0', fill_type='solid')  # Light blue
    total_fill = PatternFill(start_color='FFC000', end_color='FFC000', fill_type='solid')  # Orange

    # Row 1: DESIGNED BY SUSHANT (merged and colored yellow)
    ws.merge_cells('A1:R1')  # Merge A1 to R1 (18 columns)
    ws['A1'] = 'DESGINED BY SUSHANT '
    ws['A1'].font = title_font
    ws['A1'].fill = header_fill
    ws['A1'].alignment = Alignment(horizontal='left', vertical='center')

    # Row 2: I FORM FOR THE MONTH OF
    ws['A2'] = 'I FORM FOR THE MONTH OF '
    ws['A2'].font = title_font

    # Row 3: Blank

    # Row 4: Column Headers (FIXED 18 COLUMNS - exactly like SAMPLE OUTPUTS)
    output_columns = [
        ('village', 'Village'),
        ('lr_arrear', 'RENT ARREAR'),
        ('lr_current', 'RENT CURRENT'),
        ('cess_arrear', 'CESS ARREAR'),
        ('cess_current', 'CESS CURRENT'),
        ('ncess_arrear', 'NCESS ARREAR'),
        ('ncess_current', 'NCESS CURRENT'),
        ('cbwr_arrear', 'CBWR ARREAR'),
        ('cbwr_current', 'CBWR CURRENT'),
        ('fwr_arrear', 'FWR ARREAR'),
        ('fwr_current', 'FWR CURRENT'),
        ('mr_arrear', 'MR ARREAR'),
        ('mr_current', 'MR CURRENT'),
        ('lr_interest_total', 'LR INTREST'),
        ('cess_interest_total', 'CESS INTREST'),
        ('dfees', 'DFEES'),
        ('others', 'OTHERS'),
        ('grand_total_calculated', 'TOTAL')
    ]

    # Write headers with yellow background
    for col_idx, (internal_name, display_name) in enumerate(output_columns, 1):
        cell = ws.cell(row=4, column=col_idx, value=display_name)
        cell.font = header_font
        cell.border = border
        cell.fill = header_fill

    print(f"  Writing {len(df)} villages...")

    # Write village data (Row 5+)
    current_row = 5
    grand_totals = {col[0]: 0 for col in output_columns}

    for idx, row in df.iterrows():
        for col_idx, (internal_name, display_name) in enumerate(output_columns, 1):
            value = row.get(internal_name, 0)

            # Convert to number
            if pd.isna(value) or value is None:
                value = 0
            else:
                try:
                    value = float(value)
                except:
                    pass

            # Write cell
            ws.cell(row=current_row, column=col_idx, value=value)
            ws.cell(row=current_row, column=col_idx).border = border

            # Add to grand total (skip village column)
            if internal_name != 'village':
                try:
                    grand_totals[internal_name] += float(value)
                except:
                    pass

        current_row += 1

    # Write Grand Total row with orange background
    cell = ws.cell(row=current_row, column=1, value='Grand Total')
    cell.font = header_font
    cell.fill = total_fill
    cell.border = border

    for col_idx, (internal_name, display_name) in enumerate(output_columns, 1):
        if internal_name != 'village':
            cell = ws.cell(row=current_row, column=col_idx, value=grand_totals[internal_name])
            cell.font = header_font
            cell.fill = total_fill
            cell.border = border

    current_row += 1

    # Blank rows
    current_row += 2

    # ABSTRACT section
    ws.cell(row=current_row, column=2, value='ABSTRACT').font = title_font
    current_row += 1

    # Abstract headers with light blue background
    abstract_headers = ['', 'items', 'ARREAR', 'CURRENT', 'OTHER', 'TOTAL']
    for col_idx, header in enumerate(abstract_headers, 1):
        cell = ws.cell(row=current_row, column=col_idx, value=header)
        cell.font = header_font
        cell.border = border
        cell.fill = abstract_header_fill
    current_row += 1

    # Abstract data
    abstract_data = [
        ['1', 'L.R', grand_totals.get('lr_arrear', 0), grand_totals.get('lr_current', 0), 0],
        ['2', 'F.W.R', grand_totals.get('fwr_arrear', 0), grand_totals.get('fwr_current', 0), 0],
        ['3', 'C.B.W.R', grand_totals.get('cbwr_arrear', 0), grand_totals.get('cbwr_current', 0), 0],
        ['4', 'CESS', grand_totals.get('cess_arrear', 0), grand_totals.get('cess_current', 0), 0],
        ['5', 'N.CESS', grand_totals.get('ncess_arrear', 0), grand_totals.get('ncess_current', 0), 0],
        ['6', 'MR', grand_totals.get('mr_arrear', 0), grand_totals.get('mr_current', 0), 0],
        ['7', 'LR INTRESR', 0, grand_totals.get('lr_interest_total', 0), 0],
        ['8', 'CESS INTREST', 0, grand_totals.get('cess_interest_total', 0), 0],
    ]

    # Add Others if DFEES or OTHERS exist
    others_total = grand_totals.get('dfees', 0) + grand_totals.get('others', 0)
    if others_total > 0:
        abstract_data.append(['9', 'Others', 0, 0, others_total])

    # Write abstract data
    for abstract_row in abstract_data:
        total_val = sum(abstract_row[2:5])
        abstract_row.append(total_val)

        for col_idx, val in enumerate(abstract_row, 1):
            ws.cell(row=current_row, column=col_idx, value=val).border = border
        current_row += 1

    # Abstract Grand Total with orange background
    abs_arrear = sum([row[2] for row in abstract_data])
    abs_current = sum([row[3] for row in abstract_data])
    abs_other = sum([row[4] for row in abstract_data])
    abs_total = sum([row[5] for row in abstract_data])

    for col_idx, val in enumerate([None, 'Grand Total', abs_arrear, abs_current, abs_other, abs_total], 1):
        cell = ws.cell(row=current_row, column=col_idx, value=val)
        if val is not None:
            cell.font = header_font
            cell.fill = total_fill
        cell.border = border

    # Save file
    wb.save(output_file)
    print(f"\n[SUCCESS] I-Form saved to: {output_file}")

# =============================================================================
# MAIN EXECUTION
# =============================================================================

if __name__ == '__main__':
    print("\n" + "="*80)
    print("FINAL CORRECT I-FORM GENERATOR - STARTING")
    print("="*80)

    # Configuration
    portal_folder = 'sample download'
    sample_input_file = 'SAMPLE INPUT.xlsx'
    output_file = 'GENERATED_IFORM_NEW_DATA.xlsx'

    # Step 1: Consolidate all data
    consolidated_df = consolidate_all_data(portal_folder, sample_input_file)

    # Step 2: Group by village
    village_df = group_by_village(consolidated_df)

    # Step 3: Calculate derived fields
    village_df = calculate_derived_fields(village_df)

    # Step 3.5: Aggregate unknown columns into OTHERS
    print("\n" + "="*80)
    print("STEP 3.5: AGGREGATING UNKNOWN COLUMNS INTO OTHERS")
    print("="*80)

    # Identify known columns
    known_columns = ['village', 'lr_arrear', 'lr_current', 'cess_arrear', 'cess_current',
                     'ncess_arrear', 'ncess_current', 'cbwr_arrear', 'cbwr_current',
                     'fwr_arrear', 'fwr_current', 'mr_arrear', 'mr_current',
                     'lr_interest_total', 'cess_interest_total', 'dfees', 'others',
                     'grand_total_calculated',
                     # Intermediate columns to exclude
                     'payment_date', 'receipt_number', 'khatiyan', 'sl_no', 'sl_no.',
                     'lr_interest', 'rent_interest', 'cess_interest', 'ncess_interest',
                     'cbwr_interest', 'fwr_interest', 'lr_total', 'cess_total', 'ncess_total',
                     'rent_total', 'grand_total', 'cbwr_total', 'fwr_total', 'cbwr_fwr_total',
                     'water_rate_total', 'current', 'total', 'village_normalized']

    # Find unknown columns
    unknown_cols = [col for col in village_df.columns if col not in known_columns]

    if unknown_cols:
        print(f"  Found {len(unknown_cols)} unknown columns:")
        for col in unknown_cols:
            print(f"    - {col}")
            village_df['others'] += village_df[col].fillna(0)
        print(f"  All unknown columns added to OTHERS")

        # Recalculate GRAND TOTAL after adding to OTHERS
        total_components = [
            'lr_arrear', 'lr_current', 'cess_arrear', 'cess_current',
            'ncess_arrear', 'ncess_current', 'cbwr_arrear', 'cbwr_current',
            'fwr_arrear', 'fwr_current', 'mr_arrear', 'mr_current',
            'lr_interest_total', 'cess_interest_total', 'dfees', 'others'
        ]
        village_df['grand_total_calculated'] = 0
        for col in total_components:
            if col in village_df.columns:
                village_df['grand_total_calculated'] += village_df[col].fillna(0)
        print(f"  Recalculated GRAND TOTAL")
    else:
        print(f"  No unknown columns found")

    # Step 4: Generate I-Form Excel
    generate_iform_excel(village_df, output_file)

    print("\n" + "="*80)
    print("[COMPLETE] I-FORM GENERATION FINISHED!")
    print("="*80)
    print(f"\nGenerated file: {output_file}")
    print("Please compare with SAMPLE OUTPUTS.xlsx")
    print("\nVerify:")
    print("1. Village names are correct (from filename/column value)")
    print("2. Horizontal totals match")
    print("3. Grand totals match")
    print("4. Abstract calculations are correct")
