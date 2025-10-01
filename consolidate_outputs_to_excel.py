import os
import glob
import pandas as pd

OUT_DIR = "outputs"
EXCEL_PATH = os.path.join(OUT_DIR, "promotions_analysis.xlsx")

def safe_sheet_name(name: str) -> str:
    # Excel sheet name max 31 chars, no []:*?/\
    invalid = set('[]:*?/\\')
    clean = ''.join(ch for ch in name if ch not in invalid)
    return (clean[:31]) or "sheet"

def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    csv_paths = sorted(glob.glob(os.path.join(OUT_DIR, "*.csv")))
    if not csv_paths:
        print("No CSV files found in outputs/.")
        return

    with pd.ExcelWriter(EXCEL_PATH, engine="xlsxwriter") as writer:
        for path in csv_paths:
            try:
                df = pd.read_csv(path)
            except Exception:
                # Try parquet if not CSV (fallback)
                try:
                    df = pd.read_parquet(path)
                except Exception:
                    print(f"Skipping unreadable file: {path}")
                    continue
            base = os.path.basename(path)
            sheet = safe_sheet_name(os.path.splitext(base)[0])
            # Ensure unique sheet names if collisions
            orig_sheet = sheet
            idx = 1
            while sheet in writer.sheets:
                sheet = safe_sheet_name(f"{orig_sheet}_{idx}")
                idx += 1
            df.to_excel(writer, sheet_name=sheet, index=False)
    print(f"Wrote Excel workbook: {EXCEL_PATH}")

if __name__ == "__main__":
    main()


