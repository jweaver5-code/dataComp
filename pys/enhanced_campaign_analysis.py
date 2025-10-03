import pandas as pd
import os
import numpy as np

DATA_DIR = "../completejourney_py/completejourney_py/data"

def enhanced_campaign_analysis():
    """Enhanced campaign analysis with profit and responsiveness metrics"""
    
    print("ENHANCED CAMPAIGN ANALYSIS WITH PROFIT & RESPONSIVENESS")
    print("=" * 70)
    
    # Load data
    campaign_desc = pd.read_parquet(os.path.join(DATA_DIR, "campaign_descriptions.parquet"))
    campaigns = pd.read_parquet(os.path.join(DATA_DIR, "campaigns.parquet"))
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))
    coupons = pd.read_parquet(os.path.join(DATA_DIR, "coupons.parquet"))
    coupon_redemptions = pd.read_parquet(os.path.join(DATA_DIR, "coupon_redemptions.parquet"))
    
    print(f"Data loaded:")
    print(f"  Campaigns: {len(campaign_desc):,}")
    print(f"  Campaign participants: {len(campaigns):,}")
    print(f"  Transactions: {len(transactions):,}")
    print(f"  Products: {len(products):,}")
    print()
    
    # Calculate campaign durations
    campaign_desc["start_date"] = pd.to_datetime(campaign_desc["start_date"]) 
    campaign_desc["end_date"] = pd.to_datetime(campaign_desc["end_date"]) 
    campaign_desc["duration_days"] = (campaign_desc["end_date"] - campaign_desc["start_date"]).dt.days
    
    # Merge transactions with products for profit calculation
    tx_prod = transactions.merge(products[['product_id', 'brand', 'product_category', 'department']], 
                                on='product_id', how='left')
    
    # Calculate profit (sales_value - total_discount)
    tx_prod['total_discount'] = tx_prod['retail_disc'] + tx_prod['coupon_disc'] + tx_prod['coupon_match_disc']
    tx_prod['profit'] = tx_prod['sales_value'] - tx_prod['total_discount']
    
    # Add campaign flags
    tx_prod['has_coupon'] = (tx_prod['coupon_disc'] + tx_prod['coupon_match_disc']) > 0
    tx_prod['has_promo'] = tx_prod['retail_disc'] > 0
    
    # Link campaigns to transactions via coupon redemptions
    # First, link coupon redemptions to campaigns through coupons
    coupon_campaigns = coupon_redemptions.merge(coupons[['coupon_upc', 'product_id', 'campaign_id']], on='coupon_upc', how='left')
    
    # Clean up duplicate campaign_id columns
    if 'campaign_id_x' in coupon_campaigns.columns and 'campaign_id_y' in coupon_campaigns.columns:
        coupon_campaigns['campaign_id'] = coupon_campaigns['campaign_id_x'].fillna(coupon_campaigns['campaign_id_y'])
        coupon_campaigns = coupon_campaigns.drop(['campaign_id_x', 'campaign_id_y'], axis=1)
    
    # Link coupon redemptions to transactions
    tx_coupon = tx_prod.merge(coupon_campaigns[['household_id', 'product_id', 'campaign_id']], 
                              on=['household_id', 'product_id'], how='left')
    
    # Add campaign type to transactions
    tx_coupon = tx_coupon.merge(campaign_desc[['campaign_id', 'campaign_type']], on='campaign_id', how='left')
    
    print("Campaign Analysis by Type")
    print("-" * 50)
    
    # Basic campaign stats
    total_campaigns = len(campaign_desc)
    print(f"Total campaigns: {total_campaigns}")
    
    # Campaign types summary
    type_summary = (campaign_desc
        .groupby("campaign_type")
        .agg(
            count=("campaign_id", "count"), 
            avg_duration_days=("duration_days", "mean"),
            min_duration=("duration_days", "min"),
            max_duration=("duration_days", "max")
        )
        .round({"avg_duration_days": 1})
        .sort_values("count", ascending=False))
    
    print("\nCampaign Types Overview:")
    for t, r in type_summary.iterrows():
        print(f"  {t}: {int(r['count'])} campaigns, avg {r['avg_duration_days']:.1f} days (range: {int(r['min_duration'])}-{int(r['max_duration'])} days)")
    
    print(f"\nOverall duration stats (days):")
    print(f"  Average: {campaign_desc['duration_days'].mean():.1f}")
    print(f"  Median: {campaign_desc['duration_days'].median():.0f}")
    print(f"  Range: {campaign_desc['duration_days'].min()}-{campaign_desc['duration_days'].max()}")
    
    # Analyze campaign performance with profit and responsiveness
    print("\nCAMPAIGN PERFORMANCE ANALYSIS")
    print("-" * 50)
    
    # Get transactions with campaign data
    campaign_tx = tx_coupon[tx_coupon['campaign_id'].notna()].copy()
    
    if len(campaign_tx) > 0:
        print(f"Transactions with campaign data: {len(campaign_tx):,}")
        
        # Campaign performance by type
        campaign_performance = campaign_tx.groupby('campaign_type').agg({
            'sales_value': ['sum', 'mean', 'count'],
            'profit': ['sum', 'mean'],
            'quantity': 'sum',
            'household_id': 'nunique',
            'product_id': 'nunique',
            'has_coupon': 'sum',
            'has_promo': 'sum'
        }).round(2)
        
        # Flatten column names
        campaign_performance.columns = ['_'.join(col).strip() for col in campaign_performance.columns]
        campaign_performance = campaign_performance.reset_index()
        
        # Calculate additional metrics
        campaign_performance['total_transactions'] = campaign_performance['sales_value_count']
        campaign_performance['avg_transaction_value'] = campaign_performance['sales_value_mean']
        campaign_performance['total_profit'] = campaign_performance['profit_sum']
        campaign_performance['avg_profit_per_transaction'] = campaign_performance['profit_mean']
        campaign_performance['unique_households'] = campaign_performance['household_id_nunique']
        campaign_performance['unique_products'] = campaign_performance['product_id_nunique']
        campaign_performance['coupon_usage_rate'] = (campaign_performance['has_coupon_sum'] / campaign_performance['total_transactions'] * 100).round(2)
        campaign_performance['promo_usage_rate'] = (campaign_performance['has_promo_sum'] / campaign_performance['total_transactions'] * 100).round(2)
        
        # Calculate responsiveness (comparing campaign vs non-campaign transactions)
        responsiveness_data = []
        
        for campaign_type in campaign_performance['campaign_type']:
            # Get campaign transactions
            campaign_tx_type = campaign_tx[campaign_tx['campaign_type'] == campaign_type]
            
            # Get non-campaign transactions (same products, different time periods)
            non_campaign_tx = tx_coupon[
                (tx_coupon['product_id'].isin(campaign_tx_type['product_id'].unique())) &
                (tx_coupon['campaign_id'].isna())
            ]
            
            if len(non_campaign_tx) > 0:
                # Calculate average metrics
                campaign_avg_sales = campaign_tx_type['sales_value'].mean()
                campaign_avg_profit = campaign_tx_type['profit'].mean()
                campaign_avg_quantity = campaign_tx_type['quantity'].mean()
                
                non_campaign_avg_sales = non_campaign_tx['sales_value'].mean()
                non_campaign_avg_profit = non_campaign_tx['profit'].mean()
                non_campaign_avg_quantity = non_campaign_tx['quantity'].mean()
                
                # Calculate responsiveness
                sales_responsiveness = ((campaign_avg_sales - non_campaign_avg_sales) / non_campaign_avg_sales * 100) if non_campaign_avg_sales > 0 else 0
                profit_responsiveness = ((campaign_avg_profit - non_campaign_avg_profit) / non_campaign_avg_profit * 100) if non_campaign_avg_profit > 0 else 0
                quantity_responsiveness = ((campaign_avg_quantity - non_campaign_avg_quantity) / non_campaign_avg_quantity * 100) if non_campaign_avg_quantity > 0 else 0
                
                responsiveness_data.append({
                    'campaign_type': campaign_type,
                    'sales_responsiveness': round(sales_responsiveness, 2),
                    'profit_responsiveness': round(profit_responsiveness, 2),
                    'quantity_responsiveness': round(quantity_responsiveness, 2),
                    'campaign_avg_sales': round(campaign_avg_sales, 2),
                    'non_campaign_avg_sales': round(non_campaign_avg_sales, 2),
                    'campaign_avg_profit': round(campaign_avg_profit, 2),
                    'non_campaign_avg_profit': round(non_campaign_avg_profit, 2)
                })
        
        responsiveness_df = pd.DataFrame(responsiveness_data)
        
        # Merge responsiveness data
        campaign_performance = campaign_performance.merge(responsiveness_df, on='campaign_type', how='left')
        
        # Display results
        print("\nCampaign Performance by Type:")
        print("=" * 80)
        
        for _, row in campaign_performance.iterrows():
            print(f"\n{row['campaign_type']} Campaigns:")
            print(f"  Total Sales: ${row['sales_value_sum']:,.2f}")
            print(f"  Total Profit: ${row['total_profit']:,.2f}")
            print(f"  Transactions: {row['total_transactions']:,}")
            print(f"  Unique Households: {row['unique_households']:,}")
            print(f"  Unique Products: {row['unique_products']:,}")
            print(f"  Avg Transaction Value: ${row['avg_transaction_value']:.2f}")
            print(f"  Avg Profit per Transaction: ${row['avg_profit_per_transaction']:.2f}")
            print(f"  Coupon Usage Rate: {row['coupon_usage_rate']:.1f}%")
            print(f"  Promo Usage Rate: {row['promo_usage_rate']:.1f}%")
            
            if pd.notna(row['sales_responsiveness']):
                print(f"  Sales Responsiveness: {row['sales_responsiveness']:.1f}%")
                print(f"  Profit Responsiveness: {row['profit_responsiveness']:.1f}%")
                print(f"  Quantity Responsiveness: {row['quantity_responsiveness']:.1f}%")
            else:
                print(f"  Responsiveness: Not enough data for comparison")
    
    else:
        print("WARNING: No campaign transaction data found")
    
    # Store-level analysis
    print("\nSTORE-LEVEL CAMPAIGN ANALYSIS")
    print("-" * 50)
    
    # Link campaigns to stores via household shopping patterns
    hh_store = transactions[['household_id', 'store_id']].drop_duplicates()
    camp_hh = campaigns.merge(campaign_desc[['campaign_id', 'campaign_type']], on='campaign_id', how='left')
    camp_store = camp_hh.merge(hh_store, on='household_id', how='inner')
    
    # Store campaign participation
    store_campaigns = (camp_store
        .groupby(['store_id', 'campaign_type'])
        .agg(
            distinct_campaigns=('campaign_id', 'nunique'),
            participating_households=('household_id', 'nunique')
        )
        .reset_index()
        .sort_values(['store_id', 'distinct_campaigns'], ascending=[True, False]))
    
    # Store performance summary
    store_summary = store_campaigns.groupby('store_id').agg({
        'distinct_campaigns': 'sum',
        'participating_households': 'sum'
    }).sort_values('distinct_campaigns', ascending=False)
    
    print("Top 10 Stores by Campaign Participation:")
    for store_id, row in store_summary.head(10).iterrows():
        print(f"  Store {store_id}: {int(row['distinct_campaigns'])} total campaigns, {int(row['participating_households'])} participating households")
    
    # Export results
    if len(campaign_tx) > 0:
        # Export campaign performance
        campaign_performance.to_csv('../outputs/enhanced_campaign_performance.csv', index=False)
        print(f"\nExported campaign performance to: ../outputs/enhanced_campaign_performance.csv")
        
        # Export store analysis
        store_campaigns.to_csv('../outputs/store_campaign_analysis.csv', index=False)
        print(f"Exported store analysis to: ../outputs/store_campaign_analysis.csv")
    
    return campaign_performance if len(campaign_tx) > 0 else None

if __name__ == "__main__":
    enhanced_campaign_analysis()
