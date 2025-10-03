import os
import pandas as pd

DATA_DIR = "../completejourney_py/completejourney_py/data"
OUT_DIR = "outputs"

def ensure_out():
    os.makedirs(OUT_DIR, exist_ok=True)

def export_campaigns_summary():
    cd = pd.read_parquet(os.path.join(DATA_DIR, "campaign_descriptions.parquet"))
    cd['start_date'] = pd.to_datetime(cd['start_date'])
    cd['end_date'] = pd.to_datetime(cd['end_date'])
    cd['duration_days'] = (cd['end_date'] - cd['start_date']).dt.days
    type_summary = cd.groupby('campaign_type').agg(
        count=('campaign_id','count'),
        avg_duration_days=('duration_days','mean')
    ).reset_index()
    type_summary.to_csv(os.path.join(OUT_DIR, 'campaigns_summary.csv'), index=False)

def export_department_promo_summary():
    tx = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))[['product_id','department']]
    coupons = pd.read_parquet(os.path.join(DATA_DIR, "coupons.parquet"))
    reds = pd.read_parquet(os.path.join(DATA_DIR, "coupon_redemptions.parquet"))

    # Promo share by department
    tx = tx.copy()
    tx['any_discount'] = (tx['retail_disc'] + tx['coupon_disc'] + tx['coupon_match_disc']) > 0
    txp = tx.merge(products, on='product_id', how='left')
    dept = txp.groupby('department').agg(
        tx=('product_id','count'),
        promo_tx=('any_discount','sum'),
        sales=('sales_value','sum')
    ).reset_index()
    dept['promo_share'] = (dept['promo_tx'] / dept['tx']).fillna(0)

    # Coupon redemptions per department
    red_prod = reds.merge(coupons[['coupon_upc','campaign_id','product_id']], on=['coupon_upc','campaign_id'], how='left')
    red_dept = red_prod.merge(products, on='product_id', how='left')
    red_counts = red_dept.groupby('department').size().rename('coupon_redemptions').reset_index()

    out = dept.merge(red_counts, on='department', how='left').fillna({'coupon_redemptions':0})
    out.to_csv(os.path.join(OUT_DIR, 'department_promo_summary.csv'), index=False)

def export_store_coupon_activity():
    tx = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))
    tx_any_coupon = tx[(tx['coupon_disc'] + tx['coupon_match_disc']) > 0]
    store_coupon = tx_any_coupon.groupby('store_id').size().rename('coupon_tx').reset_index()
    store_coupon.sort_values('coupon_tx', ascending=False).to_csv(os.path.join(OUT_DIR, 'store_coupon_activity.csv'), index=False)

def export_manufacturers_summary():
    tx = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))[['product_id','manufacturer_id','brand','department']]
    coupons = pd.read_parquet(os.path.join(DATA_DIR, "coupons.parquet"))
    reds = pd.read_parquet(os.path.join(DATA_DIR, "coupon_redemptions.parquet"))

    tx = tx.merge(products, on='product_id', how='left')
    tx['total_discount'] = tx[['retail_disc','coupon_disc','coupon_match_disc']].sum(axis=1)
    mfg = tx.groupby('manufacturer_id').agg(
        sales=('sales_value','sum'),
        total_discount=('total_discount','sum'),
        top_brand=('brand', lambda s: s.mode().iloc[0] if not s.mode().empty else 'Unknown'),
        top_department=('department', lambda s: s.mode().iloc[0] if not s.mode().empty else 'Unknown')
    ).reset_index()
    mfg['discount_rate'] = (mfg['total_discount'] / mfg['sales']).fillna(0)

    red = reds.merge(coupons[['coupon_upc','campaign_id','product_id']], on=['coupon_upc','campaign_id'], how='left')
    red = red.merge(products[['product_id','manufacturer_id']], on='product_id', how='left')
    red_counts = red.groupby('manufacturer_id').size().rename('coupon_redemptions').reset_index()
    out = mfg.merge(red_counts, on='manufacturer_id', how='left').fillna({'coupon_redemptions':0})
    out.to_csv(os.path.join(OUT_DIR, 'manufacturers_summary.csv'), index=False)

def export_discount_depth_summary():
    tx = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))
    tx['total_discount'] = tx[['retail_disc','coupon_disc','coupon_match_disc']].sum(axis=1)
    tx['discount_depth'] = (tx['total_discount'] / tx['sales_value']).clip(lower=0).fillna(0)
    bins = [0, 0.05, 0.10, 0.20, 0.50, 1.0, float('inf')]
    labels = ['0-5%','5-10%','10-20%','20-50%','50-100%','>100%']
    tx['discount_bucket'] = pd.cut(tx['discount_depth'], bins=bins, labels=labels, include_lowest=True)
    out = tx.groupby('discount_bucket').agg(
        tx_count=('product_id','count'),
        avg_sales=('sales_value','mean')
    ).reset_index()
    out.to_csv(os.path.join(OUT_DIR, 'discount_depth_summary.csv'), index=False)

def export_purchasing_behavior():
    tx = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))
    rows = []
    with_c = tx[tx['coupon_disc'] > 0]
    w_c = with_c['sales_value'].mean()
    woc = tx[tx['coupon_disc'] == 0]['sales_value'].mean()
    rows.append({'metric':'with_coupons','avg_value':w_c})
    rows.append({'metric':'without_coupons','avg_value':woc})
    any_disc = tx.copy()
    any_disc['any_discount'] = (any_disc['retail_disc'] + any_disc['coupon_disc'] + any_disc['coupon_match_disc']) > 0
    rows.append({'metric':'with_promotions','avg_value': any_disc[any_disc['any_discount']]['sales_value'].mean()})
    rows.append({'metric':'without_promotions','avg_value': any_disc[~any_disc['any_discount']]['sales_value'].mean()})
    pd.DataFrame(rows).to_csv(os.path.join(OUT_DIR, 'purchasing_behavior.csv'), index=False)

def main():
    ensure_out()
    export_campaigns_summary()
    export_department_promo_summary()
    export_store_coupon_activity()
    export_manufacturers_summary()
    export_discount_depth_summary()
    export_purchasing_behavior()
    print("Exported dashboard CSVs to outputs/.")

if __name__ == "__main__":
    main()


