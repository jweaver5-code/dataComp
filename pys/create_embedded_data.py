import pandas as pd
import json
import os

DATA_DIR = "../completejourney_py/completejourney_py/data"

def load_and_convert_data():
    """Load all data and convert to JavaScript format"""
    
    # Load all required data
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))
    coupons = pd.read_parquet(os.path.join(DATA_DIR, "coupons.parquet"))
    coupon_redemptions = pd.read_parquet(os.path.join(DATA_DIR, "coupon_redemptions.parquet"))
    campaigns = pd.read_parquet(os.path.join(DATA_DIR, "campaigns.parquet"))
    campaign_descriptions = pd.read_parquet(os.path.join(DATA_DIR, "campaign_descriptions.parquet"))
    promotions = pd.read_parquet(os.path.join(DATA_DIR, "promotions.parquet"))
    
    # 1. Campaign Analysis
    cd = campaign_descriptions.copy()
    cd['start_date'] = pd.to_datetime(cd['start_date'])
    cd['end_date'] = pd.to_datetime(cd['end_date'])
    cd['duration_days'] = (cd['end_date'] - cd['start_date']).dt.days
    campaign_types = cd.groupby('campaign_type').agg({
        'campaign_id': 'count',
        'duration_days': 'mean'
    }).reset_index()
    campaign_types.columns = ['type', 'count', 'avg_duration']
    
    # 2. Department Analysis
    tx_prod = transactions.merge(products[['product_id', 'department', 'manufacturer_id', 'brand', 'product_category']], on='product_id', how='left')
    tx_prod['any_discount'] = (tx_prod['retail_disc'] + tx_prod['coupon_disc'] + tx_prod['coupon_match_disc']) > 0
    dept_analysis = tx_prod.groupby('department').agg({
        'sales_value': 'sum',
        'any_discount': 'sum',
        'product_id': 'count'
    }).reset_index()
    dept_analysis['promo_share'] = (dept_analysis['any_discount'] / dept_analysis['product_id'] * 100).round(1)
    dept_analysis.columns = ['department', 'sales', 'promo_transactions', 'total_transactions', 'promo_share']
    
    # 3. Product Analysis
    product_analysis = tx_prod.groupby('product_id').agg({
        'sales_value': 'sum',
        'quantity': 'sum',
        'retail_disc': 'sum',
        'coupon_disc': 'sum',
        'coupon_match_disc': 'sum',
        'department': 'first'
    }).reset_index()
    product_analysis['total_discount'] = product_analysis['retail_disc'] + product_analysis['coupon_disc'] + product_analysis['coupon_match_disc']
    product_analysis['profit'] = product_analysis['sales_value'] - product_analysis['total_discount']
    product_analysis['margin'] = (product_analysis['profit'] / product_analysis['sales_value'] * 100).round(1)
    product_analysis['has_coupon'] = (product_analysis['coupon_disc'] + product_analysis['coupon_match_disc']) > 0
    product_analysis['has_promo'] = product_analysis['retail_disc'] > 0
    
    # Merge with product details (already included in tx_prod)
    product_analysis = product_analysis.merge(tx_prod[['product_id', 'brand', 'product_category', 'manufacturer_id']].drop_duplicates(), on='product_id', how='left')
    
    # Top products by sales
    top_products = product_analysis.nlargest(15, 'sales_value')
    
    # Top profitable products
    top_profitable = product_analysis.nlargest(10, 'profit')
    
    # 4. Manufacturer Analysis
    mfg_analysis = tx_prod.groupby('manufacturer_id').agg({
        'sales_value': 'sum',
        'retail_disc': 'sum',
        'coupon_disc': 'sum',
        'coupon_match_disc': 'sum',
        'brand': lambda x: x.mode().iloc[0] if not x.mode().empty else 'Unknown',
        'department': lambda x: x.mode().iloc[0] if not x.mode().empty else 'Unknown'
    }).reset_index()
    mfg_analysis['total_discount'] = mfg_analysis['retail_disc'] + mfg_analysis['coupon_disc'] + mfg_analysis['coupon_match_disc']
    mfg_analysis['discount_rate'] = (mfg_analysis['total_discount'] / mfg_analysis['sales_value'] * 100).round(1)
    mfg_analysis['coupon_usage_rate'] = (mfg_analysis['coupon_disc'] / mfg_analysis['sales_value'] * 100).round(1)
    
    # Get coupon redemptions by manufacturer
    red_coupons = coupon_redemptions.merge(coupons[['coupon_upc', 'campaign_id', 'product_id']], on=['coupon_upc', 'campaign_id'], how='left')
    red_mfg = red_coupons.merge(products[['product_id', 'manufacturer_id']], on='product_id', how='left')
    mfg_redemptions = red_mfg.groupby('manufacturer_id').size().reset_index(name='coupon_redemptions')
    
    mfg_analysis = mfg_analysis.merge(mfg_redemptions, on='manufacturer_id', how='left').fillna({'coupon_redemptions': 0})
    top_manufacturers = mfg_analysis.nlargest(10, 'sales_value')
    
    # 5. Purchasing Behavior
    with_coupons = transactions[transactions['coupon_disc'] > 0]['sales_value'].mean()
    without_coupons = transactions[transactions['coupon_disc'] == 0]['sales_value'].mean()
    with_promotions = transactions[(transactions['retail_disc'] + transactions['coupon_disc'] + transactions['coupon_match_disc']) > 0]['sales_value'].mean()
    without_promotions = transactions[(transactions['retail_disc'] + transactions['coupon_disc'] + transactions['coupon_match_disc']) == 0]['sales_value'].mean()
    
    # 6. Discount Depth Analysis
    transactions['total_discount'] = transactions['retail_disc'] + transactions['coupon_disc'] + transactions['coupon_match_disc']
    transactions['discount_depth'] = (transactions['total_discount'] / transactions['sales_value']).clip(lower=0).fillna(0)
    bins = [0, 0.05, 0.10, 0.20, 0.50, 1.0, float('inf')]
    labels = ['0-5%','5-10%','10-20%','20-50%','50-100%','>100%']
    transactions['discount_bucket'] = pd.cut(transactions['discount_depth'], bins=bins, labels=labels, include_lowest=True)
    discount_analysis = transactions.groupby('discount_bucket').agg({
        'product_id': 'count',
        'sales_value': 'mean'
    }).reset_index()
    discount_analysis.columns = ['range', 'transactions', 'avg_sales']
    
    # Convert to JavaScript format
    js_data = {
        'campaigns': {
            'types': campaign_types.to_dict('records')
        },
        'departments': dept_analysis.to_dict('records'),
        'topProducts': top_products.to_dict('records'),
        'topProfitable': top_profitable.to_dict('records'),
        'manufacturers': top_manufacturers.to_dict('records'),
        'purchasingBehavior': {
            'withCoupons': round(with_coupons, 2),
            'withoutCoupons': round(without_coupons, 2),
            'withPromotions': round(with_promotions, 2),
            'withoutPromotions': round(without_promotions, 2)
        },
        'discountDepth': discount_analysis.to_dict('records'),
        'totalHouseholds': transactions['household_id'].nunique(),
        'totalTransactions': len(transactions)
    }
    
    return js_data

