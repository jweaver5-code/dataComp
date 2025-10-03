import pandas as pd
import os

DATA_DIR = "../completejourney_py/completejourney_py/data"

def main():
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))[[
        'product_id', 'sales_value', 'retail_disc', 'coupon_disc', 'coupon_match_disc'
    ]]
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))[[
        'product_id', 'manufacturer_id', 'brand', 'department'
    ]]
    coupons = pd.read_parquet(os.path.join(DATA_DIR, "coupons.parquet"))[[
        'coupon_upc', 'product_id', 'campaign_id'
    ]]
    coupon_redemptions = pd.read_parquet(os.path.join(DATA_DIR, "coupon_redemptions.parquet"))[[
        'coupon_upc', 'campaign_id'
    ]]

    # Merge transactions with product/manufacturer
    tx_prod = transactions.merge(products, on='product_id', how='left')
    tx_prod['total_discount'] = tx_prod['retail_disc'] + tx_prod['coupon_disc'] + tx_prod['coupon_match_disc']

    mfg_perf = tx_prod.groupby('manufacturer_id').agg(
        sales_value=('sales_value', 'sum'),
        total_discount=('total_discount', 'sum'),
        products=('product_id', 'nunique'),
        top_brand=('brand', lambda x: x.mode().iloc[0] if not x.mode().empty else 'Unknown'),
        top_department=('department', lambda x: x.mode().iloc[0] if not x.mode().empty else 'Unknown')
    )
    mfg_perf['discount_rate'] = (mfg_perf['total_discount'] / mfg_perf['sales_value']).fillna(0)

    # Coupon redemptions mapped to manufacturer
    red = coupon_redemptions.merge(coupons, on=['coupon_upc','campaign_id'], how='left')
    red = red.merge(products[['product_id','manufacturer_id']], on='product_id', how='left')
    mfg_red = red.groupby('manufacturer_id').size().rename('coupon_redemptions')
    mfg_perf = mfg_perf.join(mfg_red, how='left').fillna({'coupon_redemptions': 0})

    # Significant manufacturers threshold
    sig = mfg_perf[mfg_perf['sales_value'] >= 50000].copy()

    print("Top manufacturers by sales (with discount rate and coupon redemptions):")
    for mid, r in sig.sort_values('sales_value', ascending=False).head(10).iterrows():
        print(f"  Mfg {mid} ({r['top_brand']} in {r['top_department']}): ${r['sales_value']:,.0f} sales, "
              f"discount_rate {r['discount_rate']:.1%}, coupon_redemptions {int(r['coupon_redemptions'])}")

    print("\nManufacturers with highest coupon redemptions:")
    for mid, r in sig.sort_values('coupon_redemptions', ascending=False).head(10).iterrows():
        print(f"  Mfg {mid} ({r['top_brand']}): {int(r['coupon_redemptions'])} redemptions, ${r['sales_value']:,.0f} sales")

    print("\nManufacturers with highest discount rate (filter sales >= $50k):")
    for mid, r in sig.sort_values('discount_rate', ascending=False).head(10).iterrows():
        print(f"  Mfg {mid} ({r['top_brand']}): discount_rate {r['discount_rate']:.1%}, ${r['sales_value']:,.0f} sales")

if __name__ == "__main__":
    main()


