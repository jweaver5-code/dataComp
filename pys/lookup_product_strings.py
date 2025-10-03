import pandas as pd
import os

DATA_DIR = "../completejourney_py/completejourney_py/data"

# Collected from prior drill-down outputs
PRODUCT_IDS = [
    983795, 1028891, 1112825, 849578, 938596, 9677886, 849697, 1022066, 12384177, 1005172,
    890695, 9527159, 9553397, 856252, 883404, 1101173, 1038217, 1071342, 999971, 1128016,
    846634, 1135932, 926465, 971660, 871097, 1112957, 1128271, 832288, 1034383, 5566800,
    949023, 1069506, 982469, 5569135, 1052294, 1027569, 1075368, 1037840, 912704, 1022097,
    944836, 1044078, 844179, 874972, 12810393, 12810391, 1000753, 1070702, 863447, 985999,
    1128240, 970747, 916122, 897954, 946995, 828106, 12731432, 1135258,
    949965, 837304, 869047, 1053730, 929341, 1090784, 7467039, 1042907, 1123842, 6464086,
    887474, 839419, 833940, 904129, 854405, 871061, 1062966, 1083446, 1012587,
    1121393, 903463, 1000237, 909268, 859427, 1101706, 995478, 948086, 859191, 892314,
    930118, 1006184, 995965, 1135476, 860299, 847982, 1023720, 1024306, 1127831, 1007195
]

def build_product_string(row: pd.Series) -> str:
    parts = []
    if pd.notna(row.get('brand')):
        parts.append(str(row['brand']))
    if pd.notna(row.get('product_category')):
        parts.append(str(row['product_category']))
    if pd.notna(row.get('product_type')):
        parts.append(str(row['product_type']))
    if pd.notna(row.get('package_size')):
        parts.append(str(row['package_size']))
    return " | ".join(parts) if parts else "(no description available)"

def main():
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))[[
        'product_id', 'manufacturer_id', 'department', 'brand', 'product_category', 'product_type', 'package_size'
    ]]
    lookup = products[products['product_id'].isin(PRODUCT_IDS)].set_index('product_id')

    # Keep input order
    for pid in PRODUCT_IDS:
        if pid in lookup.index:
            row = lookup.loc[pid]
            desc = build_product_string(row)
            print(f"Product {pid}: {desc} (dept={row['department']}, mfg={row['manufacturer_id']})")
        else:
            print(f"Product {pid}: not found in products table")

if __name__ == "__main__":
    main()


