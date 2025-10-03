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

    # Minimal quality filters
    df = df[(df['transactions'] >= 50) & (df['sales_value'] >= 200)]

    summary_rows = []
    for dept in KEY_DEPARTMENTS:
        sub = df[df['department'] == dept].copy()
        if sub.empty:
            continue
        # Top 10 by coupon redemptions (tie-break sales)
        top_coupon = sub.sort_values(['coupon_redemptions','sales_value'], ascending=[False, False]).head(10)
        top_coupon['rank_type'] = 'coupon_redemptions'
        # Top 10 by promo share (sales-weighted) to avoid tiny denominators
        sub2 = sub[sub['sales_value'] >= 1000].copy()
        top_promo = sub2.sort_values(['promo_share','sales_value'], ascending=[False, False]).head(10)
        top_promo['rank_type'] = 'promo_share'
        combined = pd.concat([top_coupon, top_promo], axis=0)
        combined['department'] = dept
        summary_rows.append(combined)

    if not summary_rows:
        print("No data available after filtering.")
        return

    summary = pd.concat(summary_rows, axis=0)

    cols = [
        'department','rank_type','product_id','product_string','brand','product_category','product_type',
        'sales_value','transactions','promo_share','coupon_redemptions'
    ]
    summary = summary[cols]

    out_path = os.path.join(OUT_DIR, 'top10_summary_per_department.csv')
    summary.to_csv(out_path, index=False)
    print(f"Wrote: {out_path}")

if __name__ == "__main__":
    main()


