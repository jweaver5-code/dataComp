import pandas as pd
import numpy as np
import os

DATA_DIR = "../completejourney_py/completejourney_py/data"

def debug_coupon_analysis():
    """Debug and fix the coupon/promotion impact analysis"""
    
    print("🔍 DEBUGGING COUPON & PROMOTION IMPACT ANALYSIS")
    print("=" * 60)
    
    # Load data
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))
    
    print(f"📊 Data loaded:")
    print(f"  Transactions: {len(transactions):,}")
    print(f"  Products: {len(products):,}")
    print()
    
    # Merge transactions with products
    tx_prod = transactions.merge(products[['product_id', 'brand', 'product_category', 'product_type', 'package_size', 'department']], 
                                on='product_id', how='left')
    
    # Check for missing values
    print("🔍 Checking for missing values:")
    print(f"  Missing brand: {tx_prod['brand'].isna().sum():,}")
    print(f"  Missing category: {tx_prod['product_category'].isna().sum():,}")
    print(f"  Missing sales_value: {tx_prod['sales_value'].isna().sum():,}")
    print()
    
    # Calculate discount flags
    tx_prod['has_coupon'] = (tx_prod['coupon_disc'] + tx_prod['coupon_match_disc']) > 0
    tx_prod['has_promo'] = tx_prod['retail_disc'] > 0
    
    print("📈 Discount flags:")
    print(f"  Has coupon: {tx_prod['has_coupon'].sum():,} ({tx_prod['has_coupon'].mean()*100:.1f}%)")
    print(f"  Has promo: {tx_prod['has_promo'].sum():,} ({tx_prod['has_promo'].mean()*100:.1f}%)")
    print()
    
    # Get top 30 products by sales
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
    
    top_products = product_sales.nlargest(30, 'sales_value')
    
    print(f"📊 Top 30 products by sales:")
    print(f"  Total sales: ${top_products['sales_value'].sum():,.2f}")
    print()
    
    # Analyze each top product
    results = []
    
    for i, (_, product) in enumerate(top_products.iterrows(), 1):
        product_id = product['product_id']
        product_data = tx_prod[tx_prod['product_id'] == product_id].copy()
        
        print(f"🔍 Analyzing product {i}/30: {product_id}")
        
        # Basic metrics
        total_sales = float(product_data['sales_value'].sum())
        total_quantity = float(product_data['quantity'].sum())
        total_transactions = len(product_data)
        
        # Coupon analysis
        with_coupon = product_data[product_data['has_coupon']]
        coupon_sales = float(with_coupon['sales_value'].sum()) if len(with_coupon) > 0 else 0.0
        coupon_quantity = float(with_coupon['quantity'].sum()) if len(with_coupon) > 0 else 0.0
        coupon_transactions = len(with_coupon)
        
        without_coupon = product_data[~product_data['has_coupon']]
        no_coupon_sales = float(without_coupon['sales_value'].sum()) if len(without_coupon) > 0 else 0.0
        no_coupon_quantity = float(without_coupon['quantity'].sum()) if len(without_coupon) > 0 else 0.0
        no_coupon_transactions = len(without_coupon)
        
        # Promotion analysis
        with_promo = product_data[product_data['has_promo']]
        promo_sales = float(with_promo['sales_value'].sum()) if len(with_promo) > 0 else 0.0
        promo_quantity = float(with_promo['quantity'].sum()) if len(with_promo) > 0 else 0.0
        promo_transactions = len(with_promo)
        
        without_promo = product_data[~product_data['has_promo']]
        no_promo_sales = float(without_promo['sales_value'].sum()) if len(without_promo) > 0 else 0.0
        no_promo_quantity = float(without_promo['quantity'].sum()) if len(without_promo) > 0 else 0.0
        no_promo_transactions = len(without_promo)
        
        # Calculate averages safely
        avg_sales_with_coupon = coupon_sales / coupon_transactions if coupon_transactions > 0 else 0.0
        avg_sales_without_coupon = no_coupon_sales / no_coupon_transactions if no_coupon_transactions > 0 else 0.0
        avg_sales_with_promo = promo_sales / promo_transactions if promo_transactions > 0 else 0.0
        avg_sales_without_promo = no_promo_sales / no_promo_transactions if no_promo_transactions > 0 else 0.0
        
        # Calculate responsiveness safely
        if avg_sales_without_coupon > 0:
            coupon_responsiveness = ((avg_sales_with_coupon - avg_sales_without_coupon) / avg_sales_without_coupon) * 100
        else:
            coupon_responsiveness = 0.0
        
        if avg_sales_without_promo > 0:
            promo_responsiveness = ((avg_sales_with_promo - avg_sales_without_promo) / avg_sales_without_promo) * 100
        else:
            promo_responsiveness = 0.0
        
        # Calculate shares
        coupon_share = (coupon_sales / total_sales * 100) if total_sales > 0 else 0.0
        promo_share = (promo_sales / total_sales * 100) if total_sales > 0 else 0.0
        
        # Calculate lift
        coupon_lift = coupon_sales - (coupon_quantity * avg_sales_without_coupon) if avg_sales_without_coupon > 0 else 0.0
        promo_lift = promo_sales - (promo_quantity * avg_sales_without_promo) if avg_sales_without_promo > 0 else 0.0
        
        # Create product name
        product_name = f"{product['brand']} {product['product_type']} {product['package_size']}".strip()
        
        # Debug info for first few products
        if i <= 3:
            print(f"  Product: {product_name}")
            print(f"  Total sales: ${total_sales:,.2f}")
            print(f"  Coupon sales: ${coupon_sales:,.2f} ({coupon_share:.1f}%)")
            print(f"  Promo sales: ${promo_sales:,.2f} ({promo_share:.1f}%)")
            print(f"  Coupon responsiveness: {coupon_responsiveness:.1f}%")
            print(f"  Promo responsiveness: {promo_responsiveness:.1f}%")
            print()
        
        results.append({
            'product_id': int(product_id),
            'product_name': product_name,
            'brand': str(product['brand']),
            'category': str(product['product_category']),
            'department': str(product['department']),
            'total_sales': total_sales,
            'total_quantity': total_quantity,
            'total_transactions': total_transactions,
            
            # Coupon metrics
            'coupon_sales': coupon_sales,
            'coupon_quantity': coupon_quantity,
            'coupon_transactions': coupon_transactions,
            'coupon_share': round(coupon_share, 2),
            'avg_sales_with_coupon': round(avg_sales_with_coupon, 2),
            'avg_sales_without_coupon': round(avg_sales_without_coupon, 2),
            'coupon_responsiveness': round(coupon_responsiveness, 2),
            'coupon_lift': round(coupon_lift, 2),
            
            # Promotion metrics
            'promo_sales': promo_sales,
            'promo_quantity': promo_quantity,
            'promo_transactions': promo_transactions,
            'promo_share': round(promo_share, 2),
            'avg_sales_with_promo': round(avg_sales_with_promo, 2),
            'avg_sales_without_promo': round(avg_sales_without_promo, 2),
            'promo_responsiveness': round(promo_responsiveness, 2),
            'promo_lift': round(promo_lift, 2),
            
            # Combined metrics
            'total_discount_sales': coupon_sales + promo_sales,
            'total_discount_share': round(coupon_share + promo_share, 2),
            'combined_lift': round(coupon_lift + promo_lift, 2)
        })
    
    # Convert to DataFrame
    results_df = pd.DataFrame(results)
    
    # Check for any remaining null values
    print("🔍 Checking for null values in results:")
    null_counts = results_df.isnull().sum()
    for col, count in null_counts.items():
        if count > 0:
            print(f"  {col}: {count} null values")
    
    if null_counts.sum() == 0:
        print("  ✅ No null values found!")
    
    print()
    
    # Export results
    results_df.to_csv('../outputs/top30_coupon_promotion_impact_fixed.csv', index=False)
    print("✅ Exported fixed results to: outputs/top30_coupon_promotion_impact_fixed.csv")
    
    # Print summary
    print("\n📈 SUMMARY STATISTICS")
    print("-" * 50)
    print(f"Total Sales (Top 30): ${results_df['total_sales'].sum():,.2f}")
    print(f"Sales with Coupons: ${results_df['coupon_sales'].sum():,.2f}")
    print(f"Sales with Promotions: ${results_df['promo_sales'].sum():,.2f}")
    print(f"Average Coupon Responsiveness: {results_df['coupon_responsiveness'].mean():.1f}%")
    print(f"Average Promotion Responsiveness: {results_df['promo_responsiveness'].mean():.1f}%")
    
    return results_df

if __name__ == "__main__":
    results = debug_coupon_analysis()

