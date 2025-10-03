import pandas as pd
import os

DATA_DIR = "../completejourney_py/completejourney_py/data"

def main():
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))[[
        'product_id', 'household_id', 'sales_value', 'quantity', 'retail_disc', 'coupon_disc', 'coupon_match_disc'
    ]]
    promotions = pd.read_parquet(os.path.join(DATA_DIR, "promotions.parquet"))[[
        'product_id', 'week'
    ]]

    tx = transactions.copy()
    tx['total_discount'] = tx[['retail_disc','coupon_disc','coupon_match_disc']].sum(axis=1)
    tx['discount_depth'] = (tx['total_discount'] / tx['sales_value']).clip(lower=0).fillna(0)
    # bucket discount depth
    bins = [0, 0.05, 0.10, 0.20, 0.50, 1.0, float('inf')]
    labels = ['0-5%','5-10%','10-20%','20-50%','50-100%','>100%']
    tx['discount_bucket'] = pd.cut(tx['discount_depth'], bins=bins, labels=labels, include_lowest=True, right=True)

    depth_summary = tx.groupby('discount_bucket').agg(
        tx_count=('product_id','count'),
        units=('quantity','sum'),
        sales=('sales_value','sum')
    )
    depth_summary['avg_sales_per_tx'] = depth_summary['sales'] / depth_summary['tx_count']

    print("Sales and units by discount depth bucket:")
    for b, r in depth_summary.sort_index().iterrows():
        print(f"  {b}: tx {int(r['tx_count'])}, units {int(r['units'])}, avg_sale ${r['avg_sales_per_tx']:.2f}")

    # Promotion frequency per product
    promo_freq = promotions.groupby('product_id').agg(promo_weeks=('week','nunique')).reset_index()
    # Merge to product-level behavior
    prod_behavior = tx.groupby('product_id').agg(
        sales=('sales_value','sum'),
        tx_count=('product_id','count'),
        promo_tx=('total_discount', lambda s: (s > 0).sum())
    ).reset_index()
    prod_behavior = prod_behavior.merge(promo_freq, on='product_id', how='left').fillna({'promo_weeks':0})
    prod_behavior['promo_share'] = prod_behavior['promo_tx'] / prod_behavior['tx_count']

    # Bucket frequency
    freq_bins = [0, 4, 8, 13, 26, 52, float('inf')]
    freq_labels = ['1-4w','5-8w','9-13w','14-26w','27-52w','>52w']
    prod_behavior['freq_bucket'] = pd.cut(prod_behavior['promo_weeks'], bins=freq_bins, labels=freq_labels, include_lowest=True)

    freq_summary = prod_behavior.groupby('freq_bucket').agg(
        products=('product_id','count'),
        sales=('sales','sum'),
        avg_promo_share=('promo_share','mean')
    ).sort_values('sales', ascending=False)

    print("\nPromotion frequency vs response:")
    for b, r in freq_summary.iterrows():
        print(f"  {b}: products {int(r['products'])}, sales ${r['sales']:,.0f}, avg promo share {r['avg_promo_share']:.2%}")

if __name__ == "__main__":
    main()


