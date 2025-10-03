import pandas as pd
import os

DATA_DIR = "../completejourney_py/completejourney_py/data"

def main():
    # Load all required data
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))
    coupons = pd.read_parquet(os.path.join(DATA_DIR, "coupons.parquet"))
    coupon_redemptions = pd.read_parquet(os.path.join(DATA_DIR, "coupon_redemptions.parquet"))
    campaigns = pd.read_parquet(os.path.join(DATA_DIR, "campaigns.parquet"))
    campaign_descriptions = pd.read_parquet(os.path.join(DATA_DIR, "campaign_descriptions.parquet"))
    promotions = pd.read_parquet(os.path.join(DATA_DIR, "promotions.parquet"))
    
    print("🔍 DETAILED PROFIT & MANUFACTURER ANALYSIS")
    print("=" * 80)
    
    # 1. MANUFACTURER BREAKDOWN BY COUPON USAGE AND RESPONSE
    print("\n1. MANUFACTURER BREAKDOWN BY COUPON USAGE AND RESPONSE")
    print("-" * 60)
    
    # Merge transactions with products and manufacturer info
    tx_prod = transactions.merge(products[['product_id', 'manufacturer_id', 'brand', 'department', 'product_category', 'product_type']], on='product_id', how='left')
    
    # Calculate manufacturer metrics
    mfg_metrics = tx_prod.groupby('manufacturer_id').agg({
        'sales_value': 'sum',
        'retail_disc': 'sum',
        'coupon_disc': 'sum',
        'coupon_match_disc': 'sum',
        'product_id': 'nunique',
        'brand': lambda x: x.mode().iloc[0] if not x.mode().empty else 'Unknown',
        'department': lambda x: x.mode().iloc[0] if not x.mode().empty else 'Unknown'
    }).rename(columns={'product_id': 'unique_products'})
    
    mfg_metrics['total_discount'] = mfg_metrics['retail_disc'] + mfg_metrics['coupon_disc'] + mfg_metrics['coupon_match_disc']
    mfg_metrics['discount_rate'] = (mfg_metrics['total_discount'] / mfg_metrics['sales_value']).fillna(0)
    mfg_metrics['coupon_usage_rate'] = (mfg_metrics['coupon_disc'] / mfg_metrics['sales_value']).fillna(0)
    
    # Get coupon redemptions by manufacturer
    red_coupons = coupon_redemptions.merge(coupons[['coupon_upc', 'campaign_id', 'product_id']], on=['coupon_upc', 'campaign_id'], how='left')
    red_mfg = red_coupons.merge(products[['product_id', 'manufacturer_id']], on='product_id', how='left')
    mfg_redemptions = red_mfg.groupby('manufacturer_id').size().rename('coupon_redemptions')
    
    mfg_analysis = mfg_metrics.join(mfg_redemptions, how='left').fillna({'coupon_redemptions': 0})
    mfg_analysis['redemption_rate'] = (mfg_analysis['coupon_redemptions'] / mfg_analysis['unique_products']).fillna(0)
    
    # Filter significant manufacturers (sales > $10k)
    significant_mfg = mfg_analysis[mfg_analysis['sales_value'] > 10000].copy()
    
    print("Top 10 Manufacturers by Sales with Coupon Performance:")
    top_mfg = significant_mfg.nlargest(10, 'sales_value')
    for mfg_id, row in top_mfg.iterrows():
        print(f"  Mfg {mfg_id} ({row['brand']} - {row['department']}):")
        print(f"    Sales: ${row['sales_value']:,.0f} | Discount Rate: {row['discount_rate']:.1%}")
        print(f"    Coupon Usage: {row['coupon_usage_rate']:.1%} | Redemptions: {int(row['coupon_redemptions'])}")
        print(f"    Products: {int(row['unique_products'])} | Redemption Rate: {row['redemption_rate']:.2f}")
        print()
    
    # 2. SALES BREAKDOWN BY PRODUCT WITH PROMOTION/COUPON FLAGS
    print("\n2. SALES BREAKDOWN BY PRODUCT WITH PROMOTION/COUPON FLAGS")
    print("-" * 60)
    
    # Product-level analysis
    product_analysis = tx_prod.groupby('product_id').agg({
        'sales_value': 'sum',
        'quantity': 'sum',
        'retail_disc': 'sum',
        'coupon_disc': 'sum',
        'coupon_match_disc': 'sum',
        'manufacturer_id': 'first',
        'brand': 'first',
        'department': 'first',
        'product_category': 'first',
        'product_type': 'first'
    })
    
    product_analysis['total_discount'] = product_analysis['retail_disc'] + product_analysis['coupon_disc'] + product_analysis['coupon_match_disc']
    product_analysis['any_promotion'] = product_analysis['retail_disc'] > 0
    product_analysis['any_coupon'] = (product_analysis['coupon_disc'] + product_analysis['coupon_match_disc']) > 0
    product_analysis['promo_share'] = (product_analysis['retail_disc'] / product_analysis['sales_value']).fillna(0)
    product_analysis['coupon_share'] = ((product_analysis['coupon_disc'] + product_analysis['coupon_match_disc']) / product_analysis['sales_value']).fillna(0)
    
    # Filter significant products (sales > $1k)
    significant_products = product_analysis[product_analysis['sales_value'] > 1000].copy()
    
    print("Top 15 Products by Sales with Promotion/Coupon Breakdown:")
    top_products = significant_products.nlargest(15, 'sales_value')
    for prod_id, row in top_products.iterrows():
        promo_flag = "✓" if row['any_promotion'] else "✗"
        coupon_flag = "✓" if row['any_coupon'] else "✗"
        print(f"  Product {prod_id} ({row['brand']} - {row['product_category']}):")
        print(f"    Sales: ${row['sales_value']:,.0f} | Qty: {row['quantity']:,.0f}")
        print(f"    Promotion: {promo_flag} ({row['promo_share']:.1%}) | Coupon: {coupon_flag} ({row['coupon_share']:.1%})")
        print(f"    Total Discount: ${row['total_discount']:,.2f}")
        print()
    
    # 3. TOP 10 MOST PROFITABLE PRODUCTS WITH SPECIFIC COUPON/PROMOTION DETAILS
    print("\n3. TOP 10 MOST PROFITABLE PRODUCTS WITH COUPON/PROMOTION DETAILS")
    print("-" * 60)
    
    # Calculate profit (simplified: sales - discounts)
    significant_products['profit'] = significant_products['sales_value'] - significant_products['total_discount']
    top_profitable = significant_products.nlargest(10, 'profit')
    
    # Get specific coupon details for these products
    top_product_ids = top_profitable.index.tolist()
    product_coupons = coupons[coupons['product_id'].isin(top_product_ids)]
    product_coupons = product_coupons.merge(campaign_descriptions[['campaign_id', 'campaign_type', 'start_date', 'end_date']], on='campaign_id', how='left')
    
    # Get specific promotion details
    product_promotions = promotions[promotions['product_id'].isin(top_product_ids)]
    
    for i, (prod_id, row) in enumerate(top_profitable.iterrows(), 1):
        print(f"{i}. Product {prod_id} ({row['brand']} - {row['product_category']})")
        print(f"   Sales: ${row['sales_value']:,.0f} | Profit: ${row['profit']:,.0f} | Margin: {(row['profit']/row['sales_value']*100):.1f}%")
        
        # Coupon details
        prod_coupons = product_coupons[product_coupons['product_id'] == prod_id]
        if not prod_coupons.empty:
            print(f"   Coupons Used:")
            for _, coupon in prod_coupons.iterrows():
                print(f"     - Campaign {coupon['campaign_id']} ({coupon['campaign_type']}): {coupon['start_date']} to {coupon['end_date']}")
        else:
            print(f"   Coupons Used: None")
        
        # Promotion details
        prod_promos = product_promotions[product_promotions['product_id'] == prod_id]
        if not prod_promos.empty:
            promo_weeks = sorted(prod_promos['week'].unique())
            print(f"   Promotions: Weeks {min(promo_weeks)}-{max(promo_weeks)} ({len(promo_weeks)} weeks)")
            display_locs = prod_promos['display_location'].value_counts()
            mailer_locs = prod_promos['mailer_location'].value_counts()
            if not display_locs.empty:
                print(f"     Display locations: {dict(display_locs.head(3))}")
            if not mailer_locs.empty:
                print(f"     Mailer locations: {dict(mailer_locs.head(3))}")
        else:
            print(f"   Promotions: None")
        
        print()
    
    # 4. MANUFACTURER COUPON EFFECTIVENESS RANKING
    print("\n4. MANUFACTURER COUPON EFFECTIVENESS RANKING")
    print("-" * 60)
    
    # Calculate effectiveness metrics
    mfg_analysis = mfg_analysis.copy()
    mfg_analysis['coupon_effectiveness'] = (
        mfg_analysis['coupon_redemptions'] * 0.4 + 
        mfg_analysis['coupon_usage_rate'] * 100 * 0.3 + 
        mfg_analysis['redemption_rate'] * 0.3
    )
    
    # Update significant_mfg with the new column
    significant_mfg = mfg_analysis[mfg_analysis['sales_value'] > 10000].copy()
    
    print("Top 10 Most Coupon-Effective Manufacturers:")
    effective_mfg = significant_mfg.nlargest(10, 'coupon_effectiveness')
    for mfg_id, row in effective_mfg.iterrows():
        print(f"  Mfg {mfg_id} ({row['brand']}):")
        print(f"    Effectiveness Score: {row['coupon_effectiveness']:.2f}")
        print(f"    Redemptions: {int(row['coupon_redemptions'])} | Usage Rate: {row['coupon_usage_rate']:.1%}")
        print(f"    Sales: ${row['sales_value']:,.0f} | Products: {int(row['unique_products'])}")
        print()
    
    # Export detailed results
    print("\n5. EXPORTING DETAILED RESULTS")
    print("-" * 60)
    
    # Export manufacturer analysis
    mfg_export = mfg_analysis.reset_index()
    mfg_export.to_csv('../outputs/detailed_manufacturer_analysis.csv', index=False)
    print("✓ Exported: outputs/detailed_manufacturer_analysis.csv")
    
    # Export product analysis
    product_export = significant_products.reset_index()
    product_export.to_csv('../outputs/detailed_product_analysis.csv', index=False)
    print("✓ Exported: outputs/detailed_product_analysis.csv")
    
    # Export top profitable products
    top_profitable_export = top_profitable.reset_index()
    top_profitable_export.to_csv('../outputs/top_profitable_products.csv', index=False)
    print("✓ Exported: outputs/top_profitable_products.csv")
    
    # Export coupon details for top products
    if not product_coupons.empty:
        product_coupons.to_csv('../outputs/top_products_coupon_details.csv', index=False)
        print("✓ Exported: outputs/top_products_coupon_details.csv")
    
    # Export promotion details for top products
    if not product_promotions.empty:
        product_promotions.to_csv('../outputs/top_products_promotion_details.csv', index=False)
        print("✓ Exported: outputs/top_products_promotion_details.csv")
    
    print("\n" + "=" * 80)
    print("✅ DETAILED ANALYSIS COMPLETE")
    print("All results exported to outputs/ folder")
    print("=" * 80)

if __name__ == "__main__":
    main()
