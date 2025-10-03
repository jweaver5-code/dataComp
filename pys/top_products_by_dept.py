import pandas as pd
import os

DATA_DIR = "../completejourney_py/completejourney_py/data"

KEY_DEPARTMENTS = [
    "GROCERY", "DRUG GM", "MEAT", "MEAT-PCKGD", "PRODUCE"
]

def main():
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))[[
        'product_id', 'sales_value', 'quantity', 'retail_disc', 'coupon_disc', 'coupon_match_disc'
    ]]
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))[[
        'product_id', 'manufacturer_id', 'department', 'brand', 'product_category', 'product_type'
    ]]
    coupons = pd.read_parquet(os.path.join(DATA_DIR, "coupons.parquet"))[[
        'coupon_upc', 'product_id', 'campaign_id'
    ]]
    coupon_redemptions = pd.read_parquet(os.path.join(DATA_DIR, "coupon_redemptions.parquet"))[[
        'coupon_upc', 'campaign_id'
    ]]

    # Map redemptions to product
    red = coupon_redemptions.merge(coupons, on=['coupon_upc','campaign_id'], how='left')
    red_counts = red.groupby('product_id').size().rename('coupon_redemptions')

    tx = transactions.copy()
    tx['any_discount'] = (tx['retail_disc'] + tx['coupon_disc'] + tx['coupon_match_disc']) > 0
    tx_prod = tx.merge(products, on='product_id', how='left')

    # Aggregate per product
    prod_agg = tx_prod.groupby('product_id').agg(
        sales_value=('sales_value','sum'),
        transactions=('product_id','count'),
        promo_tx=('any_discount','sum'),
        department=('department','first'),
        brand=('brand','first'),
        product_category=('product_category','first'),
        product_type=('product_type','first')
    )
    prod_agg['promo_share'] = prod_agg['promo_tx'] / prod_agg['transactions']
    prod_agg = prod_agg.join(red_counts, how='left').fillna({'coupon_redemptions':0})

    # Focused departments only + meaningful volume
    focus = prod_agg[(prod_agg['department'].isin(KEY_DEPARTMENTS)) & (prod_agg['transactions'] >= 50)]

    def print_top_for_dept(dept):
        sub = focus[focus['department'] == dept]
        print(f"\n=== {dept} ===")
        # Top by coupon redemptions
        top_cpn = sub.sort_values(['coupon_redemptions','sales_value'], ascending=False).head(10)
        print("Top products by coupon redemptions:")
        for pid, r in top_cpn.iterrows():
            name = f"{r['brand']} | {r['product_category']} | {r['product_type']}"
            print(f"  Product {pid}: {int(r['coupon_redemptions'])} redemptions, ${r['sales_value']:,.0f} sales")
        # Top by promotion share (with sales weighting)
        sub2 = sub[sub['sales_value'] > 1000]
        top_promo = sub2.sort_values(['promo_share','sales_value'], ascending=False).head(10)
        print("Top products by promo engagement (share, sales):")
        for pid, r in top_promo.iterrows():
            print(f"  Product {pid}: promo_share {r['promo_share']:.0%}, ${r['sales_value']:,.0f} sales")

    for d in KEY_DEPARTMENTS:
        print_top_for_dept(d)

if __name__ == "__main__":
    main()


