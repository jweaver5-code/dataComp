import pandas as pd
import os

DATA_DIR = "../completejourney_py/completejourney_py/data"
OUT_DIR = "outputs"

KEY_DEPARTMENTS = [
    "GROCERY", "DRUG GM", "MEAT", "MEAT-PCKGD", "PRODUCE"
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
    os.makedirs(OUT_DIR, exist_ok=True)

    # Load data
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))[[
        'product_id', 'sales_value', 'quantity', 'retail_disc', 'coupon_disc', 'coupon_match_disc'
    ]]
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))[[
        'product_id', 'manufacturer_id', 'department', 'brand', 'product_category', 'product_type', 'package_size'
    ]]
    coupons = pd.read_parquet(os.path.join(DATA_DIR, "coupons.parquet"))[[
        'coupon_upc', 'product_id', 'campaign_id'
    ]]
    coupon_redemptions = pd.read_parquet(os.path.join(DATA_DIR, "coupon_redemptions.parquet"))[[
        'coupon_upc', 'campaign_id'
    ]]

    # Coupon redemptions per product
    red = coupon_redemptions.merge(coupons, on=['coupon_upc','campaign_id'], how='left')
    red_counts = red.groupby('product_id').size().rename('coupon_redemptions')

    # Transaction-level metrics
    tx = transactions.copy()
    tx['any_discount'] = (tx['retail_disc'] + tx['coupon_disc'] + tx['coupon_match_disc']) > 0

    # Aggregate per product
    prod_agg = tx.groupby('product_id').agg(
        sales_value=('sales_value','sum'),
        transactions=('product_id','count'),
        promo_tx=('any_discount','sum'),
        avg_sales_per_tx=('sales_value','mean')
    )
    prod_agg['promo_share'] = (prod_agg['promo_tx'] / prod_agg['transactions']).fillna(0)
    prod_agg = prod_agg.join(red_counts, how='left').fillna({'coupon_redemptions':0})

    # Join product metadata
    prod_full = prod_agg.merge(products, on='product_id', how='left')
    prod_full['product_string'] = prod_full.apply(build_product_string, axis=1)

    # Focus departments and meaningful volume filter
    focus = prod_full[(prod_full['department'].isin(KEY_DEPARTMENTS)) & (prod_full['transactions'] >= 50)].copy()

    # Select and sort columns
    cols = [
        'product_id', 'product_string', 'department', 'brand', 'product_category', 'product_type', 'package_size',
        'manufacturer_id', 'sales_value', 'transactions', 'promo_tx', 'promo_share', 'avg_sales_per_tx', 'coupon_redemptions'
    ]
    focus = focus[cols].sort_values(['department','coupon_redemptions','sales_value'], ascending=[True, False, False])

    # Write overall and per-department CSVs
    overall_path = os.path.join(OUT_DIR, 'products_stats_by_dept.csv')
    focus.to_csv(overall_path, index=False)

    for dept in KEY_DEPARTMENTS:
        sub = focus[focus['department'] == dept]
        if not sub.empty:
            sub.to_csv(os.path.join(OUT_DIR, f'products_stats_{dept.replace(" ", "_").lower()}.csv'), index=False)

    print(f"Wrote: {overall_path}")
    print(f"Rows: {len(focus)} across departments: {', '.join(sorted(set(focus['department'].dropna().astype(str))))}")

if __name__ == "__main__":
    main()


