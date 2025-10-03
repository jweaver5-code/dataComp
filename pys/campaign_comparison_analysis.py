import pandas as pd
import os

def analyze_campaign_differences():
    """Analyze why Campaign A has more profit than Campaign B despite fewer campaigns"""
    
    # Load data
    transactions = pd.read_parquet('../completejourney_py/completejourney_py/data/transactions.parquet')
    products = pd.read_parquet('../completejourney_py/completejourney_py/data/products.parquet')
    campaigns = pd.read_parquet('../completejourney_py/completejourney_py/data/campaigns.parquet')
    campaign_desc = pd.read_parquet('../completejourney_py/completejourney_py/data/campaign_descriptions.parquet')
    coupons = pd.read_parquet('../completejourney_py/completejourney_py/data/coupons.parquet')
    coupon_redemptions = pd.read_parquet('../completejourney_py/completejourney_py/data/coupon_redemptions.parquet')

    # Merge data
    tx_prod = transactions.merge(products[['product_id', 'brand', 'product_category', 'department']], on='product_id', how='left')
    tx_prod['total_discount'] = tx_prod['retail_disc'] + tx_prod['coupon_disc'] + tx_prod['coupon_match_disc']
    tx_prod['profit'] = tx_prod['sales_value'] - tx_prod['total_discount']

    # Link campaigns
    coupon_campaigns = coupon_redemptions.merge(coupons[['coupon_upc', 'product_id', 'campaign_id']], on='coupon_upc', how='left')
    if 'campaign_id_x' in coupon_campaigns.columns and 'campaign_id_y' in coupon_campaigns.columns:
        coupon_campaigns['campaign_id'] = coupon_campaigns['campaign_id_x'].fillna(coupon_campaigns['campaign_id_y'])
        coupon_campaigns = coupon_campaigns.drop(['campaign_id_x', 'campaign_id_y'], axis=1)

    tx_coupon = tx_prod.merge(coupon_campaigns[['household_id', 'product_id', 'campaign_id']], on=['household_id', 'product_id'], how='left')
    tx_coupon = tx_coupon.merge(campaign_desc[['campaign_id', 'campaign_type']], on='campaign_id', how='left')

    # Get campaign transactions
    campaign_tx = tx_coupon[tx_coupon['campaign_id'].notna()].copy()

    print('=== CAMPAIGN COMPARISON ANALYSIS ===')
    print()

    # Basic campaign counts
    campaign_counts = campaign_desc.groupby('campaign_type').size()
    print('Number of campaigns by type:')
    for campaign_type, count in campaign_counts.items():
        print(f'  {campaign_type}: {count} campaigns')
    print()

    # Transaction volume by campaign type
    tx_by_type = campaign_tx.groupby('campaign_type').agg({
        'sales_value': ['sum', 'count', 'mean'],
        'profit': ['sum', 'mean'],
        'quantity': 'sum',
        'household_id': 'nunique',
        'product_id': 'nunique'
    }).round(2)

    tx_by_type.columns = ['_'.join(col).strip() for col in tx_by_type.columns]
    tx_by_type = tx_by_type.reset_index()

    print('Transaction volume by campaign type:')
    for _, row in tx_by_type.iterrows():
        print(f'  {row["campaign_type"]}:')
        print(f'    Total transactions: {row["sales_value_count"]:,}')
        print(f'    Total sales: ${row["sales_value_sum"]:,.2f}')
        print(f'    Total profit: ${row["profit_sum"]:,.2f}')
        print(f'    Avg transaction value: ${row["sales_value_mean"]:.2f}')
        print(f'    Avg profit per transaction: ${row["profit_mean"]:.2f}')
        print(f'    Unique households: {row["household_id_nunique"]:,}')
        print(f'    Unique products: {row["product_id_nunique"]:,}')
        print()

    # Calculate per-campaign averages
    print('Per-campaign averages:')
    for _, row in tx_by_type.iterrows():
        campaign_type = row['campaign_type']
        campaign_count = campaign_counts[campaign_type]
        print(f'  {campaign_type}:')
        print(f'    Sales per campaign: ${row["sales_value_sum"] / campaign_count:,.2f}')
        print(f'    Profit per campaign: ${row["profit_sum"] / campaign_count:,.2f}')
        print(f'    Transactions per campaign: {row["sales_value_count"] / campaign_count:,.0f}')
        print()

    # Analyze campaign duration impact
    campaign_desc["start_date"] = pd.to_datetime(campaign_desc["start_date"]) 
    campaign_desc["end_date"] = pd.to_datetime(campaign_desc["end_date"]) 
    campaign_desc["duration_days"] = (campaign_desc["end_date"] - campaign_desc["start_date"]).dt.days
    
    print('Campaign duration analysis:')
    duration_by_type = campaign_desc.groupby('campaign_type')['duration_days'].agg(['mean', 'min', 'max']).round(1)
    for campaign_type, row in duration_by_type.iterrows():
        print(f'  {campaign_type}: Avg {row["mean"]:.1f} days (range: {row["min"]}-{row["max"]} days)')
    print()

    # Analyze product categories in each campaign type
    print('Product category analysis by campaign type:')
    for campaign_type in ['A', 'B', 'C']:
        if campaign_type in campaign_tx['campaign_type'].values:
            type_data = campaign_tx[campaign_tx['campaign_type'] == campaign_type]
            category_sales = type_data.groupby('product_category')['sales_value'].sum().sort_values(ascending=False)
            print(f'  {campaign_type} - Top 5 categories by sales:')
            for category, sales in category_sales.head(5).items():
                print(f'    {category}: ${sales:,.2f}')
            print()

    # Analyze household participation
    print('Household participation analysis:')
    for campaign_type in ['A', 'B', 'C']:
        if campaign_type in campaign_tx['campaign_type'].values:
            type_data = campaign_tx[campaign_tx['campaign_type'] == campaign_type]
            hh_participation = type_data.groupby('household_id').agg({
                'sales_value': 'sum',
                'profit': 'sum',
                'quantity': 'sum'
            }).reset_index()
            
            print(f'  {campaign_type}:')
            print(f'    Avg sales per participating household: ${hh_participation["sales_value"].mean():.2f}')
            print(f'    Avg profit per participating household: ${hh_participation["profit"].mean():.2f}')
            print(f'    Avg quantity per participating household: {hh_participation["quantity"].mean():.1f}')
            print()

if __name__ == "__main__":
    analyze_campaign_differences()
