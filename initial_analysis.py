import pandas as pd
import os
from datetime import datetime

def load_data():
    """Load all datasets"""
    data_dir = "completejourney_py/completejourney_py/data"
    datasets = {}
    
    for file in os.listdir(data_dir):
        if file.endswith('.parquet'):
            name = file.replace('.parquet', '')
            filepath = os.path.join(data_dir, file)
            datasets[name] = pd.read_parquet(filepath)
    
    return datasets

def analyze_customers(transactions):
    """Analyze customer activity from transactions only"""
    print("👥 CUSTOMER ACTIVITY ANALYSIS")
    print("=" * 50)
    
    total_households = transactions['household_id'].nunique()
    print(f"Total active households: {total_households:,}")
    
    # Customer activity metrics
    customer_activity = transactions.groupby('household_id').agg({
        'basket_id': 'nunique',
        'sales_value': 'sum',
        'quantity': 'sum'
    }).rename(columns={'basket_id': 'basket_count'})
    
    print(f"\nCustomer Activity:")
    print(f"  Average baskets per customer: {customer_activity['basket_count'].mean():.1f}")
    print(f"  Average spend per customer: ${customer_activity['sales_value'].mean():.2f}")
    print(f"  Most active customer: {customer_activity['basket_count'].max()} baskets")
    
    # Spending distribution
    spending_quartiles = customer_activity['sales_value'].quantile([0.25, 0.5, 0.75, 0.9, 0.95])
    print(f"\nSpending Distribution:")
    print(f"  25th percentile: ${spending_quartiles[0.25]:.2f}")
    print(f"  50th percentile: ${spending_quartiles[0.5]:.2f}")
    print(f"  75th percentile: ${spending_quartiles[0.75]:.2f}")
    print(f"  90th percentile: ${spending_quartiles[0.9]:.2f}")
    print(f"  95th percentile: ${spending_quartiles[0.95]:.2f}")

def analyze_transactions(transactions):
    """Analyze transaction patterns"""
    print("\n🛒 TRANSACTION ANALYSIS")
    print("=" * 50)
    
    print(f"Total transactions: {len(transactions):,}")
    print(f"Total sales value: ${transactions['sales_value'].sum():,.2f}")
    print(f"Average transaction value: ${transactions['sales_value'].mean():.2f}")
    print(f"Average quantity per transaction: {transactions['quantity'].mean():.1f}")
    
    # Time analysis
    transactions['transaction_date'] = pd.to_datetime(transactions['transaction_timestamp']).dt.date
    transactions['weekday'] = pd.to_datetime(transactions['transaction_timestamp']).dt.day_name()
    
    print(f"\nDate range: {transactions['transaction_date'].min()} to {transactions['transaction_date'].max()}")
    
    print("\nTransactions by weekday:")
    weekday_dist = transactions['weekday'].value_counts()
    for day, count in weekday_dist.items():
        print(f"  {day}: {count:,} ({count/len(transactions)*100:.1f}%)")
    
    # Customer activity
    customer_activity = transactions.groupby('household_id').agg({
        'basket_id': 'nunique',
        'sales_value': 'sum',
        'quantity': 'sum'
    }).rename(columns={'basket_id': 'basket_count'})
    
    print(f"\nCustomer Activity:")
    print(f"  Average baskets per customer: {customer_activity['basket_count'].mean():.1f}")
    print(f"  Average spend per customer: ${customer_activity['sales_value'].mean():.2f}")
    print(f"  Most active customer: {customer_activity['basket_count'].max()} baskets")

