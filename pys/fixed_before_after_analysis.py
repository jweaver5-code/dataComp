import pandas as pd
import os
import json
import numpy as np

DATA_DIR = "../completejourney_py/completejourney_py/data"

def analyze_before_after_sales_fixed():
    """Analyze top 20 products sales before vs after coupons and promotions - FIXED VERSION"""
    
    print("Analyzing top 20 products sales before vs after coupons and promotions...")
    
    # Load data
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))
    
    # Merge transactions with products
    tx_prod = transactions.merge(products[['product_id', 'brand', 'product_category', 'product_type', 'package_size', 'department']], 
                                on='product_id', how='left')
    
    # Calculate discount flags
    tx_prod['has_coupon'] = (tx_prod['coupon_disc'] + tx_prod['coupon_match_disc']) > 0
    tx_prod['has_promo'] = tx_prod['retail_disc'] > 0
    tx_prod['has_any_discount'] = tx_prod['has_coupon'] | tx_prod['has_promo']
    
    # Get top 20 products by total sales
    product_sales = tx_prod.groupby('product_id').agg({
        'sales_value': 'sum',
        'quantity': 'sum',
        'brand': 'first',
        'product_category': 'first',
        'product_type': 'first',
        'package_size': 'first',
        'department': 'first'
    }).reset_index()
    
    # Fill missing values
    product_sales['brand'] = product_sales['brand'].fillna('Unknown')
    product_sales['product_category'] = product_sales['product_category'].fillna('Unknown')
    product_sales['product_type'] = product_sales['product_type'].fillna('Unknown')
    product_sales['package_size'] = product_sales['package_size'].fillna('Unknown')
    product_sales['department'] = product_sales['department'].fillna('Unknown')
    
    top_20_products = product_sales.nlargest(20, 'sales_value')
    
    print(f"Top 20 products by total sales: ${top_20_products['sales_value'].sum():,.2f}")
    
    # Analyze each top 20 product
    before_after_analysis = []
    
    for i, (_, product) in enumerate(top_20_products.iterrows(), 1):
        product_id = product['product_id']
        product_data = tx_prod[tx_prod['product_id'] == product_id].copy()
        
        print(f"Analyzing product {i}/20: {product_id}")
        
        # Calculate before and after metrics
        without_discount = product_data[~product_data['has_any_discount']]
        with_discount = product_data[product_data['has_any_discount']]
        
        # Without discount (baseline)
        baseline_sales = float(without_discount['sales_value'].sum()) if len(without_discount) > 0 else 0.0
        baseline_quantity = float(without_discount['quantity'].sum()) if len(without_discount) > 0 else 0.0
        baseline_transactions = len(without_discount)
        baseline_avg_transaction = baseline_sales / baseline_transactions if baseline_transactions > 0 else 0.0
        
        # With discount (promotional)
        promotional_sales = float(with_discount['sales_value'].sum()) if len(with_discount) > 0 else 0.0
        promotional_quantity = float(with_discount['quantity'].sum()) if len(with_discount) > 0 else 0.0
        promotional_transactions = len(with_discount)
        promotional_avg_transaction = promotional_sales / promotional_transactions if promotional_transactions > 0 else 0.0
        
        # Total sales
        total_sales = baseline_sales + promotional_sales
        total_quantity = baseline_quantity + promotional_quantity
        total_transactions = baseline_transactions + promotional_transactions
        
        # Calculate lift metrics - FIXED VERSION
        # Lift = what promotional sales would have been at baseline price - actual promotional sales
        if baseline_avg_transaction > 0 and promotional_quantity > 0:
            expected_promotional_sales = promotional_quantity * baseline_avg_transaction
            sales_lift = expected_promotional_sales - promotional_sales
            sales_lift_percent = (sales_lift / expected_promotional_sales * 100) if expected_promotional_sales > 0 else 0.0
        else:
            sales_lift = 0.0
            sales_lift_percent = 0.0
        
        # Calculate discount rates
        baseline_discount_rate = 0.0  # No discount
        promotional_discount_rate = (with_discount['retail_disc'].sum() + with_discount['coupon_disc'].sum() + with_discount['coupon_match_disc'].sum()) / promotional_sales * 100 if promotional_sales > 0 else 0.0
        
        # Create product name
        product_name = f"{product['brand']} {product['product_type']} {product['package_size']}".strip()
        
        before_after_analysis.append({
            'product_id': int(product_id),
            'product_name': product_name,
            'brand': str(product['brand']),
            'category': str(product['product_category']),
            'department': str(product['department']),
            
            # Baseline (without discount)
            'baseline_sales': baseline_sales,
            'baseline_quantity': baseline_quantity,
            'baseline_transactions': baseline_transactions,
            'baseline_avg_transaction': round(baseline_avg_transaction, 2),
            'baseline_discount_rate': round(baseline_discount_rate, 2),
            
            # Promotional (with discount)
            'promotional_sales': promotional_sales,
            'promotional_quantity': promotional_quantity,
            'promotional_transactions': promotional_transactions,
            'promotional_avg_transaction': round(promotional_avg_transaction, 2),
            'promotional_discount_rate': round(promotional_discount_rate, 2),
            
            # Combined totals
            'total_sales': total_sales,
            'total_quantity': total_quantity,
            'total_transactions': total_transactions,
            
            # Lift metrics
            'sales_lift': round(sales_lift, 2),
            'sales_lift_percent': round(sales_lift_percent, 2),
            
            # Share metrics
            'baseline_share': round(baseline_sales / total_sales * 100, 2) if total_sales > 0 else 0.0,
            'promotional_share': round(promotional_sales / total_sales * 100, 2) if total_sales > 0 else 0.0,
            
            # Additional metrics for visualization
            'promotional_effectiveness': round(promotional_sales / promotional_transactions, 2) if promotional_transactions > 0 else 0.0,
            'baseline_effectiveness': round(baseline_sales / baseline_transactions, 2) if baseline_transactions > 0 else 0.0
        })
    
    # Convert to DataFrame
    before_after_df = pd.DataFrame(before_after_analysis)
    
    # Calculate summary statistics
    total_baseline_sales = before_after_df['baseline_sales'].sum()
    total_promotional_sales = before_after_df['promotional_sales'].sum()
    total_sales = total_baseline_sales + total_promotional_sales
    
    summary_stats = {
        'total_baseline_sales': total_baseline_sales,
        'total_promotional_sales': total_promotional_sales,
        'total_sales': total_sales,
        'baseline_share': round(total_baseline_sales / total_sales * 100, 2),
        'promotional_share': round(total_promotional_sales / total_sales * 100, 2),
        'total_lift': round(before_after_df['sales_lift'].sum(), 2),
        'avg_lift_percent': round(before_after_df['sales_lift_percent'].mean(), 2),
        'avg_promotional_discount': round(before_after_df['promotional_discount_rate'].mean(), 2)
    }
    
    print(f"\n=== SUMMARY STATISTICS ===")
    print(f"Total Baseline Sales (no discount): ${total_baseline_sales:,.2f}")
    print(f"Total Promotional Sales (with discount): ${total_promotional_sales:,.2f}")
    print(f"Total Sales: ${total_sales:,.2f}")
    print(f"Baseline Share: {summary_stats['baseline_share']}%")
    print(f"Promotional Share: {summary_stats['promotional_share']}%")
    print(f"Total Lift: ${summary_stats['total_lift']:,.2f}")
    print(f"Average Lift %: {summary_stats['avg_lift_percent']}%")
    print(f"Average Promotional Discount: {summary_stats['avg_promotional_discount']}%")
    
    # Export results
    os.makedirs('../outputs', exist_ok=True)
    before_after_df.to_csv('../outputs/top20_before_after_sales_fixed.csv', index=False)
    print(f"\nExported detailed analysis to: ../outputs/top20_before_after_sales_fixed.csv")
    
    # Create visualization data
    visualization_data = {
        'summary_stats': summary_stats,
        'products': before_after_df.to_dict('records')
    }
    
    return visualization_data

if __name__ == "__main__":
    analyze_before_after_sales_fixed()
