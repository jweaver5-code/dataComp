import pandas as pd
import os

DATA_DIR = "../completejourney_py/completejourney_py/data"

def main():
    # Load datasets
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))[[
        'household_id', 'store_id', 'product_id', 'sales_value', 'retail_disc', 'coupon_disc', 'coupon_match_disc'
    ]]
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))[[
        'product_id', 'department', 'product_category'
    ]]
    coupons = pd.read_parquet(os.path.join(DATA_DIR, "coupons.parquet"))[[
        'coupon_upc', 'product_id', 'campaign_id'
    ]]
    coupon_redemptions = pd.read_parquet(os.path.join(DATA_DIR, "coupon_redemptions.parquet"))[[
        'household_id', 'coupon_upc', 'campaign_id', 'redemption_date'
    ]]

    # Build coupon -> product mapping for redemptions
    red = coupon_redemptions.merge(coupons, on=['coupon_upc', 'campaign_id'], how='left')
    red = red.merge(products, on='product_id', how='left')

    # Coupon redemption by category (department)
    dept_red = red.groupby('department').size().rename('redemptions').reset_index()
    dept_red = dept_red.sort_values('redemptions', ascending=False)

    print("Top 10 departments by coupon redemptions:")
    for _, r in dept_red.head(10).iterrows():
        print(f"  {r['department']}: {int(r['redemptions'])} redemptions")

    # Store-level coupon activity (proxy): coupon-related transactions by store
    # Since redemptions lack store_id, use transactions with any coupon discount as store-level proxy
    tx_any_coupon = transactions[(transactions['coupon_disc'] + transactions['coupon_match_disc']) > 0]
    store_coupon_tx = tx_any_coupon.groupby('store_id').size().rename('coupon_tx').sort_values(ascending=False)

    print("\nTop 10 stores by coupon-related transactions:")
    for sid, cnt in store_coupon_tx.head(10).items():
        print(f"  Store {sid}: coupon_tx {int(cnt)}")

    # Promotion engagement by category/store
    tx = transactions.copy()
    tx['any_discount'] = (tx['retail_disc'] + tx['coupon_disc'] + tx['coupon_match_disc']) > 0
    tx_prod = tx.merge(products, on='product_id', how='left')

    dept_promo = tx_prod.groupby('department').agg(
        tx=('product_id', 'count'),
        promo_tx=('any_discount', 'sum')
    )
    dept_promo['promo_share'] = dept_promo['promo_tx'] / dept_promo['tx']
    dept_promo = dept_promo.sort_values('promo_share', ascending=False)

    print("\nDepartments with highest promotion engagement (share of transactions on promo):")
    for d, r in dept_promo.head(10).iterrows():
        print(f"  {d}: {r['promo_share']:.2%} ({int(r['promo_tx'])}/{int(r['tx'])})")

    store_promo = tx.groupby('store_id').agg(
        tx=('product_id', 'count'),
        promo_tx=('any_discount', 'sum')
    )
    store_promo['promo_share'] = store_promo['promo_tx'] / store_promo['tx']
    store_promo = store_promo.sort_values('promo_share', ascending=False)

    print("\nTop 10 stores by promotion engagement (share of transactions on promo):")
    for sid, r in store_promo.head(10).iterrows():
        print(f"  Store {sid}: {r['promo_share']:.2%} ({int(r['promo_tx'])}/{int(r['tx'])})")

if __name__ == "__main__":
    main()