def create_embedded_html():
    """Create HTML with embedded data"""
    
    # Load the existing HTML
    with open('index.html', 'r') as f:
        html_content = f.read()
    
    # Generate the data
    print("Generating embedded data...")
    js_data = load_and_convert_data()
    
    # Convert to JavaScript
    js_data_str = json.dumps(js_data, indent=2)
    
    # Replace the dashboardData in the HTML
    new_html = html_content.replace(
        'const dashboardData = {',
        f'const dashboardData = {js_data_str};'
    )
    
    # Remove the CSV loading code
    new_html = new_html.replace(
        'try {\n    // Attempt to load real CSVs when served via a local server\n    await loadDashboardCSVs();\n  } catch (e) {\n    console.warn(\'Falling back to embedded data; to load CSVs, serve via http.\');\n  }',
        '// Data is embedded directly in the HTML'
    )
    
    # Write the new HTML file
    with open('index_embedded.html', 'w') as f:
        f.write(new_html)
    
    print("Created index_embedded.html with all data embedded!")
    print(f"Total households: {js_data['totalHouseholds']:,}")
    print(f"Total transactions: {js_data['totalTransactions']:,}")
    print(f"Top products: {len(js_data['topProducts'])}")
    print(f"Top profitable: {len(js_data['topProfitable'])}")
    print(f"Manufacturers: {len(js_data['manufacturers'])}")

if __name__ == "__main__":
    create_embedded_html()
