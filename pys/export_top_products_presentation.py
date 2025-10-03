import pandas as pd
import os

IN_PATH = os.path.join("outputs", "products_stats_by_dept.csv")
OUT_DIR = "outputs"

KEY_DEPARTMENTS = [
    "GROCERY", "DRUG GM", "MEAT", "MEAT-PCKGD", "PRODUCE"
]

def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    df = pd.read_csv(IN_PATH)

    # Ensure expected columns exist
    required_cols = {
        'department','product_id','product_string','brand','product_category','product_type',
        'sales_value','transactions','promo_share','coupon_redemptions'
    }
    missing = required_cols - set(df.columns)
    if missing:
        raise SystemExit(f"Missing required columns in input: {missing}")

    # Light volume thresholding for quality
    df_filt = df.copy()
    df_filt = df_filt[(df_filt['transactions'] >= 50) & (df_filt['sales_value'] >= 200)]

    for dept in KEY_DEPARTMENTS:
        sub = df_filt[df_filt['department'] == dept].copy()
        if sub.empty:
            continue

        # Top 50 by coupon redemptions (tie-break by sales)
        top_coupon = sub.sort_values(['coupon_redemptions','sales_value'], ascending=[False, False]).head(50)
        coupon_path = os.path.join(OUT_DIR, f"top50_{dept.replace(' ','_').lower()}_by_coupon.csv")
        top_coupon.to_csv(coupon_path, index=False)

        # Top 50 by promo share with sales weighting (to avoid tiny denominators)
        sub2 = sub[sub['sales_value'] >= 1000].copy()
        top_promo = sub2.sort_values(['promo_share','sales_value'], ascending=[False, False]).head(50)
        promo_path = os.path.join(OUT_DIR, f"top50_{dept.replace(' ','_').lower()}_by_promo_share.csv")
        top_promo.to_csv(promo_path, index=False)

        print(f"Wrote: {coupon_path}")
        print(f"Wrote: {promo_path}")

if __name__ == "__main__":
    main()


