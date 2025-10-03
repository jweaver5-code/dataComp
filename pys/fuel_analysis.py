import pandas as pd
import os

DATA_DIR = "../completejourney_py/completejourney_py/data"

def main():
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))[[
        'product_id','department','brand','product_category','product_type'
    ]]
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))[[
        'household_id','store_id','product_id','quantity','sales_value','retail_disc','coupon_disc','coupon_match_disc','week','transaction_timestamp'
    ]]
    coupons = pd.read_parquet(os.path.join(DATA_DIR, "coupons.parquet"))[[
        'coupon_upc','product_id','campaign_id'
    ]]
    coupon_redemptions = pd.read_parquet(os.path.join(DATA_DIR, "coupon_redemptions.parquet"))[[
        'household_id','coupon_upc','campaign_id','redemption_date'
    ]]
    promotions = pd.read_parquet(os.path.join(DATA_DIR, "promotions.parquet"))[[
        'product_id','store_id','display_location','mailer_location','week'
    ]]

    fuel_ids = set(products.loc[products['department'] == 'FUEL', 'product_id'])

    # Transactions subset
    tx = transactions[transactions['product_id'].isin(fuel_ids)].copy()
    tx['any_discount'] = (tx['retail_disc'] + tx['coupon_disc'] + tx['coupon_match_disc']) > 0
    tx['total_discount'] = tx[['retail_disc','coupon_disc','coupon_match_disc']].sum(axis=1)
    tx['discount_depth'] = (tx['total_discount'] / tx['sales_value']).clip(lower=0).fillna(0)

    total_tx = len(tx)
    total_sales = tx['sales_value'].sum()
    promo_share = tx['any_discount'].mean()
    avg_sale = tx['sales_value'].mean()
    uniq_households = tx['household_id'].nunique()
    uniq_stores = tx['store_id'].nunique()

    # Discount depth buckets
    bins = [0,0.05,0.10,0.20,0.50,1.0,float('inf')]
    labels = ['0-5%','5-10%','10-20%','20-50%','50-100%','>100%']
    tx['discount_bucket'] = pd.cut(tx['discount_depth'], bins=bins, labels=labels, include_lowest=True)
    depth = tx.groupby('discount_bucket').agg(tx=('product_id','count'), sales=('sales_value','sum'))

    # Coupons tied to fuel
    red = coupon_redemptions.merge(coupons, on=['coupon_upc','campaign_id'], how='left')
    red_fuel = red[red['product_id'].isin(fuel_ids)].copy()
    fuel_coupon_redemptions = len(red_fuel)
    fuel_coupon_households = red_fuel['household_id'].nunique()

    # Promotions on fuel products
    promos_fuel = promotions[promotions['product_id'].isin(fuel_ids)].copy()
    promo_weeks = promos_fuel['week'].nunique()
    promo_freq_per_product = promos_fuel.groupby('product_id')['week'].nunique().describe()

    # Store-level promo share for fuel
    store_promo = tx.groupby('store_id').agg(tx=('product_id','count'), promo_tx=('any_discount','sum'))
    store_promo['promo_share'] = store_promo['promo_tx']/store_promo['tx']
    top_stores = store_promo.sort_values('promo_share', ascending=False).head(10)

    # Weekly trend
    weekly = tx.groupby('week').agg(sales=('sales_value','sum'), tx=('product_id','count'), promo_tx=('any_discount','sum'))
    weekly['promo_share'] = weekly['promo_tx']/weekly['tx']

    # Print summary
    print("FUEL ANALYSIS SUMMARY")
    print("="*60)
    print(f"Transactions: {total_tx:,}; Sales: ${total_sales:,.0f}; Avg sale/line: ${avg_sale:.2f}")
    print(f"Unique households: {uniq_households:,}; Unique stores: {uniq_stores:,}")
    print(f"Promo share (lines on discount): {promo_share:.2%}")
    print("\nDiscount depth distribution (by lines):")
    for b, r in depth.sort_index().iterrows():
        print(f"  {b}: {int(r['tx']):,} lines (${r['sales']:,.0f} sales)")
    print("\nCoupons tied to Fuel:")
    print(f"  Redemptions: {fuel_coupon_redemptions:,}; Redeeming households: {fuel_coupon_households:,}")
    print("\nPromotions on Fuel:")
    print(f"  Distinct promo weeks: {promo_weeks}")
    print("  Promo weeks per product (describe):")
    print(promo_freq_per_product.to_string())
    print("\nTop stores by Fuel promo share (lines on discount):")
    for sid, r in top_stores.iterrows():
        print(f"  Store {sid}: promo_share {r['promo_share']:.2%} ({int(r['promo_tx'])}/{int(r['tx'])})")
    print("\nWeekly Fuel promo share (first 8 weeks shown):")
    print(weekly[['tx','sales','promo_share']].head(8).to_string())

if __name__ == "__main__":
    main()


