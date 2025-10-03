import pandas as pd
import os
import json
import numpy as np

DATA_DIR = "../completejourney_py/completejourney_py/data"

def create_final_comprehensive_dashboard():
    """Create the final comprehensive dashboard with all analysis including enhanced campaign data"""
    
    print("Creating Final Comprehensive Dashboard with Enhanced Campaign Analysis...")
    
    # Load all data
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))
    campaigns = pd.read_parquet(os.path.join(DATA_DIR, "campaigns.parquet"))
    campaign_desc = pd.read_parquet(os.path.join(DATA_DIR, "campaign_descriptions.parquet"))
    coupons = pd.read_parquet(os.path.join(DATA_DIR, "coupons.parquet"))
    coupon_redemptions = pd.read_parquet(os.path.join(DATA_DIR, "coupon_redemptions.parquet"))
    promotions = pd.read_parquet(os.path.join(DATA_DIR, "promotions.parquet"))
    
    print("Data loaded successfully")
    
    # Merge transactions with products
    tx_prod = transactions.merge(products[['product_id', 'brand', 'product_category', 'product_type', 'package_size', 'department', 'manufacturer_id']], 
                                on='product_id', how='left')
    
    # Calculate profit and discount flags
    tx_prod['total_discount'] = tx_prod['retail_disc'] + tx_prod['coupon_disc'] + tx_prod['coupon_match_disc']
    tx_prod['profit'] = tx_prod['sales_value'] - tx_prod['total_discount']
    tx_prod['has_coupon'] = (tx_prod['coupon_disc'] + tx_prod['coupon_match_disc']) > 0
    tx_prod['has_promo'] = tx_prod['retail_disc'] > 0
    
    # Link campaigns to transactions
    coupon_campaigns = coupon_redemptions.merge(coupons[['coupon_upc', 'product_id', 'campaign_id']], on='coupon_upc', how='left')
    if 'campaign_id_x' in coupon_campaigns.columns and 'campaign_id_y' in coupon_campaigns.columns:
        coupon_campaigns['campaign_id'] = coupon_campaigns['campaign_id_x'].fillna(coupon_campaigns['campaign_id_y'])
        coupon_campaigns = coupon_campaigns.drop(['campaign_id_x', 'campaign_id_y'], axis=1)
    
    tx_coupon = tx_prod.merge(coupon_campaigns[['household_id', 'product_id', 'campaign_id']], 
                              on=['household_id', 'product_id'], how='left')
    tx_coupon = tx_coupon.merge(campaign_desc[['campaign_id', 'campaign_type']], on='campaign_id', how='left')
    
    # 1. CAMPAIGN ANALYSIS WITH PROFIT & RESPONSIVENESS
    print("Analyzing campaigns with profit and responsiveness...")
    
    # Campaign durations
    campaign_desc["start_date"] = pd.to_datetime(campaign_desc["start_date"]) 
    campaign_desc["end_date"] = pd.to_datetime(campaign_desc["end_date"]) 
    campaign_desc["duration_days"] = (campaign_desc["end_date"] - campaign_desc["start_date"]).dt.days
    
    campaign_types = campaign_desc.groupby("campaign_type").agg({
        'campaign_id': 'count',
        'duration_days': ['mean', 'min', 'max']
    }).round(1)
    campaign_types.columns = ['count', 'avg_duration', 'min_duration', 'max_duration']
    campaign_types = campaign_types.reset_index()
    
    # Campaign performance
    campaign_tx = tx_coupon[tx_coupon['campaign_id'].notna()].copy()
    
    if len(campaign_tx) > 0:
        campaign_performance = campaign_tx.groupby('campaign_type').agg({
            'sales_value': ['sum', 'mean', 'count'],
            'profit': ['sum', 'mean'],
            'quantity': 'sum',
            'household_id': 'nunique',
            'product_id': 'nunique',
            'has_coupon': 'sum',
            'has_promo': 'sum'
        }).round(2)
        
        campaign_performance.columns = ['_'.join(col).strip() for col in campaign_performance.columns]
        campaign_performance = campaign_performance.reset_index()
        
        # Calculate additional metrics
        campaign_performance['total_transactions'] = campaign_performance['sales_value_count']
        campaign_performance['total_sales'] = campaign_performance['sales_value_sum']
        campaign_performance['total_profit'] = campaign_performance['profit_sum']
        campaign_performance['avg_transaction_value'] = campaign_performance['sales_value_mean']
        campaign_performance['avg_profit_per_transaction'] = campaign_performance['profit_mean']
        campaign_performance['unique_households'] = campaign_performance['household_id_nunique']
        campaign_performance['unique_products'] = campaign_performance['product_id_nunique']
        campaign_performance['coupon_usage_rate'] = (campaign_performance['has_coupon_sum'] / campaign_performance['total_transactions'] * 100).round(2)
        campaign_performance['promo_usage_rate'] = (campaign_performance['has_promo_sum'] / campaign_performance['total_transactions'] * 100).round(2)
        
        # Calculate responsiveness
        responsiveness_data = []
        for campaign_type in campaign_performance['campaign_type']:
            campaign_tx_type = campaign_tx[campaign_tx['campaign_type'] == campaign_type]
            non_campaign_tx = tx_coupon[
                (tx_coupon['product_id'].isin(campaign_tx_type['product_id'].unique())) &
                (tx_coupon['campaign_id'].isna())
            ]
            
            if len(non_campaign_tx) > 0:
                campaign_avg_sales = campaign_tx_type['sales_value'].mean()
                campaign_avg_profit = campaign_tx_type['profit'].mean()
                campaign_avg_quantity = campaign_tx_type['quantity'].mean()
                
                non_campaign_avg_sales = non_campaign_tx['sales_value'].mean()
                non_campaign_avg_profit = non_campaign_tx['profit'].mean()
                non_campaign_avg_quantity = non_campaign_tx['quantity'].mean()
                
                sales_responsiveness = ((campaign_avg_sales - non_campaign_avg_sales) / non_campaign_avg_sales * 100) if non_campaign_avg_sales > 0 else 0
                profit_responsiveness = ((campaign_avg_profit - non_campaign_avg_profit) / non_campaign_avg_profit * 100) if non_campaign_avg_profit > 0 else 0
                quantity_responsiveness = ((campaign_avg_quantity - non_campaign_avg_quantity) / non_campaign_avg_quantity * 100) if non_campaign_avg_quantity > 0 else 0
                
                responsiveness_data.append({
                    'campaign_type': campaign_type,
                    'sales_responsiveness': round(sales_responsiveness, 2),
                    'profit_responsiveness': round(profit_responsiveness, 2),
                    'quantity_responsiveness': round(quantity_responsiveness, 2)
                })
        
        responsiveness_df = pd.DataFrame(responsiveness_data)
        campaign_performance = campaign_performance.merge(responsiveness_df, on='campaign_type', how='left')
    
    # 2. HOUSEHOLD ENGAGEMENT ANALYSIS
    print("Analyzing household engagement...")
    
    total_households = tx_prod['household_id'].nunique()
    coupon_engaged_households = tx_prod[tx_prod['has_coupon']]['household_id'].nunique()
    promo_engaged_households = tx_prod[tx_prod['has_promo']]['household_id'].nunique()
    
    engagement_data = {
        'total_households': total_households,
        'coupon_engaged': coupon_engaged_households,
        'promo_engaged': promo_engaged_households,
        'coupon_engagement_rate': round(coupon_engaged_households / total_households * 100, 2),
        'promo_engagement_rate': round(promo_engaged_households / total_households * 100, 2)
    }
    
    # 3. PRODUCT RESPONSIVENESS ANALYSIS
    print("Analyzing product responsiveness...")
    
    # Top 30 products by sales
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
    
    product_sales['brand'] = product_sales['brand'].fillna('Unknown')
    product_sales['product_category'] = product_sales['product_category'].fillna('Unknown')
    product_sales['product_type'] = product_sales['product_type'].fillna('Unknown')
    product_sales['package_size'] = product_sales['package_size'].fillna('Unknown')
    product_sales['department'] = product_sales['department'].fillna('Unknown')
    
    top_products = product_sales.nlargest(30, 'sales_value')
    
    # Calculate responsiveness for top products
    product_responsiveness = []
    for _, product in top_products.iterrows():
        product_id = product['product_id']
        product_data = tx_prod[tx_prod['product_id'] == product_id].copy()
        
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
        
        # Create product name
        product_name = f"{product['brand']} {product['product_type']} {product['package_size']}".strip()
        
        product_responsiveness.append({
            'product_id': int(product_id),
            'product_name': product_name,
            'brand': str(product['brand']),
            'category': str(product['product_category']),
            'department': str(product['department']),
            'total_sales': total_sales,
            'total_quantity': total_quantity,
            'total_transactions': total_transactions,
            'coupon_sales': coupon_sales,
            'coupon_quantity': coupon_quantity,
            'coupon_transactions': coupon_transactions,
            'coupon_share': round(coupon_share, 2),
            'coupon_responsiveness': round(coupon_responsiveness, 2),
            'promo_sales': promo_sales,
            'promo_quantity': promo_quantity,
            'promo_transactions': promo_transactions,
            'promo_share': round(promo_share, 2),
            'promo_responsiveness': round(promo_responsiveness, 2),
            'combined_responsiveness': round(coupon_responsiveness + promo_responsiveness, 2)
        })
    
    product_responsiveness_df = pd.DataFrame(product_responsiveness)
    
    # 4. MANUFACTURER ANALYSIS
    print("Analyzing manufacturer performance...")
    
    mfg_analysis = tx_prod.groupby('manufacturer_id').agg({
        'sales_value': 'sum',
        'profit': 'sum',
        'quantity': 'sum',
        'has_coupon': 'sum',
        'has_promo': 'sum',
        'product_id': 'nunique',
        'household_id': 'nunique'
    }).reset_index()
    
    mfg_analysis['total_transactions'] = tx_prod.groupby('manufacturer_id').size().reset_index()[0]
    mfg_analysis['coupon_usage_rate'] = (mfg_analysis['has_coupon'] / mfg_analysis['total_transactions'] * 100).round(2)
    mfg_analysis['promo_usage_rate'] = (mfg_analysis['has_promo'] / mfg_analysis['total_transactions'] * 100).round(2)
    mfg_analysis['avg_profit_per_transaction'] = (mfg_analysis['profit'] / mfg_analysis['total_transactions']).round(2)
    
    # 5. DISCOUNT DEPTH & FREQUENCY ANALYSIS
    print("Analyzing discount depth and frequency...")
    
    # Calculate discount rates
    tx_prod['coupon_discount_rate'] = (tx_prod['coupon_disc'] / tx_prod['sales_value'] * 100).fillna(0)
    tx_prod['promo_discount_rate'] = (tx_prod['retail_disc'] / tx_prod['sales_value'] * 100).fillna(0)
    tx_prod['total_discount_rate'] = (tx_prod['total_discount'] / tx_prod['sales_value'] * 100).fillna(0)
    
    discount_analysis = {
        'avg_coupon_discount_rate': round(tx_prod[tx_prod['has_coupon']]['coupon_discount_rate'].mean(), 2),
        'avg_promo_discount_rate': round(tx_prod[tx_prod['has_promo']]['promo_discount_rate'].mean(), 2),
        'avg_total_discount_rate': round(tx_prod['total_discount_rate'].mean(), 2),
        'max_coupon_discount_rate': round(tx_prod['coupon_discount_rate'].max(), 2),
        'max_promo_discount_rate': round(tx_prod['promo_discount_rate'].max(), 2)
    }
    
    # 6. STORE PERFORMANCE ANALYSIS
    print("Analyzing store performance...")
    
    store_analysis = tx_prod.groupby('store_id').agg({
        'sales_value': 'sum',
        'profit': 'sum',
        'household_id': 'nunique',
        'has_coupon': 'sum',
        'has_promo': 'sum'
    }).reset_index()
    
    store_analysis['total_transactions'] = tx_prod.groupby('store_id').size().reset_index()[0]
    store_analysis['coupon_usage_rate'] = (store_analysis['has_coupon'] / store_analysis['total_transactions'] * 100).round(2)
    store_analysis['promo_usage_rate'] = (store_analysis['has_promo'] / store_analysis['total_transactions'] * 100).round(2)
    store_analysis['avg_transaction_value'] = (store_analysis['sales_value'] / store_analysis['total_transactions']).round(2)
    store_analysis['avg_profit_per_transaction'] = (store_analysis['profit'] / store_analysis['total_transactions']).round(2)
    
    # Prepare data for dashboard
    dashboard_data = {
        'campaign_types': campaign_types.to_dict('records'),
        'campaign_performance': campaign_performance.to_dict('records') if len(campaign_tx) > 0 else [],
        'engagement_data': engagement_data,
        'product_responsiveness': product_responsiveness_df.to_dict('records'),
        'manufacturer_analysis': mfg_analysis.to_dict('records'),
        'discount_analysis': discount_analysis,
        'store_analysis': store_analysis.to_dict('records')
    }
    
    # Create HTML dashboard
    html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Comprehensive Analytics Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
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
        <h1 class="text-center mb-5">Comprehensive Analytics Dashboard</h1>
        
        <!-- Campaign Analysis Section -->
        <div class="row mb-5">
            <div class="col-12">
                <h2 class="section-title">Campaign Analysis with Profit & Responsiveness</h2>
            </div>
            
            <!-- Campaign Types Overview -->
            <div class="col-md-6">
                <div class="chart-container">
                    <h4>Campaign Types & Durations</h4>
                    <canvas id="campaignTypesChart"></canvas>
                </div>
            </div>
            
            <!-- Campaign Performance -->
            <div class="col-md-6">
                <div class="chart-container">
                    <h4>Campaign Performance by Type</h4>
                    <canvas id="campaignPerformanceChart"></canvas>
                </div>
            </div>
            
            <!-- Campaign Responsiveness -->
            <div class="col-12">
                <div class="chart-container">
                    <h4>Campaign Responsiveness Metrics</h4>
                    <canvas id="campaignResponsivenessChart"></canvas>
                </div>
            </div>
        </div>
        
        <!-- Engagement Analysis Section -->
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
        
        <!-- Product Responsiveness Section -->
        <div class="row mb-5">
            <div class="col-12">
                <h2 class="section-title">Product Responsiveness Analysis</h2>
            </div>
            
            <div class="col-12">
                <div class="chart-container">
                    <h4>Top 15 Products by Sales with Responsiveness</h4>
                    <canvas id="productResponsivenessChart"></canvas>
                </div>
            </div>
            
            <div class="col-12">
                <div class="table-responsive">
                    <h4>Top 30 Products - Detailed Analysis</h4>
                    <div class="table-responsive">
                        <table class="table table-striped" id="productTable">
                            <thead>
                                <tr>
                                    <th>Product Name</th>
                                    <th>Department</th>
                                    <th>Total Sales</th>
                                    <th>Coupon Share</th>
                                    <th>Promo Share</th>
                                    <th>Coupon Responsiveness</th>
                                    <th>Promo Responsiveness</th>
                                </tr>
                            </thead>
                            <tbody id="productTableBody">
                            </tbody>
                        </table>
                    </div>
                    <button class="btn btn-primary" id="showMoreBtn" onclick="toggleShowMore()">Show More</button>
                </div>
            </div>
        </div>
        
        <!-- Manufacturer Analysis Section -->
        <div class="row mb-5">
            <div class="col-12">
                <h2 class="section-title">Manufacturer Performance Analysis</h2>
            </div>
            
            <div class="col-12">
                <div class="chart-container">
                    <h4>Top 10 Manufacturers by Sales</h4>
                    <canvas id="manufacturerChart"></canvas>
                </div>
            </div>
        </div>
        
        <!-- Discount Analysis Section -->
        <div class="row mb-5">
            <div class="col-12">
                <h2 class="section-title">Discount Depth & Frequency Analysis</h2>
            </div>
            
            <div class="col-md-6">
                <div class="chart-container">
                    <h4>Average Discount Rates</h4>
                    <canvas id="discountRatesChart"></canvas>
                </div>
            </div>
            
            <div class="col-md-6">
                <div class="chart-container">
                    <h4>Discount Usage by Store</h4>
                    <canvas id="storeDiscountChart"></canvas>
                </div>
            </div>
        </div>
    </div>

    <script>
        // Data from Python analysis
        const dashboardData = {json.dumps(dashboard_data)};
        
        // Initialize charts
        document.addEventListener('DOMContentLoaded', function() {{
            initializeCharts();
            populateTables();
            populateMetrics();
        }});
        
        function initializeCharts() {{
            // Campaign Types Chart
            const campaignTypesCtx = document.getElementById('campaignTypesChart').getContext('2d');
            new Chart(campaignTypesCtx, {{
                type: 'bar',
                data: {{
                    labels: dashboardData.campaign_types.map(c => c.campaign_type),
                    datasets: [{{
                        label: 'Number of Campaigns',
                        data: dashboardData.campaign_types.map(c => c.count),
                        backgroundColor: 'rgba(54, 162, 235, 0.8)',
                        borderColor: 'rgba(54, 162, 235, 1)',
                        borderWidth: 1
                    }}, {{
                        label: 'Average Duration (days)',
                        data: dashboardData.campaign_types.map(c => c.avg_duration),
                        backgroundColor: 'rgba(255, 99, 132, 0.8)',
                        borderColor: 'rgba(255, 99, 132, 1)',
                        borderWidth: 1,
                        yAxisID: 'y1'
                    }}]
                }},
                options: {{
                    responsive: true,
                    scales: {{
                        y: {{
                            type: 'linear',
                            display: true,
                            position: 'left',
                        }},
                        y1: {{
                            type: 'linear',
                            display: true,
                            position: 'right',
                            grid: {{
                                drawOnChartArea: false,
                            }},
                        }}
                    }}
                }}
            }});
            
            // Campaign Performance Chart
            if (dashboardData.campaign_performance.length > 0) {{
                const campaignPerfCtx = document.getElementById('campaignPerformanceChart').getContext('2d');
                new Chart(campaignPerfCtx, {{
                    type: 'bar',
                    data: {{
                        labels: dashboardData.campaign_performance.map(c => c.campaign_type),
                        datasets: [{{
                            label: 'Total Sales ($)',
                            data: dashboardData.campaign_performance.map(c => c.total_sales),
                            backgroundColor: 'rgba(75, 192, 192, 0.8)',
                            borderColor: 'rgba(75, 192, 192, 1)',
                            borderWidth: 1
                        }}, {{
                            label: 'Total Profit ($)',
                            data: dashboardData.campaign_performance.map(c => c.total_profit),
                            backgroundColor: 'rgba(255, 206, 86, 0.8)',
                            borderColor: 'rgba(255, 206, 86, 1)',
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
            }}
            
            // Campaign Responsiveness Chart
            if (dashboardData.campaign_performance.length > 0) {{
                const campaignRespCtx = document.getElementById('campaignResponsivenessChart').getContext('2d');
                new Chart(campaignRespCtx, {{
                    type: 'bar',
                    data: {{
                        labels: dashboardData.campaign_performance.map(c => c.campaign_type),
                        datasets: [{{
                            label: 'Sales Responsiveness (%)',
                            data: dashboardData.campaign_performance.map(c => c.sales_responsiveness || 0),
                            backgroundColor: 'rgba(153, 102, 255, 0.8)',
                            borderColor: 'rgba(153, 102, 255, 1)',
                            borderWidth: 1
                        }}, {{
                            label: 'Profit Responsiveness (%)',
                            data: dashboardData.campaign_performance.map(c => c.profit_responsiveness || 0),
                            backgroundColor: 'rgba(255, 159, 64, 0.8)',
                            borderColor: 'rgba(255, 159, 64, 1)',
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
            }}
            
            // Product Responsiveness Chart
            const productRespCtx = document.getElementById('productResponsivenessChart').getContext('2d');
            const top15Products = dashboardData.product_responsiveness.slice(0, 15);
            new Chart(productRespCtx, {{
                type: 'bar',
                data: {{
                    labels: top15Products.map(p => p.product_name.length > 30 ? p.product_name.substring(0, 30) + '...' : p.product_name),
                    datasets: [{{
                        label: 'Total Sales ($)',
                        data: top15Products.map(p => p.total_sales),
                        backgroundColor: 'rgba(54, 162, 235, 0.8)',
                        borderColor: 'rgba(54, 162, 235, 1)',
                        borderWidth: 1
                    }}, {{
                        label: 'Combined Responsiveness (%)',
                        data: top15Products.map(p => p.combined_responsiveness),
                        backgroundColor: 'rgba(255, 99, 132, 0.8)',
                        borderColor: 'rgba(255, 99, 132, 1)',
                        borderWidth: 1,
                        yAxisID: 'y1'
                    }}]
                }},
                options: {{
                    responsive: true,
                    scales: {{
                        y: {{
                            type: 'linear',
                            display: true,
                            position: 'left',
                        }},
                        y1: {{
                            type: 'linear',
                            display: true,
                            position: 'right',
                            grid: {{
                                drawOnChartArea: false,
                            }},
                        }}
                    }}
                }}
            }});
            
            // Manufacturer Chart
            const top10Mfg = dashboardData.manufacturer_analysis
                .sort((a, b) => b.sales_value - a.sales_value)
                .slice(0, 10);
            const mfgCtx = document.getElementById('manufacturerChart').getContext('2d');
            new Chart(mfgCtx, {{
                type: 'bar',
                data: {{
                    labels: top10Mfg.map(m => `Mfg ${{m.manufacturer_id}}`),
                    datasets: [{{
                        label: 'Sales ($)',
                        data: top10Mfg.map(m => m.sales_value),
                        backgroundColor: 'rgba(75, 192, 192, 0.8)',
                        borderColor: 'rgba(75, 192, 192, 1)',
                        borderWidth: 1
                    }}, {{
                        label: 'Coupon Usage Rate (%)',
                        data: top10Mfg.map(m => m.coupon_usage_rate),
                        backgroundColor: 'rgba(255, 206, 86, 0.8)',
                        borderColor: 'rgba(255, 206, 86, 1)',
                        borderWidth: 1,
                        yAxisID: 'y1'
                    }}]
                }},
                options: {{
                    responsive: true,
                    scales: {{
                        y: {{
                            type: 'linear',
                            display: true,
                            position: 'left',
                        }},
                        y1: {{
                            type: 'linear',
                            display: true,
                            position: 'right',
                            grid: {{
                                drawOnChartArea: false,
                            }},
                        }}
                    }}
                }}
            }});
            
            // Discount Rates Chart
            const discountCtx = document.getElementById('discountRatesChart').getContext('2d');
            new Chart(discountCtx, {{
                type: 'doughnut',
                data: {{
                    labels: ['Coupon Discount', 'Promotion Discount', 'Other'],
                    datasets: [{{
                        data: [
                            dashboardData.discount_analysis.avg_coupon_discount_rate,
                            dashboardData.discount_analysis.avg_promo_discount_rate,
                            100 - dashboardData.discount_analysis.avg_coupon_discount_rate - dashboardData.discount_analysis.avg_promo_discount_rate
                        ],
                        backgroundColor: [
                            'rgba(255, 99, 132, 0.8)',
                            'rgba(54, 162, 235, 0.8)',
                            'rgba(201, 203, 207, 0.8)'
                        ],
                        borderColor: [
                            'rgba(255, 99, 132, 1)',
                            'rgba(54, 162, 235, 1)',
                            'rgba(201, 203, 207, 1)'
                        ],
                        borderWidth: 1
                    }}]
                }},
                options: {{
                    responsive: true
                }}
            }});
            
            // Store Discount Chart
            const top10Stores = dashboardData.store_analysis
                .sort((a, b) => b.sales_value - a.sales_value)
                .slice(0, 10);
            const storeCtx = document.getElementById('storeDiscountChart').getContext('2d');
            new Chart(storeCtx, {{
                type: 'bar',
                data: {{
                    labels: top10Stores.map(s => `Store ${{s.store_id}}`),
                    datasets: [{{
                        label: 'Coupon Usage Rate (%)',
                        data: top10Stores.map(s => s.coupon_usage_rate),
                        backgroundColor: 'rgba(255, 99, 132, 0.8)',
                        borderColor: 'rgba(255, 99, 132, 1)',
                        borderWidth: 1
                    }}, {{
                        label: 'Promo Usage Rate (%)',
                        data: top10Stores.map(s => s.promo_usage_rate),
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
        }}
        
        function populateTables() {{
            const tbody = document.getElementById('productTableBody');
            const showMoreBtn = document.getElementById('showMoreBtn');
            let showingAll = false;
            
            function populateTable(showAll = false) {{
                tbody.innerHTML = '';
                const productsToShow = showAll ? dashboardData.product_responsiveness : dashboardData.product_responsiveness.slice(0, 10);
                
                productsToShow.forEach(product => {{
                    const row = tbody.insertRow();
                    row.innerHTML = `
                        <td>${{product.product_name}}</td>
                        <td>${{product.department}}</td>
                        <td>$${{product.total_sales.toLocaleString()}}</td>
                        <td>${{product.coupon_share}}%</td>
                        <td>${{product.promo_share}}%</td>
                        <td>${{product.coupon_responsiveness}}%</td>
                        <td>${{product.promo_responsiveness}}%</td>
                    `;
                }});
                
                showMoreBtn.textContent = showAll ? 'Show Less' : 'Show More';
                showingAll = showAll;
            }}
            
            populateTable();
            
            window.toggleShowMore = function() {{
                populateTable(!showingAll);
            }};
        }}
        
        function populateMetrics() {{
            document.getElementById('totalHouseholds').textContent = dashboardData.engagement_data.total_households.toLocaleString();
            document.getElementById('couponEngagement').textContent = dashboardData.engagement_data.coupon_engagement_rate + '%';
            document.getElementById('promoEngagement').textContent = dashboardData.engagement_data.promo_engagement_rate + '%';
        }}
    </script>
</body>
</html>
"""
    
    # Write the HTML file
    with open('final_comprehensive_dashboard.html', 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print("Final comprehensive dashboard created: final_comprehensive_dashboard.html")
    
    # Export the data as well
    os.makedirs('../outputs', exist_ok=True)
    
    if len(campaign_tx) > 0:
        campaign_performance.to_csv('../outputs/final_campaign_performance.csv', index=False)
        print("Exported final campaign performance data")
    
    product_responsiveness_df.to_csv('../outputs/final_product_responsiveness.csv', index=False)
    print("Exported final product responsiveness data")
    
    mfg_analysis.to_csv('../outputs/final_manufacturer_analysis.csv', index=False)
    print("Exported final manufacturer analysis data")
    
    store_analysis.to_csv('../outputs/final_store_analysis.csv', index=False)
    print("Exported final store analysis data")
    
    return dashboard_data

if __name__ == "__main__":
    create_final_comprehensive_dashboard()
