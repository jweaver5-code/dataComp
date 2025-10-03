import pandas as pd
import os

DATA_DIR = "../completejourney_py/completejourney_py/data"

def main():
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))[[
        'product_id', 'sales_value', 'quantity', 'retail_disc', 'coupon_disc', 'coupon_match_disc'
    ]]
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))[[
        'product_id', 'department', 'brand', 'product_category', 'product_type'
    ]]

    tx = transactions.copy()
    tx['any_discount'] = (tx['retail_disc'] + tx['coupon_disc'] + tx['coupon_match_disc']) > 0
    tx['any_coupon'] = tx['coupon_disc'] + tx['coupon_match_disc'] > 0

    tx_prod = tx.merge(products, on='product_id', how='left')

    # Department/category responsiveness: share of transactions with promo/coupon and lift in avg sales_value
    def summarize(group):
        total_tx = len(group)
        promo_tx = group['any_discount'].sum()
        coupon_tx = group['any_coupon'].sum()
        avg_val_all = group['sales_value'].mean()
        avg_val_promo = group.loc[group['any_discount'], 'sales_value'].mean()
        avg_val_nopromo = group.loc[~group['any_discount'], 'sales_value'].mean()
        avg_val_coupon = group.loc[group['any_coupon'], 'sales_value'].mean()
        avg_val_nocoupon = group.loc[~group['any_coupon'], 'sales_value'].mean()
        return pd.Series({
            'transactions': total_tx,
            'promo_share': promo_tx / total_tx if total_tx else 0,
            'coupon_share': coupon_tx / total_tx if total_tx else 0,
            'avg_sales_all': avg_val_all,
            'avg_sales_promo': avg_val_promo,
            'avg_sales_no_promo': avg_val_nopromo,
            'avg_sales_coupon': avg_val_coupon,
            'avg_sales_no_coupon': avg_val_nocoupon,
            'promo_lift_abs': (avg_val_promo - avg_val_nopromo) if pd.notna(avg_val_promo) and pd.notna(avg_val_nopromo) else 0,
            'coupon_lift_abs': (avg_val_coupon - avg_val_nocoupon) if pd.notna(avg_val_coupon) and pd.notna(avg_val_nocoupon) else 0
        })

    dept_summary = tx_prod.groupby('department').apply(summarize).reset_index()
    cat_summary = tx_prod.groupby('product_category').apply(summarize).reset_index()

    # Filter to meaningful volume
    dept_summary = dept_summary[dept_summary['transactions'] >= 2000]
    cat_summary = cat_summary[cat_summary['transactions'] >= 1000]

    # Rank by promo responsiveness (lift and share)
    dept_summary['promo_responsiveness_score'] = dept_summary['promo_lift_abs'] * 0.6 + dept_summary['promo_share'] * 0.4
    cat_summary['promo_responsiveness_score'] = cat_summary['promo_lift_abs'] * 0.6 + cat_summary['promo_share'] * 0.4

    print("Top departments by promotion responsiveness:")
    for _, r in dept_summary.sort_values('promo_responsiveness_score', ascending=False).head(10).iterrows():
        print(f"  {r['department']}: promo_share {r['promo_share']:.2%}, lift ${r['promo_lift_abs']:.2f}")

    print("\nTop categories by promotion responsiveness:")
    for _, r in cat_summary.sort_values('promo_responsiveness_score', ascending=False).head(15).iterrows():
        name = r['product_category'] if pd.notna(r['product_category']) else 'Unspecified'
        print(f"  {name}: promo_share {r['promo_share']:.2%}, lift ${r['promo_lift_abs']:.2f}")

    # Coupon-specific responsiveness (optional print)
    dept_coupon = dept_summary.sort_values('coupon_lift_abs', ascending=False).head(10)
    print("\nDepartments with highest coupon lift:")
    for _, r in dept_coupon.iterrows():
        print(f"  {r['department']}: coupon_share {r['coupon_share']:.2%}, lift ${r['coupon_lift_abs']:.2f}")

if __name__ == "__main__":
    main()


