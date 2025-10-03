import pandas as pd
import os
import json

DATA_DIR = "../completejourney_py/completejourney_py/data"

def create_before_after_visualization():
    """Create before/after sales visualization and update index.html"""
    
    print("Creating before/after sales visualization...")
    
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
    
    # Analyze each top 20 product
    before_after_analysis = []
    
    for i, (_, product) in enumerate(top_20_products.iterrows(), 1):
        product_id = product['product_id']
        product_data = tx_prod[tx_prod['product_id'] == product_id].copy()
        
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
        
        # Calculate lift metrics
        if baseline_avg_transaction > 0 and promotional_quantity > 0:
            expected_promotional_sales = promotional_quantity * baseline_avg_transaction
            sales_lift = expected_promotional_sales - promotional_sales
            sales_lift_percent = (sales_lift / expected_promotional_sales * 100) if expected_promotional_sales > 0 else 0.0
        else:
            sales_lift = 0.0
            sales_lift_percent = 0.0
        
        # Calculate discount rates
        promotional_discount_rate = (with_discount['retail_disc'].sum() + with_discount['coupon_disc'].sum() + with_discount['coupon_match_disc'].sum()) / promotional_sales * 100 if promotional_sales > 0 else 0.0
        
        # Create product name
        product_name = f"{product['brand']} {product['product_type']} {product['package_size']}".strip()
        
        before_after_analysis.append({
            'product_id': int(product_id),
            'product_name': product_name,
            'brand': str(product['brand']),
            'category': str(product['product_category']),
            'department': str(product['department']),
            'baseline_sales': baseline_sales,
            'promotional_sales': promotional_sales,
            'total_sales': total_sales,
            'baseline_share': round(baseline_sales / total_sales * 100, 2) if total_sales > 0 else 0.0,
            'promotional_share': round(promotional_sales / total_sales * 100, 2) if total_sales > 0 else 0.0,
            'sales_lift': round(sales_lift, 2),
            'sales_lift_percent': round(sales_lift_percent, 2),
            'promotional_discount_rate': round(promotional_discount_rate, 2)
        })
    
    # Calculate summary statistics
    total_baseline_sales = sum(p['baseline_sales'] for p in before_after_analysis)
    total_promotional_sales = sum(p['promotional_sales'] for p in before_after_analysis)
    total_sales = total_baseline_sales + total_promotional_sales
    
    summary_stats = {
        'total_baseline_sales': total_baseline_sales,
        'total_promotional_sales': total_promotional_sales,
        'total_sales': total_sales,
        'baseline_share': round(total_baseline_sales / total_sales * 100, 2),
        'promotional_share': round(total_promotional_sales / total_sales * 100, 2),
        'total_lift': round(sum(p['sales_lift'] for p in before_after_analysis), 2),
        'avg_lift_percent': round(sum(p['sales_lift_percent'] for p in before_after_analysis) / len(before_after_analysis), 2),
        'avg_promotional_discount': round(sum(p['promotional_discount_rate'] for p in before_after_analysis) / len(before_after_analysis), 2)
    }
    
    print(f"Summary: ${total_baseline_sales:,.2f} baseline, ${total_promotional_sales:,.2f} promotional")
    print(f"Promotional share: {summary_stats['promotional_share']}%")
    print(f"Average lift: {summary_stats['avg_lift_percent']}%")
    
    # Create the visualization HTML section
    visualization_html = f"""
        <!-- Before/After Sales Analysis Section -->
        <div class="row mb-5">
            <div class="col-12">
                <h2 class="section-title">Top 20 Products: Sales Before vs After Coupons & Promotions</h2>
            </div>
            
            <!-- Summary Cards -->
            <div class="col-md-3">
                <div class="metric-card text-center">
                    <h3>${total_baseline_sales:,.0f}</h3>
                    <p>Baseline Sales<br>(No Discount)</p>
                </div>
            </div>
            <div class="col-md-3">
                <div class="metric-card text-center">
                    <h3>${total_promotional_sales:,.0f}</h3>
                    <p>Promotional Sales<br>(With Discount)</p>
                </div>
            </div>
            <div class="col-md-3">
                <div class="metric-card text-center">
                    <h3>{summary_stats['promotional_share']}%</h3>
                    <p>Promotional Share<br>of Total Sales</p>
                </div>
            </div>
            <div class="col-md-3">
                <div class="metric-card text-center">
                    <h3>{summary_stats['avg_lift_percent']}%</h3>
                    <p>Average Lift<br>from Discounts</p>
                </div>
            </div>
            
            <!-- Before vs After Chart -->
            <div class="col-12">
                <div class="chart-container">
                    <h4>Top 20 Products: Baseline vs Promotional Sales</h4>
                    <canvas id="beforeAfterChart"></canvas>
                </div>
            </div>
            
            <!-- Promotional Share by Product -->
            <div class="col-12">
                <div class="chart-container">
                    <h4>Promotional Share by Product (Top 20)</h4>
                    <canvas id="promotionalShareChart"></canvas>
                </div>
            </div>
            
            <!-- Detailed Table -->
            <div class="col-12">
                <div class="table-responsive">
                    <h4>Detailed Before/After Analysis</h4>
                    <div class="table-responsive">
                        <table class="table table-striped" id="beforeAfterTable">
                            <thead>
                                <tr>
                                    <th>Product Name</th>
                                    <th>Department</th>
                                    <th>Baseline Sales</th>
                                    <th>Promotional Sales</th>
                                    <th>Total Sales</th>
                                    <th>Promotional Share</th>
                                    <th>Sales Lift</th>
                                    <th>Avg Discount</th>
                                </tr>
                            </thead>
                            <tbody id="beforeAfterTableBody">
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>
    """
    
    # Create JavaScript for the charts
    chart_js = f"""
        // Before/After Sales Data
        const beforeAfterData = {json.dumps(before_after_analysis)};
        const beforeAfterSummary = {json.dumps(summary_stats)};
        
        // Initialize before/after charts
        function initializeBeforeAfterCharts() {{
            // Before vs After Chart
            const beforeAfterCtx = document.getElementById('beforeAfterChart').getContext('2d');
            new Chart(beforeAfterCtx, {{
                type: 'bar',
                data: {{
                    labels: beforeAfterData.map(p => p.product_name.length > 25 ? p.product_name.substring(0, 25) + '...' : p.product_name),
                    datasets: [{{
                        label: 'Baseline Sales (No Discount)',
                        data: beforeAfterData.map(p => p.baseline_sales),
                        backgroundColor: 'rgba(54, 162, 235, 0.8)',
                        borderColor: 'rgba(54, 162, 235, 1)',
                        borderWidth: 1
                    }}, {{
                        label: 'Promotional Sales (With Discount)',
                        data: beforeAfterData.map(p => p.promotional_sales),
                        backgroundColor: 'rgba(255, 99, 132, 0.8)',
                        borderColor: 'rgba(255, 99, 132, 1)',
                        borderWidth: 1
                    }}]
                }},
                options: {{
                    responsive: true,
                    scales: {{
                        y: {{
                            beginAtZero: true,
                            stacked: false
                        }}
                    }},
                    plugins: {{
                        legend: {{
                            position: 'top'
                        }}
                    }}
                }}
            }});
            
            // Promotional Share Chart
            const promotionalShareCtx = document.getElementById('promotionalShareChart').getContext('2d');
            new Chart(promotionalShareCtx, {{
                type: 'bar',
                data: {{
                    labels: beforeAfterData.map(p => p.product_name.length > 20 ? p.product_name.substring(0, 20) + '...' : p.product_name),
                    datasets: [{{
                        label: 'Promotional Share (%)',
                        data: beforeAfterData.map(p => p.promotional_share),
                        backgroundColor: 'rgba(75, 192, 192, 0.8)',
                        borderColor: 'rgba(75, 192, 192, 1)',
                        borderWidth: 1
                    }}]
                }},
                options: {{
                    responsive: true,
                    scales: {{
                        y: {{
                            beginAtZero: true,
                            max: 100
                        }}
                    }},
                    plugins: {{
                        legend: {{
                            display: false
                        }}
                    }}
                }}
            }});
            
            // Populate table
            const tbody = document.getElementById('beforeAfterTableBody');
            tbody.innerHTML = '';
            beforeAfterData.forEach(product => {{
                const row = tbody.insertRow();
                row.innerHTML = `
                    <td>${{product.product_name}}</td>
                    <td>${{product.department}}</td>
                    <td>$${{product.baseline_sales.toLocaleString()}}</td>
                    <td>$${{product.promotional_sales.toLocaleString()}}</td>
                    <td>$${{product.total_sales.toLocaleString()}}</td>
                    <td>${{product.promotional_share}}%</td>
                    <td>$${{product.sales_lift.toLocaleString()}}</td>
                    <td>${{product.promotional_discount_rate}}%</td>
                `;
            }});
        }}
    """
    
    # Export the data
    os.makedirs('../outputs', exist_ok=True)
    with open('../outputs/before_after_visualization_data.json', 'w') as f:
        json.dump({
            'summary_stats': summary_stats,
            'products': before_after_analysis
        }, f, indent=2)
    
    print("Created before/after visualization data")
    return visualization_html, chart_js

if __name__ == "__main__":
    create_before_after_visualization()
