import pandas as pd
import os

DATA_DIR = "../completejourney_py/completejourney_py/data"

def main():
    # Load data
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))[
        ['household_id', 'store_id', 'product_id', 'sales_value', 'retail_disc', 'coupon_disc', 'coupon_match_disc']
    ]
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))[[
        'product_id', 'department']]

    # Any discount flag
    transactions['any_discount'] = (transactions['retail_disc'] + transactions['coupon_disc'] + transactions['coupon_match_disc']) > 0

    # Overall promotion-engaged households (from transactions only)
    engaged_households = transactions.groupby('household_id')['any_discount'].any().sum()
    total_households = transactions['household_id'].nunique()
    overall_pct = engaged_households / total_households * 100 if total_households else 0
    print(f"Overall promotion-engaged households: {engaged_households} of {total_households} ({overall_pct:.1f}%)")

    # By store: number and % of roster households that engaged via that store
    hh_store = transactions[['household_id', 'store_id', 'any_discount']].drop_duplicates(['household_id', 'store_id'])
    hh_store_engaged = hh_store.groupby('store_id')['any_discount'].sum().rename('engaged_households')
    # Denominator: roster size is fixed (801), but optionally estimate store reach using any activity from roster at that store
    hh_store_any = transactions[['household_id', 'store_id']].drop_duplicates().groupby('store_id').size().rename('active_households')
    store_df = pd.concat([hh_store_engaged, hh_store_any], axis=1).fillna(0)
    store_df['engagement_rate'] = (store_df['engaged_households'] / store_df['active_households']).replace([pd.NA, pd.NaT, float('inf')], 0) * 100
    store_df = store_df.sort_values('engagement_rate')

    print("\nBottom 10 stores by promotion engagement rate (among active roster households):")
    for sid, row in store_df.head(10).iterrows():
        print(f"  Store {sid}: {int(row['engaged_households'])}/{int(row['active_households'])} engaged ({row['engagement_rate']:.1f}%)")

    print("\nTop 10 stores by promotion engagement rate (among active roster households):")
    for sid, row in store_df.tail(10).iterrows():
        print(f"  Store {sid}: {int(row['engaged_households'])}/{int(row['active_households'])} engaged ({row['engagement_rate']:.1f}%)")

    # Category/department breakdown: share of transactions with any discount by department
    tx_prod = transactions.merge(products, on='product_id', how='left')
    dept = tx_prod.groupby('department').agg(
        transactions=('product_id', 'count'),
        promo_tx=('any_discount', 'sum')
    )
    dept['promo_share'] = dept['promo_tx'] / dept['transactions'] * 100
    dept = dept.sort_values('promo_share', ascending=False)

    print("\nDepartments with highest promo transaction share:")
    for d, r in dept.head(10).iterrows():
        print(f"  {d}: {r['promo_share']:.1f}% of transactions on promotion ({int(r['promo_tx'])}/{int(r['transactions'])})")

if __name__ == "__main__":
    main()


