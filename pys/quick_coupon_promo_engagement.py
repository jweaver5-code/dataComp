import pandas as pd
import os

DATA_DIR = "../completejourney_py/completejourney_py/data"

def main():
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))
    coupon_redemptions = pd.read_parquet(os.path.join(DATA_DIR, "coupon_redemptions.parquet"))

    total_households = transactions['household_id'].nunique()

    # Households engaging with coupons (redeemed at least once)
    coupon_households = coupon_redemptions['household_id'].nunique()
    coupon_engagement = coupon_households / total_households * 100

    # Households engaging with promotions (received some discount at POS)
    discounts = transactions[['household_id', 'retail_disc', 'coupon_disc', 'coupon_match_disc']].copy()
    discounts['total_disc'] = discounts[['retail_disc', 'coupon_disc', 'coupon_match_disc']].sum(axis=1)
    promo_households = discounts.groupby('household_id')['total_disc'].sum()
    promo_households = (promo_households > 0).sum()
    promo_engagement = promo_households / total_households * 100

    print(f"Total households: {total_households}")
    print(f"Households with coupon redemptions: {coupon_households} ({coupon_engagement:.1f}%)")
    print(f"Households receiving any promotion discount: {promo_households} ({promo_engagement:.1f}%)")

    # Purchasing behavior with vs without coupons
    with_coupon = transactions[transactions['coupon_disc'] > 0]
    without_coupon = transactions[transactions['coupon_disc'] == 0]

    print("\nPurchasing with vs without coupons:")
    print(f"  Transactions with coupons: {len(with_coupon):,}; avg sales_value ${with_coupon['sales_value'].mean():.2f}; avg quantity {with_coupon['quantity'].mean():.2f}")
    print(f"  Transactions without coupons: {len(without_coupon):,}; avg sales_value ${without_coupon['sales_value'].mean():.2f}; avg quantity {without_coupon['quantity'].mean():.2f}")

    # Purchasing with vs without any promotion (any discount)
    transactions = transactions.copy()
    transactions['any_discount'] = (transactions['retail_disc'] + transactions['coupon_disc'] + transactions['coupon_match_disc']) > 0
    with_promo = transactions[transactions['any_discount']]
    without_promo = transactions[~transactions['any_discount']]

    print("\nPurchasing with vs without any promotions:")
    print(f"  Transactions with promotions: {len(with_promo):,}; avg sales_value ${with_promo['sales_value'].mean():.2f}; avg quantity {with_promo['quantity'].mean():.2f}")
    print(f"  Transactions without promotions: {len(without_promo):,}; avg sales_value ${without_promo['sales_value'].mean():.2f}; avg quantity {without_promo['quantity'].mean():.2f}")

if __name__ == "__main__":
    main()