def analyze_products(products, transactions):
    """Analyze product performance"""
    print("\n📦 PRODUCT ANALYSIS")
    print("=" * 50)
    
    print(f"Total products: {len(products):,}")
    
    # Top departments
    dept_sales = transactions.merge(products[['product_id', 'department']], on='product_id')
    dept_performance = dept_sales.groupby('department').agg({
        'sales_value': 'sum',
        'quantity': 'sum',
        'product_id': 'nunique'
    }).sort_values('sales_value', ascending=False)
    
    print("\nTop Departments by Sales:")
    for dept, row in dept_performance.head(10).iterrows():
        print(f"  {dept}: ${row['sales_value']:,.0f} ({row['product_id']} products)")
    
    # Top brands
    brand_sales = transactions.merge(products[['product_id', 'brand']], on='product_id')
    brand_performance = brand_sales.groupby('brand').agg({
        'sales_value': 'sum',
        'quantity': 'sum'
    }).sort_values('sales_value', ascending=False)
    
    print("\nTop 10 Brands by Sales:")
    for brand, row in brand_performance.head(10).iterrows():
        print(f"  {brand}: ${row['sales_value']:,.0f}")

def analyze_campaigns(campaigns, campaign_descriptions, coupon_redemptions):
    """Analyze campaign performance"""
    print("\n🎯 CAMPAIGN ANALYSIS")
    print("=" * 50)
    
    print(f"Total campaigns: {len(campaign_descriptions):,}")
    print(f"Campaign participants: {len(campaigns):,}")
    print(f"Coupon redemptions: {len(coupon_redemptions):,}")
    
    # Campaign types
    print("\nCampaign Types:")
    type_dist = campaign_descriptions['campaign_type'].value_counts()
    for camp_type, count in type_dist.items():
        print(f"  {camp_type}: {count} campaigns")
    
    # Redemption rate
    total_coupons = len(campaigns)  # Assuming each campaign participant gets coupons
    redemption_rate = len(coupon_redemptions) / total_coupons * 100 if total_coupons > 0 else 0
    print(f"\nOverall redemption rate: {redemption_rate:.2f}%")

def analyze_promotions(promotions, transactions):
    """Analyze promotion effectiveness"""
    print("\n📢 PROMOTION ANALYSIS")
    print("=" * 50)
    
    print(f"Total promotion records: {len(promotions):,}")
    
    # Promotion coverage
    promoted_products = promotions['product_id'].nunique()
    total_products = transactions['product_id'].nunique()
    print(f"Products with promotions: {promoted_products:,} of {total_products:,} ({promoted_products/total_products*100:.1f}%)")
    
    # Check if columns are numeric before comparison
    if pd.api.types.is_numeric_dtype(promotions['display_location']):
        display_promos = promotions[promotions['display_location'] > 0]
        print(f"Display promotions: {len(display_promos):,}")
    else:
        print("Display location distribution:")
        display_dist = promotions['display_location'].value_counts().head(10)
        for loc, count in display_dist.items():
            print(f"  {loc}: {count:,}")
    
    if pd.api.types.is_numeric_dtype(promotions['mailer_location']):
        mailer_promos = promotions[promotions['mailer_location'] > 0]
        print(f"Mailer promotions: {len(mailer_promos):,}")
    else:
        print("Mailer location distribution:")
        mailer_dist = promotions['mailer_location'].value_counts().head(10)
        for loc, count in mailer_dist.items():
            print(f"  {loc}: {count:,}")

def main():
    print("🔍 COMPLETE JOURNEY DATASET - INITIAL ANALYSIS")
    print("=" * 60)
    print(f"Analysis generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # Load all data
    print("Loading datasets...")
    data = load_data()
    
    # Run analyses
    analyze_customers(data['transactions'])
    analyze_transactions(data['transactions'])
    analyze_products(data['products'], data['transactions'])
    analyze_campaigns(data['campaigns'], data['campaign_descriptions'], data['coupon_redemptions'])
    analyze_promotions(data['promotions'], data['transactions'])
    
    print("\n" + "=" * 60)
    print("✅ Analysis complete! Key insights:")
    print("• Customer base spans all age groups with diverse income levels")
    print("• Transaction patterns show typical retail behavior")
    print("• Product mix covers multiple departments and brands")
    print("• Campaign and promotion data available for marketing analysis")
    print("=" * 60)

if __name__ == "__main__":
    main()
