import pandas as pd
import os
import json

DATA_DIR = "../completejourney_py/completejourney_py/data"

def add_campaign_usage_count():
    """Add campaign usage count analysis to the dashboard"""
    
    print("Adding campaign usage count analysis...")
    
    # Load all data
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))
    campaigns = pd.read_parquet(os.path.join(DATA_DIR, "campaigns.parquet"))
    campaign_desc = pd.read_parquet(os.path.join(DATA_DIR, "campaign_descriptions.parquet"))
    coupons = pd.read_parquet(os.path.join(DATA_DIR, "coupons.parquet"))
    coupon_redemptions = pd.read_parquet(os.path.join(DATA_DIR, "coupon_redemptions.parquet"))
    
    # Merge transactions with products
    tx_prod = transactions.merge(products[['product_id', 'brand', 'product_category', 'product_type', 'package_size', 'department', 'manufacturer_id']], 
                                on='product_id', how='left')
    
    # Calculate metrics
    tx_prod['total_discount'] = tx_prod['retail_disc'] + tx_prod['coupon_disc'] + tx_prod['coupon_match_disc']
    tx_prod['profit'] = tx_prod['sales_value'] - tx_prod['total_discount']
    tx_prod['has_coupon'] = (tx_prod['coupon_disc'] + tx_prod['coupon_match_disc']) > 0
    tx_prod['has_promo'] = tx_prod['retail_disc'] > 0
    tx_prod['has_any_discount'] = tx_prod['has_coupon'] | tx_prod['has_promo']
    
    # Fill missing values
    tx_prod['brand'] = tx_prod['brand'].fillna('Unknown')
    tx_prod['product_category'] = tx_prod['product_category'].fillna('Unknown')
    tx_prod['product_type'] = tx_prod['product_type'].fillna('Unknown')
    tx_prod['package_size'] = tx_prod['package_size'].fillna('Unknown')
    tx_prod['department'] = tx_prod['department'].fillna('Unknown')
    
    # Link campaigns to transactions
    coupon_campaigns = coupon_redemptions.merge(coupons[['coupon_upc', 'product_id', 'campaign_id']], on='coupon_upc', how='left')
    if 'campaign_id_x' in coupon_campaigns.columns and 'campaign_id_y' in coupon_campaigns.columns:
        coupon_campaigns['campaign_id'] = coupon_campaigns['campaign_id_x'].fillna(coupon_campaigns['campaign_id_y'])
        coupon_campaigns = coupon_campaigns.drop(['campaign_id_x', 'campaign_id_y'], axis=1)
    
    tx_coupon = tx_prod.merge(coupon_campaigns[['household_id', 'product_id', 'campaign_id']], 
                              on=['household_id', 'product_id'], how='left')
    tx_coupon = tx_coupon.merge(campaign_desc[['campaign_id', 'campaign_type']], on='campaign_id', how='left')
    
    # Campaign usage analysis
    campaign_usage = tx_coupon[tx_coupon['campaign_id'].notna()].copy()
    
    if len(campaign_usage) > 0:
        usage_by_campaign_type = campaign_usage.groupby('campaign_type').agg({
            'household_id': 'nunique',
            'product_id': 'nunique',
            'sales_value': 'sum',
            'profit': 'sum'
        }).reset_index()
        
        # Count transactions manually
        transaction_counts = campaign_usage.groupby('campaign_type').size().reset_index()
        transaction_counts.columns = ['campaign_type', 'transaction_count']
        usage_by_campaign_type = usage_by_campaign_type.merge(transaction_counts, on='campaign_type', how='left')
        
        usage_by_campaign_type.columns = ['campaign_type', 'unique_households', 'unique_products', 'total_sales', 'total_profit', 'transaction_count']
        
        # Calculate additional metrics
        usage_by_campaign_type['avg_transactions_per_household'] = (usage_by_campaign_type['transaction_count'] / usage_by_campaign_type['unique_households']).round(2)
        usage_by_campaign_type['avg_sales_per_transaction'] = (usage_by_campaign_type['total_sales'] / usage_by_campaign_type['transaction_count']).round(2)
        usage_by_campaign_type['avg_profit_per_transaction'] = (usage_by_campaign_type['total_profit'] / usage_by_campaign_type['transaction_count']).round(2)
        
        # Get campaign counts
        campaign_counts = campaign_desc.groupby('campaign_type').size().reset_index()
        campaign_counts.columns = ['campaign_type', 'campaign_count']
        
        # Merge usage with campaign counts
        campaign_usage_analysis = usage_by_campaign_type.merge(campaign_counts, on='campaign_type', how='left')
        campaign_usage_analysis['transactions_per_campaign'] = (campaign_usage_analysis['transaction_count'] / campaign_usage_analysis['campaign_count']).round(0)
    else:
        campaign_usage_analysis = pd.DataFrame()
    
    # Basic metrics
    total_households = tx_prod['household_id'].nunique()
    total_transactions = len(tx_prod)
    total_sales = tx_prod['sales_value'].sum()
    coupon_engaged = tx_prod[tx_prod['has_coupon']]['household_id'].nunique()
    promo_engaged = tx_prod[tx_prod['has_promo']]['household_id'].nunique()
    
    # Department analysis
    department_analysis = tx_prod.groupby('department').agg({
        'sales_value': 'sum',
        'quantity': 'sum',
        'profit': 'sum',
        'household_id': 'nunique',
        'product_id': 'nunique',
        'has_coupon': 'sum',
        'has_promo': 'sum'
    }).reset_index()
    
    department_analysis['total_transactions'] = tx_prod.groupby('department').size().reset_index()[0]
    department_analysis['avg_transaction_value'] = (department_analysis['sales_value'] / department_analysis['total_transactions']).round(2)
    department_analysis['coupon_usage_rate'] = (department_analysis['has_coupon'] / department_analysis['total_transactions'] * 100).round(2)
    department_analysis['promo_usage_rate'] = (department_analysis['has_promo'] / department_analysis['total_transactions'] * 100).round(2)
    department_analysis['avg_profit_per_transaction'] = (department_analysis['profit'] / department_analysis['total_transactions']).round(2)
    
    # Get top 15 departments
    top_15_departments = department_analysis.nlargest(15, 'sales_value')
    
    # Get top 5 departments for detailed product analysis
    top_5_departments = top_15_departments.head(5)
    
    # For each top 5 department, get top 5 products
    top_products_by_department = {}
    for _, dept in top_5_departments.iterrows():
        dept_name = dept['department']
        dept_products = tx_prod[tx_prod['department'] == dept_name]
        
        product_sales = dept_products.groupby('product_id').agg({
            'sales_value': 'sum',
            'quantity': 'sum',
            'profit': 'sum',
            'brand': 'first',
            'product_category': 'first',
            'product_type': 'first',
            'package_size': 'first',
            'has_coupon': 'sum',
            'has_promo': 'sum'
        }).reset_index()
        
        product_sales['brand'] = product_sales['brand'].fillna('Unknown')
        product_sales['product_category'] = product_sales['product_category'].fillna('Unknown')
        product_sales['product_type'] = product_sales['product_type'].fillna('Unknown')
        product_sales['package_size'] = product_sales['package_size'].fillna('Unknown')
        
        top_5_products = product_sales.nlargest(5, 'sales_value')
        
        # Add product names
        top_5_products['product_name'] = top_5_products.apply(lambda row: f"{row['brand']} {row['product_type']} {row['package_size']}".strip(), axis=1)
        
        top_products_by_department[dept_name] = top_5_products.to_dict('records')
    
    # Campaign types basic info
    campaign_desc["start_date"] = pd.to_datetime(campaign_desc["start_date"]) 
    campaign_desc["end_date"] = pd.to_datetime(campaign_desc["end_date"]) 
    campaign_desc["duration_days"] = (campaign_desc["end_date"] - campaign_desc["start_date"]).dt.days
    
    campaign_types = campaign_desc.groupby("campaign_type").agg({
        'campaign_id': 'count',
        'duration_days': ['mean', 'min', 'max']
    }).round(1)
    campaign_types.columns = ['count', 'avg_duration', 'min_duration', 'max_duration']
    campaign_types = campaign_types.reset_index()
    
    # Product analysis (top 20 for before/after)
    product_sales = tx_prod.groupby('product_id').agg({
        'sales_value': 'sum',
        'quantity': 'sum',
        'brand': 'first',
        'product_category': 'first',
        'product_type': 'first',
        'package_size': 'first',
        'department': 'first',
        'has_coupon': 'sum',
        'has_promo': 'sum'
    }).reset_index()
    
    top_20_products = product_sales.nlargest(20, 'sales_value')
    
    # Before/after analysis
    before_after_analysis = []
    for _, product in top_20_products.iterrows():
        product_id = product['product_id']
        product_data = tx_prod[tx_prod['product_id'] == product_id].copy()
        
        without_discount = product_data[~product_data['has_any_discount']]
        with_discount = product_data[product_data['has_any_discount']]
        
        baseline_sales = float(without_discount['sales_value'].sum()) if len(without_discount) > 0 else 0.0
        promotional_sales = float(with_discount['sales_value'].sum()) if len(with_discount) > 0 else 0.0
        total_sales = baseline_sales + promotional_sales
        
        product_name = f"{product['brand']} {product['product_type']} {product['package_size']}".strip()
        
        before_after_analysis.append({
            'product_id': int(product_id),
            'product_name': product_name,
            'department': str(product['department']),
            'baseline_sales': baseline_sales,
            'promotional_sales': promotional_sales,
            'total_sales': total_sales,
            'baseline_share': round(baseline_sales / total_sales * 100, 2) if total_sales > 0 else 0.0,
            'promotional_share': round(promotional_sales / total_sales * 100, 2) if total_sales > 0 else 0.0
        })
    
    # Create dashboard data
    dashboard_data = {
        'engagement_data': {
            'total_households': total_households,
            'coupon_engaged': coupon_engaged,
            'promo_engaged': promo_engaged,
            'coupon_engagement_rate': round(coupon_engaged / total_households * 100, 2),
            'promo_engagement_rate': round(promo_engaged / total_households * 100, 2)
        },
        'campaign_usage_analysis': campaign_usage_analysis.to_dict('records') if len(campaign_usage_analysis) > 0 else [],
        'campaign_performance': campaign_usage_analysis.to_dict('records') if len(campaign_usage_analysis) > 0 else [],
        'campaign_types': campaign_types.to_dict('records'),
        'top_15_departments': top_15_departments.to_dict('records'),
        'top_products_by_department': top_products_by_department,
        'before_after_data': before_after_analysis,
        'before_after_summary': {
            'total_baseline_sales': sum(p['baseline_sales'] for p in before_after_analysis),
            'total_promotional_sales': sum(p['promotional_sales'] for p in before_after_analysis),
            'total_sales': sum(p['total_sales'] for p in before_after_analysis),
            'baseline_share': round(sum(p['baseline_sales'] for p in before_after_analysis) / sum(p['total_sales'] for p in before_after_analysis) * 100, 2),
            'promotional_share': round(sum(p['promotional_sales'] for p in before_after_analysis) / sum(p['total_sales'] for p in before_after_analysis) * 100, 2)
        }
    }
    
    # Create enhanced HTML
    html_content = f"""<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Complete Journey Analytics Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet" />
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" />
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        .metric-card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 20px;
        }}
        .chart-container {{
            background: white;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        .table-responsive {{
            background: white;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        .section-title {{
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
            margin-bottom: 30px;
        }}
    </style>
</head>
<body>
    <div class="container-fluid py-4">
        <h1 class="text-center mb-5">Complete Journey Analytics Dashboard</h1>
        
        <!-- Engagement Analysis -->
        <div class="row mb-5">
            <div class="col-12">
                <h2 class="section-title">Household Engagement Analysis</h2>
            </div>
            <div class="col-md-4">
                <div class="metric-card text-center">
                    <h3 id="totalHouseholds">-</h3>
                    <p>Total Households</p>
                </div>
            </div>
            <div class="col-md-4">
                <div class="metric-card text-center">
                    <h3 id="couponEngagement">-</h3>
                    <p>Coupon Engagement Rate</p>
                </div>
            </div>
            <div class="col-md-4">
                <div class="metric-card text-center">
                    <h3 id="promoEngagement">-</h3>
                    <p>Promotion Engagement Rate</p>
                </div>
            </div>
        </div>
        
        <!-- Campaign Usage Analysis -->
        <div class="row mb-5">
            <div class="col-12">
                <h2 class="section-title">Campaign Usage Analysis</h2>
            </div>
            
            <!-- Campaign Usage Chart -->
            <div class="col-md-6">
                <div class="chart-container">
                    <h4>Campaign Usage by Transaction Count</h4>
                    <canvas id="campaignUsageChart"></canvas>
                </div>
            </div>
            
            <!-- Campaign Usage Table -->
            <div class="col-md-6">
                <div class="table-responsive">
                    <h4>Campaign Usage Metrics</h4>
                    <div class="table-responsive">
                        <table class="table table-striped" id="campaignUsageTable">
                            <thead>
                                <tr>
                                    <th>Campaign Type</th>
                                    <th>Times Used</th>
                                    <th>Unique Households</th>
                                    <th>Unique Products</th>
                                    <th>Avg per Household</th>
                                </tr>
                            </thead>
                            <tbody id="campaignUsageTableBody">
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Campaign Performance Analysis -->
        <div class="row mb-5">
            <div class="col-12">
                <h2 class="section-title">Campaign Performance Analysis</h2>
            </div>
            
            <!-- Campaign Sales & Profits Chart -->
            <div class="col-md-6">
                <div class="chart-container">
                    <h4>Total Sales by Campaign Type</h4>
                    <canvas id="campaignSalesChart"></canvas>
                </div>
            </div>
            
            <!-- Campaign Profits Chart -->
            <div class="col-md-6">
                <div class="chart-container">
                    <h4>Total Profits by Campaign Type</h4>
                    <canvas id="campaignProfitsChart"></canvas>
                </div>
            </div>
            
            <!-- Campaign Performance Table -->
            <div class="col-12">
                <div class="table-responsive">
                    <h4>Campaign Performance Metrics</h4>
                    <div class="table-responsive">
                        <table class="table table-striped" id="campaignPerformanceTable">
                            <thead>
                                <tr>
                                    <th>Campaign Type</th>
                                    <th>Total Sales</th>
                                    <th>Total Profit</th>
                                    <th>Sales per Campaign</th>
                                    <th>Profit per Campaign</th>
                                    <th>Unique Households</th>
                                    <th>Unique Products</th>
                                </tr>
                            </thead>
                            <tbody id="campaignPerformanceTableBody">
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Department Analysis -->
        <div class="row mb-5">
            <div class="col-12">
                <h2 class="section-title">Top 15 Departments Analysis</h2>
            </div>
            <div class="col-12">
                <div class="chart-container">
                    <h4>Top 15 Departments by Sales</h4>
                    <canvas id="departmentChart"></canvas>
                </div>
            </div>
            <div class="col-12">
                <div class="table-responsive">
                    <h4>Top 15 Departments - Detailed Metrics</h4>
                    <div class="table-responsive">
                        <table class="table table-striped" id="departmentTable">
                            <thead>
                                <tr>
                                    <th>Department</th>
                                    <th>Total Sales</th>
                                    <th>Total Profit</th>
                                    <th>Unique Households</th>
                                    <th>Unique Products</th>
                                    <th>Coupon Usage Rate</th>
                                    <th>Promo Usage Rate</th>
                                </tr>
                            </thead>
                            <tbody id="departmentTableBody">
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Top Products by Department -->
        <div class="row mb-5">
            <div class="col-12">
                <h2 class="section-title">Top 5 Products by Top 5 Departments</h2>
            </div>
            <div class="col-12">
                <div class="table-responsive">
                    <h4>Top 5 Products in Each Top 5 Department</h4>
                    <div class="table-responsive">
                        <table class="table table-striped" id="topProductsTable">
                            <thead>
                                <tr>
                                    <th>Department</th>
                                    <th>Product Name</th>
                                    <th>Brand</th>
                                    <th>Category</th>
                                    <th>Total Sales</th>
                                    <th>Total Profit</th>
                                    <th>Coupon Usage</th>
                                    <th>Promo Usage</th>
                                </tr>
                            </thead>
                            <tbody id="topProductsTableBody">
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Before/After Sales Analysis -->
        <div class="row mb-5">
            <div class="col-12">
                <h2 class="section-title">Top 20 Products: Sales Before vs After Coupons & Promotions</h2>
            </div>
            
            <div class="col-md-3">
                <div class="metric-card text-center">
                    <h3 id="baselineSales">-</h3>
                    <p>Baseline Sales<br>(No Discount)</p>
                </div>
            </div>
            <div class="col-md-3">
                <div class="metric-card text-center">
                    <h3 id="promotionalSales">-</h3>
                    <p>Promotional Sales<br>(With Discount)</p>
                </div>
            </div>
            <div class="col-md-3">
                <div class="metric-card text-center">
                    <h3 id="promotionalShare">-</h3>
                    <p>Promotional Share<br>of Total Sales</p>
                </div>
            </div>
            <div class="col-md-3">
                <div class="metric-card text-center">
                    <h3 id="totalProducts">-</h3>
                    <p>Total Products<br>Analyzed</p>
                </div>
            </div>
            
            <div class="col-12">
                <div class="chart-container">
                    <h4>Top 20 Products: Baseline vs Promotional Sales</h4>
                    <canvas id="beforeAfterChart"></canvas>
                </div>
            </div>
            
            <div class="col-12">
                <div class="chart-container">
                    <h4>Promotional Share by Product</h4>
                    <canvas id="promotionalShareChart"></canvas>
                </div>
            </div>
        </div>
    </div>

    <script>
        const dashboardData = {json.dumps(dashboard_data)};
        
        document.addEventListener('DOMContentLoaded', function() {{
            initializeCharts();
            populateMetrics();
            populateTables();
        }});
        
        function initializeCharts() {{
            // Campaign Usage Chart
            const campaignUsageCtx = document.getElementById('campaignUsageChart').getContext('2d');
            new Chart(campaignUsageCtx, {{
                type: 'bar',
                data: {{
                    labels: dashboardData.campaign_usage_analysis.map(c => c.campaign_type),
                    datasets: [{{
                        label: 'Times Used (Transactions)',
                        data: dashboardData.campaign_usage_analysis.map(c => c.transaction_count),
                        backgroundColor: 'rgba(75, 192, 192, 0.8)',
                        borderColor: 'rgba(75, 192, 192, 1)',
                        borderWidth: 1
                    }}]
                }},
                options: {{
                    responsive: true,
                    scales: {{
                        y: {{
                            beginAtZero: true
                        }}
                    }}
                }}
            }});
            
            // Campaign Sales Chart
            const campaignSalesCtx = document.getElementById('campaignSalesChart').getContext('2d');
            new Chart(campaignSalesCtx, {{
                type: 'bar',
                data: {{
                    labels: dashboardData.campaign_performance.map(c => c.campaign_type),
                    datasets: [{{
                        label: 'Total Sales ($)',
                        data: dashboardData.campaign_performance.map(c => c.total_sales),
                        backgroundColor: 'rgba(54, 162, 235, 0.8)',
                        borderColor: 'rgba(54, 162, 235, 1)',
                        borderWidth: 1
                    }}]
                }},
                options: {{
                    responsive: true,
                    scales: {{
                        y: {{
                            beginAtZero: true
                        }}
                    }}
                }}
            }});
            
            // Campaign Profits Chart
            const campaignProfitsCtx = document.getElementById('campaignProfitsChart').getContext('2d');
            new Chart(campaignProfitsCtx, {{
                type: 'bar',
                data: {{
                    labels: dashboardData.campaign_performance.map(c => c.campaign_type),
                    datasets: [{{
                        label: 'Total Profit ($)',
                        data: dashboardData.campaign_performance.map(c => c.total_profit),
                        backgroundColor: 'rgba(255, 99, 132, 0.8)',
                        borderColor: 'rgba(255, 99, 132, 1)',
                        borderWidth: 1
                    }}]
                }},
                options: {{
                    responsive: true,
                    scales: {{
                        y: {{
                            beginAtZero: true
                        }}
                    }}
                }}
            }});
            
            // Department Chart
            const departmentCtx = document.getElementById('departmentChart').getContext('2d');
            new Chart(departmentCtx, {{
                type: 'bar',
                data: {{
                    labels: dashboardData.top_15_departments.map(d => d.department),
                    datasets: [{{
                        label: 'Total Sales ($)',
                        data: dashboardData.top_15_departments.map(d => d.sales_value),
                        backgroundColor: 'rgba(75, 192, 192, 0.8)',
                        borderColor: 'rgba(75, 192, 192, 1)',
                        borderWidth: 1
                    }}]
                }},
                options: {{
                    responsive: true,
                    scales: {{
                        y: {{
                            beginAtZero: true
                        }}
                    }},
                    plugins: {{
                        legend: {{
                            display: false
                        }}
                    }}
                }}
            }});
            
            // Before vs After Chart
            const beforeAfterCtx = document.getElementById('beforeAfterChart').getContext('2d');
            new Chart(beforeAfterCtx, {{
                type: 'bar',
                data: {{
                    labels: dashboardData.before_after_data.map(p => p.product_name.length > 25 ? p.product_name.substring(0, 25) + '...' : p.product_name),
                    datasets: [{{
                        label: 'Baseline Sales (No Discount)',
                        data: dashboardData.before_after_data.map(p => p.baseline_sales),
                        backgroundColor: 'rgba(54, 162, 235, 0.8)',
                        borderColor: 'rgba(54, 162, 235, 1)',
                        borderWidth: 1
                    }}, {{
                        label: 'Promotional Sales (With Discount)',
                        data: dashboardData.before_after_data.map(p => p.promotional_sales),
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
                    labels: dashboardData.before_after_data.map(p => p.product_name.length > 20 ? p.product_name.substring(0, 20) + '...' : p.product_name),
                    datasets: [{{
                        label: 'Promotional Share (%)',
                        data: dashboardData.before_after_data.map(p => p.promotional_share),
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
        }}
        
        function populateMetrics() {{
            document.getElementById('totalHouseholds').textContent = dashboardData.engagement_data.total_households.toLocaleString();
            document.getElementById('couponEngagement').textContent = dashboardData.engagement_data.coupon_engagement_rate + '%';
            document.getElementById('promoEngagement').textContent = dashboardData.engagement_data.promo_engagement_rate + '%';
            
            document.getElementById('baselineSales').textContent = '$' + dashboardData.before_after_summary.total_baseline_sales.toLocaleString();
            document.getElementById('promotionalSales').textContent = '$' + dashboardData.before_after_summary.total_promotional_sales.toLocaleString();
            document.getElementById('promotionalShare').textContent = dashboardData.before_after_summary.promotional_share + '%';
            document.getElementById('totalProducts').textContent = dashboardData.before_after_data.length;
        }}
        
        function populateTables() {{
            // Campaign Usage table
            const campaignUsageTbody = document.getElementById('campaignUsageTableBody');
            campaignUsageTbody.innerHTML = '';
            dashboardData.campaign_usage_analysis.forEach(campaign => {{
                const row = campaignUsageTbody.insertRow();
                row.innerHTML = `
                    <td>${{campaign.campaign_type}}</td>
                    <td>${{campaign.transaction_count.toLocaleString()}}</td>
                    <td>${{campaign.unique_households.toLocaleString()}}</td>
                    <td>${{campaign.unique_products.toLocaleString()}}</td>
                    <td>${{campaign.avg_transactions_per_household}}</td>
                `;
            }});
            
            // Campaign Performance table
            const campaignTbody = document.getElementById('campaignPerformanceTableBody');
            campaignTbody.innerHTML = '';
            dashboardData.campaign_performance.forEach(campaign => {{
                const row = campaignTbody.insertRow();
                row.innerHTML = `
                    <td>${{campaign.campaign_type}}</td>
                    <td>$${{campaign.total_sales.toLocaleString()}}</td>
                    <td>$${{campaign.total_profit.toLocaleString()}}</td>
                    <td>$${{campaign.sales_per_campaign.toLocaleString()}}</td>
                    <td>$${{campaign.profit_per_campaign.toLocaleString()}}</td>
                    <td>${{campaign.unique_households.toLocaleString()}}</td>
                    <td>${{campaign.unique_products.toLocaleString()}}</td>
                `;
            }});
            
            // Department table
            const deptTbody = document.getElementById('departmentTableBody');
            deptTbody.innerHTML = '';
            dashboardData.top_15_departments.forEach(dept => {{
                const row = deptTbody.insertRow();
                row.innerHTML = `
                    <td>${{dept.department}}</td>
                    <td>$${{dept.sales_value.toLocaleString()}}</td>
                    <td>$${{dept.profit.toLocaleString()}}</td>
                    <td>${{dept.household_id.toLocaleString()}}</td>
                    <td>${{dept.product_id.toLocaleString()}}</td>
                    <td>${{dept.coupon_usage_rate}}%</td>
                    <td>${{dept.promo_usage_rate}}%</td>
                `;
            }});
            
            // Top products table
            const productsTbody = document.getElementById('topProductsTableBody');
            productsTbody.innerHTML = '';
            Object.keys(dashboardData.top_products_by_department).forEach(deptName => {{
                const products = dashboardData.top_products_by_department[deptName];
                products.forEach(product => {{
                    const row = productsTbody.insertRow();
                    row.innerHTML = `
                        <td>${{deptName}}</td>
                        <td>${{product.product_name}}</td>
                        <td>${{product.brand}}</td>
                        <td>${{product.product_category}}</td>
                        <td>$${{product.sales_value.toLocaleString()}}</td>
                        <td>$${{product.profit.toLocaleString()}}</td>
                        <td>${{product.has_coupon}}</td>
                        <td>${{product.has_promo}}</td>
                    `;
                }});
            }});
        }}
    </script>
</body>
</html>"""
    
    # Write the enhanced file
    with open('../index.html', 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print("Dashboard enhanced with campaign usage count analysis!")
    if len(campaign_usage_analysis) > 0:
        print("Campaign usage data:")
        for _, campaign in campaign_usage_analysis.iterrows():
            print(f"  {campaign['campaign_type']}: {campaign['transaction_count']} times used")

if __name__ == "__main__":
    add_campaign_usage_count()
