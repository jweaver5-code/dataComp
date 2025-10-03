import pandas as pd
import numpy as np
import os

DATA_DIR = "../completejourney_py/completejourney_py/data"

def analyze_coupon_promotion_impact():
    """Analyze sales impact of coupons and promotions for top 30 products"""
    
    print("🔍 ANALYZING COUPON & PROMOTION IMPACT ON TOP 30 PRODUCTS")
    print("=" * 70)
    
    # Load data
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))
    
    # Merge transactions with products
    tx_prod = transactions.merge(products[['product_id', 'brand', 'product_category', 'product_type', 'package_size', 'department']], 
                                on='product_id', how='left')
    
    # Calculate discount flags
    tx_prod['has_coupon'] = (tx_prod['coupon_disc'] + tx_prod['coupon_match_disc']) > 0
    tx_prod['has_promo'] = tx_prod['retail_disc'] > 0
    tx_prod['has_any_discount'] = (tx_prod['retail_disc'] + tx_prod['coupon_disc'] + tx_prod['coupon_match_disc']) > 0
    
    # Get top 30 products by sales
    top_products = tx_prod.groupby('product_id').agg({
        'sales_value': 'sum',
        'quantity': 'sum',
        'brand': 'first',
        'product_category': 'first',
        'product_type': 'first',
        'package_size': 'first',
        'department': 'first'
    }).reset_index().nlargest(30, 'sales_value')
    
    print(f"📊 Analyzing top 30 products by sales value...")
    print(f"Total sales for top 30: ${top_products['sales_value'].sum():,.2f}")
    print()
    
    # Analyze each top product
    results = []
    
    for _, product in top_products.iterrows():
        product_id = product['product_id']
        product_data = tx_prod[tx_prod['product_id'] == product_id].copy()
        
        # Calculate metrics
        total_sales = product_data['sales_value'].sum()
        total_quantity = product_data['quantity'].sum()
        total_transactions = len(product_data)
        
        # With coupons
        with_coupon = product_data[product_data['has_coupon']]
        coupon_sales = with_coupon['sales_value'].sum() if len(with_coupon) > 0 else 0
        coupon_quantity = with_coupon['quantity'].sum() if len(with_coupon) > 0 else 0
        coupon_transactions = len(with_coupon)
        
        # Without coupons
        without_coupon = product_data[~product_data['has_coupon']]
        no_coupon_sales = without_coupon['sales_value'].sum() if len(without_coupon) > 0 else 0
        no_coupon_quantity = without_coupon['quantity'].sum() if len(without_coupon) > 0 else 0
        no_coupon_transactions = len(without_coupon)
        
        # With promotions
        with_promo = product_data[product_data['has_promo']]
        promo_sales = with_promo['sales_value'].sum() if len(with_promo) > 0 else 0
        promo_quantity = with_promo['quantity'].sum() if len(with_promo) > 0 else 0
        promo_transactions = len(with_promo)
        
        # Without promotions
        without_promo = product_data[~product_data['has_promo']]
        no_promo_sales = without_promo['sales_value'].sum() if len(without_promo) > 0 else 0
        no_promo_quantity = without_promo['quantity'].sum() if len(without_promo) > 0 else 0
        no_promo_transactions = len(without_promo)
        
        # Calculate averages with proper null handling
        avg_sales_with_coupon = coupon_sales / coupon_transactions if coupon_transactions > 0 else 0
        avg_sales_without_coupon = no_coupon_sales / no_coupon_transactions if no_coupon_transactions > 0 else 0
        avg_sales_with_promo = promo_sales / promo_transactions if promo_transactions > 0 else 0
        avg_sales_without_promo = no_promo_sales / no_promo_transactions if no_promo_transactions > 0 else 0
        
        # Calculate responsiveness with proper null handling
        if avg_sales_without_coupon > 0:
            coupon_responsiveness = ((avg_sales_with_coupon - avg_sales_without_coupon) / avg_sales_without_coupon * 100)
        else:
            coupon_responsiveness = 0 if avg_sales_with_coupon == 0 else 100
        
        if avg_sales_without_promo > 0:
            promo_responsiveness = ((avg_sales_with_promo - avg_sales_without_promo) / avg_sales_without_promo * 100)
        else:
            promo_responsiveness = 0 if avg_sales_with_promo == 0 else 100
        
        # Calculate share of sales
        coupon_share = (coupon_sales / total_sales * 100) if total_sales > 0 else 0
        promo_share = (promo_sales / total_sales * 100) if total_sales > 0 else 0
        
        # Calculate lift with proper handling
        if avg_sales_without_coupon > 0:
            coupon_lift = coupon_sales - (coupon_quantity * avg_sales_without_coupon)
        else:
            coupon_lift = 0
        
        if avg_sales_without_promo > 0:
            promo_lift = promo_sales - (promo_quantity * avg_sales_without_promo)
        else:
            promo_lift = 0
        
        # Handle infinity and NaN values
        coupon_responsiveness = 0 if np.isinf(coupon_responsiveness) or np.isnan(coupon_responsiveness) else coupon_responsiveness
        promo_responsiveness = 0 if np.isinf(promo_responsiveness) or np.isnan(promo_responsiveness) else promo_responsiveness
        coupon_lift = 0 if np.isinf(coupon_lift) or np.isnan(coupon_lift) else coupon_lift
        promo_lift = 0 if np.isinf(promo_lift) or np.isnan(promo_lift) else promo_lift
        
        results.append({
            'product_id': product_id,
            'product_name': f"{product['brand']} {product['product_type']} {product['package_size']}".strip(),
            'brand': product['brand'],
            'category': product['product_category'],
            'department': product['department'],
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
    
    # Sort by total sales
    results_df = results_df.sort_values('total_sales', ascending=False).reset_index(drop=True)
    
    # Print summary statistics
    print("📈 SUMMARY STATISTICS")
    print("-" * 50)
    print(f"Total Sales (Top 30): ${results_df['total_sales'].sum():,.2f}")
    print(f"Sales with Coupons: ${results_df['coupon_sales'].sum():,.2f} ({results_df['coupon_share'].mean():.1f}% avg)")
    print(f"Sales with Promotions: ${results_df['promo_sales'].sum():,.2f} ({results_df['promo_share'].mean():.1f}% avg)")
    print(f"Total Discount Sales: ${results_df['total_discount_sales'].sum():,.2f}")
    print()
    
    print("🎯 RESPONSIVENESS ANALYSIS")
    print("-" * 50)
    print(f"Average Coupon Responsiveness: {results_df['coupon_responsiveness'].mean():.1f}%")
    print(f"Average Promotion Responsiveness: {results_df['promo_responsiveness'].mean():.1f}%")
    print(f"Total Coupon Lift: ${results_df['coupon_lift'].sum():,.2f}")
    print(f"Total Promotion Lift: ${results_df['promo_lift'].sum():,.2f}")
    print(f"Combined Lift: ${results_df['combined_lift'].sum():,.2f}")
    print()
    
    # Top performers
    print("🏆 TOP 10 MOST RESPONSIVE TO COUPONS")
    print("-" * 50)
    top_coupon_responsive = results_df[results_df['coupon_responsiveness'] > 0].nlargest(10, 'coupon_responsiveness')
    for i, (_, row) in enumerate(top_coupon_responsive.iterrows(), 1):
        print(f"{i:2d}. {row['product_name'][:50]:<50} | {row['coupon_responsiveness']:6.1f}% | ${row['coupon_sales']:8,.0f}")
    print()
    
    print("🏆 TOP 10 MOST RESPONSIVE TO PROMOTIONS")
    print("-" * 50)
    top_promo_responsive = results_df[results_df['promo_responsiveness'] > 0].nlargest(10, 'promo_responsiveness')
    for i, (_, row) in enumerate(top_promo_responsive.iterrows(), 1):
        print(f"{i:2d}. {row['product_name'][:50]:<50} | {row['promo_responsiveness']:6.1f}% | ${row['promo_sales']:8,.0f}")
    print()
    
    print("💰 TOP 10 HIGHEST LIFT PRODUCTS")
    print("-" * 50)
    top_lift = results_df.nlargest(10, 'combined_lift')
    for i, (_, row) in enumerate(top_lift.iterrows(), 1):
        print(f"{i:2d}. {row['product_name'][:50]:<50} | ${row['combined_lift']:8,.0f} | C:{row['coupon_lift']:6,.0f} P:{row['promo_lift']:6,.0f}")
    print()
    
    # Export detailed results
    results_df.to_csv('../outputs/top30_coupon_promotion_impact.csv', index=False)
    print("✅ Exported detailed results to: outputs/top30_coupon_promotion_impact.csv")
    
    # Create summary for presentation
    summary_df = results_df[['product_id', 'product_name', 'brand', 'category', 'department', 
                            'total_sales', 'coupon_share', 'promo_share', 'coupon_responsiveness', 
                            'promo_responsiveness', 'coupon_lift', 'promo_lift', 'combined_lift']].copy()
    summary_df.to_csv('../outputs/top30_impact_summary.csv', index=False)
    print("✅ Exported summary to: outputs/top30_impact_summary.csv")
    
    return results_df

if __name__ == "__main__":
    results = analyze_coupon_promotion_impact()

