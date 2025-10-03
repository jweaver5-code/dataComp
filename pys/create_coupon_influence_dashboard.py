import pandas as pd
import json
import os

DATA_DIR = "../completejourney_py/completejourney_py/data"

def load_coupon_influence_data():
    """Load data with detailed coupon influence analysis"""
    
    # Load all required data
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))
    coupons = pd.read_parquet(os.path.join(DATA_DIR, "coupons.parquet"))
    coupon_redemptions = pd.read_parquet(os.path.join(DATA_DIR, "coupon_redemptions.parquet"))
    campaigns = pd.read_parquet(os.path.join(DATA_DIR, "campaigns.parquet"))
    campaign_descriptions = pd.read_parquet(os.path.join(DATA_DIR, "campaign_descriptions.parquet"))
    promotions = pd.read_parquet(os.path.join(DATA_DIR, "promotions.parquet"))
    
    print("Loading coupon influence analysis...")
    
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
    tx_prod = transactions.merge(products[['product_id', 'department', 'manufacturer_id', 'brand', 'product_category', 'product_type', 'package_size']], on='product_id', how='left')
    tx_prod['any_discount'] = (tx_prod['retail_disc'] + tx_prod['coupon_disc'] + tx_prod['coupon_match_disc']) > 0
    dept_analysis = tx_prod.groupby('department').agg({
        'sales_value': 'sum',
        'any_discount': 'sum',
        'product_id': 'count'
    }).reset_index()
    dept_analysis['promo_share'] = (dept_analysis['any_discount'] / dept_analysis['product_id'] * 100).round(1)
    dept_analysis.columns = ['department', 'sales', 'promo_transactions', 'total_transactions', 'promo_share']
    
    # 3. Enhanced Product Analysis with Coupon Influence
    product_analysis = tx_prod.groupby('product_id').agg({
        'sales_value': 'sum',
        'quantity': 'sum',
        'retail_disc': 'sum',
        'coupon_disc': 'sum',
        'coupon_match_disc': 'sum',
        'department': 'first',
        'brand': 'first',
        'product_category': 'first',
        'product_type': 'first',
        'package_size': 'first',
        'manufacturer_id': 'first'
    }).reset_index()
    product_analysis['total_discount'] = product_analysis['retail_disc'] + product_analysis['coupon_disc'] + product_analysis['coupon_match_disc']
    product_analysis['profit'] = product_analysis['sales_value'] - product_analysis['total_discount']
    product_analysis['margin'] = (product_analysis['profit'] / product_analysis['sales_value'] * 100).round(1)
    product_analysis['has_coupon'] = (product_analysis['coupon_disc'] + product_analysis['coupon_match_disc']) > 0
    product_analysis['has_promo'] = product_analysis['retail_disc'] > 0
    product_analysis['coupon_share'] = ((product_analysis['coupon_disc'] + product_analysis['coupon_match_disc']) / product_analysis['sales_value'] * 100).round(1)
    product_analysis['coupon_influence_score'] = (product_analysis['coupon_disc'] + product_analysis['coupon_match_disc']) / product_analysis['sales_value'] * 100
    
    # Get campaign details for products
    product_campaigns = {}
    product_promotions = {}
    
    # Get coupon campaign details
    red_coupons = coupon_redemptions.merge(coupons[['coupon_upc', 'campaign_id', 'product_id']], on=['coupon_upc', 'campaign_id'], how='left')
    red_campaigns = red_coupons.merge(campaign_descriptions[['campaign_id', 'campaign_type']], on='campaign_id', how='left')
    product_campaign_types = red_campaigns.groupby('product_id')['campaign_type'].apply(lambda x: list(x.unique())).to_dict()
    
    # Get promotion details
    product_promo_weeks = promotions.groupby('product_id')['week'].apply(lambda x: list(x.unique())).to_dict()
    
    # Add campaign and promotion details to products
    product_analysis['coupon_campaigns'] = product_analysis['product_id'].map(product_campaign_types).fillna('').apply(lambda x: ', '.join(x) if x else 'None')
    product_analysis['promotion_weeks'] = product_analysis['product_id'].map(product_promo_weeks).fillna('').apply(lambda x: f"{len(x)} weeks" if x else 'None')
    
    # Top products by sales (30)
    top_products = product_analysis.nlargest(30, 'sales_value')
    
    # Top profitable products (30)
    top_profitable = product_analysis.nlargest(30, 'profit')
    
    # 4. COUPON INFLUENCE ANALYSIS
    # Products most influenced by coupons (by coupon discount amount)
    coupon_influenced = product_analysis[product_analysis['has_coupon']].copy()
    coupon_influenced = coupon_influenced.nlargest(30, 'coupon_influence_score')
    
    # Products with highest coupon redemptions
    red_coupons = coupon_redemptions.merge(coupons[['coupon_upc', 'campaign_id', 'product_id']], on=['coupon_upc', 'campaign_id'], how='left')
    product_redemptions = red_coupons.groupby('product_id').size().reset_index(name='coupon_redemptions')
    product_analysis_with_redemptions = product_analysis.merge(product_redemptions, on='product_id', how='left').fillna({'coupon_redemptions': 0})
    top_coupon_redemptions = product_analysis_with_redemptions[product_analysis_with_redemptions['coupon_redemptions'] > 0].nlargest(30, 'coupon_redemptions')
    
    # 5. Manufacturer Analysis (30)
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
    top_manufacturers = mfg_analysis.nlargest(30, 'sales_value')
    
    # 6. Purchasing Behavior
    with_coupons = transactions[transactions['coupon_disc'] > 0]['sales_value'].mean()
    without_coupons = transactions[transactions['coupon_disc'] == 0]['sales_value'].mean()
    with_promotions = transactions[(transactions['retail_disc'] + transactions['coupon_disc'] + transactions['coupon_match_disc']) > 0]['sales_value'].mean()
    without_promotions = transactions[(transactions['retail_disc'] + transactions['coupon_disc'] + transactions['coupon_match_disc']) == 0]['sales_value'].mean()
    
    # Convert to JavaScript format
    js_data = {
        'campaigns': {
            'types': campaign_types.to_dict('records')
        },
        'departments': dept_analysis.to_dict('records'),
        'topProducts': top_products.to_dict('records'),
        'topProfitable': top_profitable.to_dict('records'),
        'couponInfluenced': coupon_influenced.to_dict('records'),
        'topCouponRedemptions': top_coupon_redemptions.to_dict('records'),
        'manufacturers': top_manufacturers.to_dict('records'),
        'purchasingBehavior': {
            'withCoupons': round(with_coupons, 2),
            'withoutCoupons': round(without_coupons, 2),
            'withPromotions': round(with_promotions, 2),
            'withoutPromotions': round(without_promotions, 2)
        },
        'totalHouseholds': int(transactions['household_id'].nunique()),
        'totalTransactions': int(len(transactions)),
        'totalSales': float(transactions['sales_value'].sum())
    }
    
    return js_data

def create_coupon_influence_html():
    """Create HTML with coupon influence analysis"""
    
    # Generate the enhanced data
    print("Generating coupon influence analysis...")
    js_data = load_coupon_influence_data()
    
    # Convert to JavaScript
    js_data_str = json.dumps(js_data, indent=2)
    
    # Create the HTML template
    html_template = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Complete Journey Analytics Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet" integrity="sha384-QWTKZyjpPEjISv5WaRU9OFeRpok6YctnYmDr5pNlyT2bRjXh0JMhjY6hW+ALEwIH" crossorigin="anonymous">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #f8f9fa;
            color: #343a40;
        }
        .navbar {
            background-color: #343a40 !important;
        }
        .navbar-brand {
            font-weight: bold;
        }
        .container {
            max-width: 1400px;
        }
        h1, h2, h3, h4 {
            color: #212529;
            margin-bottom: 1rem;
        }
        .card {
            border: none;
            border-radius: 0.5rem;
            box-shadow: 0 0.125rem 0.25rem rgba(0, 0, 0, 0.075);
        }
        .card-header {
            background-color: #e9ecef;
            border-bottom: 1px solid #dee2e6;
            border-radius: 0.5rem 0.5rem 0 0;
            padding: 1rem 1.5rem;
        }
        .card-body {
            padding: 1.5rem;
        }
        canvas {
            max-width: 100%;
            height: 300px;
        }
        table {
            width: 100%;
            margin-bottom: 1rem;
            color: #212529;
            border-collapse: collapse;
        }
        table th, table td {
            padding: 0.75rem;
            vertical-align: top;
            border-top: 1px solid #dee2e6;
        }
        table thead th {
            vertical-align: bottom;
            border-bottom: 2px solid #dee2e6;
        }
        .table-striped tbody tr:nth-of-type(odd) {
            background-color: rgba(0, 0, 0, 0.05);
        }
        .table-hover tbody tr:hover {
            color: #212529;
            background-color: rgba(0, 0, 0, 0.075);
        }
        .hidden-row {
            display: none;
        }
        .btn-show-more {
            margin-top: 1rem;
        }
        .coupon-highlight {
            background-color: #fff3cd !important;
        }
        .influence-score {
            font-weight: bold;
            color: #dc3545;
        }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
        <div class="container-fluid">
            <a class="navbar-brand" href="#">Complete Journey Analytics</a>
            <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navbarNav" aria-controls="navbarNav" aria-expanded="false" aria-label="Toggle navigation">
                <span class="navbar-toggler-icon"></span>
            </button>
            <div class="collapse navbar-collapse" id="navbarNav">
                <ul class="navbar-nav">
                    <li class="nav-item">
                        <a class="nav-link active" aria-current="page" href="#campaigns">Campaigns</a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" href="#products">Products</a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" href="#coupon-influence">Coupon Influence</a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" href="#manufacturers">Manufacturers</a>
                    </li>
                </ul>
            </div>
        </div>
    </nav>

    <div class="container mt-4">
        <h1 class="mb-4">Promotion & Coupon Strategy Dashboard</h1>

        <!-- Key Metrics -->
        <div class="row mb-4">
            <div class="col-md-3">
                <div class="card text-center">
                    <div class="card-body">
                        <h5 class="card-title">Total Households</h5>
                        <h3 class="text-primary" id="total-households">LOADING...</h3>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card text-center">
                    <div class="card-body">
                        <h5 class="card-title">Total Transactions</h5>
                        <h3 class="text-success" id="total-transactions">LOADING...</h3>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card text-center">
                    <div class="card-body">
                        <h5 class="card-title">Total Sales</h5>
                        <h3 class="text-info" id="total-sales">LOADING...</h3>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card text-center">
                    <div class="card-body">
                        <h5 class="card-title">Avg Transaction</h5>
                        <h3 class="text-warning" id="avg-transaction">LOADING...</h3>
                    </div>
                </div>
            </div>
        </div>

        <!-- Campaigns Section -->
        <section id="campaigns" class="mb-5">
            <div class="row">
                <div class="col-12">
                    <h2 class="mb-4">Campaign Analysis</h2>
                </div>
            </div>
            <div class="row mb-4">
                <div class="col-md-6">
                    <div class="card">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Campaign Types</h5>
                        </div>
                        <div class="card-body">
                            <canvas id="campaignTypesChart"></canvas>
                        </div>
                    </div>
                </div>
                <div class="col-md-6">
                    <div class="card">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Department Performance</h5>
                        </div>
                        <div class="card-body">
                            <canvas id="departmentChart"></canvas>
                        </div>
                    </div>
                </div>
            </div>
        </section>

        <!-- Products Section -->
        <section id="products" class="mb-5">
            <div class="row">
                <div class="col-12">
                    <h2 class="mb-4">Product Responsiveness</h2>
                </div>
            </div>
            <div class="row mb-4">
                <div class="col-12">
                    <div class="card">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Top 30 Products by Sales</h5>
                        </div>
                        <div class="card-body">
                            <div class="table-responsive">
                                <table class="table table-striped table-hover" id="topProductsTable">
                                    <thead>
                                        <tr>
                                            <th>Product ID</th>
                                            <th>Product Name</th>
                                            <th>Brand</th>
                                            <th>Category</th>
                                            <th>Department</th>
                                            <th>Sales</th>
                                            <th>Profit</th>
                                            <th>Margin %</th>
                                            <th>Coupon Campaign</th>
                                            <th>Promotion</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        <!-- Data will be loaded here -->
                                    </tbody>
                                </table>
                            </div>
                            <button class="btn btn-outline-primary btn-show-more" onclick="toggleMoreRows('topProductsTable', 'topProducts')">
                                Show More (20 additional)
                            </button>
                        </div>
                    </div>
                </div>
            </div>
            <div class="row">
                <div class="col-12">
                    <div class="card">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Top 30 Most Profitable Products</h5>
                        </div>
                        <div class="card-body">
                            <div class="table-responsive">
                                <table class="table table-striped table-hover" id="topProfitableTable">
                                    <thead>
                                        <tr>
                                            <th>Rank</th>
                                            <th>Product ID</th>
                                            <th>Product Name</th>
                                            <th>Brand</th>
                                            <th>Category</th>
                                            <th>Department</th>
                                            <th>Sales</th>
                                            <th>Profit</th>
                                            <th>Margin %</th>
                                            <th>Coupon Campaign</th>
                                            <th>Promotion</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        <!-- Data will be loaded here -->
                                    </tbody>
                                </table>
                            </div>
                            <button class="btn btn-outline-primary btn-show-more" onclick="toggleMoreRows('topProfitableTable', 'topProfitable')">
                                Show More (20 additional)
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </section>

        <!-- NEW: Coupon Influence Section -->
        <section id="coupon-influence" class="mb-5">
            <div class="row">
                <div class="col-12">
                    <h2 class="mb-4">Coupon Influence Analysis</h2>
                </div>
            </div>
            <div class="row mb-4">
                <div class="col-12">
                    <div class="card">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Products Most Influenced by Coupons (by Discount Impact)</h5>
                        </div>
                        <div class="card-body">
                            <div class="table-responsive">
                                <table class="table table-striped table-hover" id="couponInfluencedTable">
                                    <thead>
                                        <tr>
                                            <th>Rank</th>
                                            <th>Product ID</th>
                                            <th>Product Name</th>
                                            <th>Brand</th>
                                            <th>Category</th>
                                            <th>Department</th>
                                            <th>Sales</th>
                                            <th>Coupon Discount</th>
                                            <th>Coupon Share %</th>
                                            <th>Influence Score</th>
                                            <th>Campaign Type</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        <!-- Data will be loaded here -->
                                    </tbody>
                                </table>
                            </div>
                            <button class="btn btn-outline-primary btn-show-more" onclick="toggleMoreRows('couponInfluencedTable', 'couponInfluenced')">
                                Show More (20 additional)
                            </button>
                        </div>
                    </div>
                </div>
            </div>
            <div class="row">
                <div class="col-12">
                    <div class="card">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Products with Highest Coupon Redemptions</h5>
                        </div>
                        <div class="card-body">
                            <div class="table-responsive">
                                <table class="table table-striped table-hover" id="couponRedemptionsTable">
                                    <thead>
                                        <tr>
                                            <th>Rank</th>
                                            <th>Product ID</th>
                                            <th>Product Name</th>
                                            <th>Brand</th>
                                            <th>Category</th>
                                            <th>Department</th>
                                            <th>Sales</th>
                                            <th>Coupon Redemptions</th>
                                            <th>Coupon Share %</th>
                                            <th>Campaign Type</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        <!-- Data will be loaded here -->
                                    </tbody>
                                </table>
                            </div>
                            <button class="btn btn-outline-primary btn-show-more" onclick="toggleMoreRows('couponRedemptionsTable', 'topCouponRedemptions')">
                                Show More (20 additional)
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </section>

        <!-- Manufacturers Section -->
        <section id="manufacturers" class="mb-5">
            <div class="row">
                <div class="col-12">
                    <h2 class="mb-4">Manufacturer Performance</h2>
                </div>
            </div>
            <div class="row">
                <div class="col-12">
                    <div class="card">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Top 30 Manufacturers by Sales</h5>
                        </div>
                        <div class="card-body">
                            <div class="table-responsive">
                                <table class="table table-striped table-hover" id="manufacturersTable">
                                    <thead>
                                        <tr>
                                            <th>Manufacturer ID</th>
                                            <th>Brand</th>
                                            <th>Department</th>
                                            <th>Sales</th>
                                            <th>Discount Rate %</th>
                                            <th>Coupon Redemptions</th>
                                            <th>Coupon Usage %</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        <!-- Data will be loaded here -->
                                    </tbody>
                                </table>
                            </div>
                            <button class="btn btn-outline-primary btn-show-more" onclick="toggleMoreRows('manufacturersTable', 'manufacturers')">
                                Show More (20 additional)
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </section>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js" integrity="sha384-YvpcrYf0tY3lHB60NNkmXc5s9fDVZLESaAA55NDzOxhy9GkcIdslK1eN7N6jIeHz" crossorigin="anonymous"></script>
    
    <script>
        // REAL DATA FROM YOUR ANALYSIS
        const dashboardData = ''' + js_data_str + ''';
        
        // Initialize dashboard when DOM is loaded
        document.addEventListener('DOMContentLoaded', function() {
            updateMetrics();
            initializeCharts();
            loadTables();
        });

        function updateMetrics() {
            document.getElementById('total-households').textContent = dashboardData.totalHouseholds.toLocaleString();
            document.getElementById('total-transactions').textContent = dashboardData.totalTransactions.toLocaleString();
            document.getElementById('total-sales').textContent = '$' + dashboardData.totalSales.toLocaleString();
            document.getElementById('avg-transaction').textContent = '$' + (dashboardData.totalSales / dashboardData.totalTransactions).toFixed(2);
        }

        function initializeCharts() {
            createCampaignTypesChart();
            createDepartmentChart();
        }

        function createCampaignTypesChart() {
            const ctx = document.getElementById('campaignTypesChart').getContext('2d');
            new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: dashboardData.campaigns.types.map(c => c.type),
                    datasets: [{
                        label: 'Campaign Count',
                        data: dashboardData.campaigns.types.map(c => c.count),
                        backgroundColor: 'rgba(75, 192, 192, 0.8)',
                        borderColor: 'rgba(75, 192, 192, 1)',
                        borderWidth: 1
                    }]
                },
                options: {
                    responsive: true,
                    scales: {
                        y: {
                            beginAtZero: true
                        }
                    }
                }
            });
        }

        function createDepartmentChart() {
            const ctx = document.getElementById('departmentChart').getContext('2d');
            new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: dashboardData.departments.map(d => d.department),
                    datasets: [{
                        label: 'Promo Share (%)',
                        data: dashboardData.departments.map(d => d.promo_share),
                        backgroundColor: 'rgba(153, 102, 255, 0.8)',
                        borderColor: 'rgba(153, 102, 255, 1)',
                        borderWidth: 1
                    }]
                },
                options: {
                    responsive: true,
                    scales: {
                        y: {
                            beginAtZero: true,
                            max: 100
                        }
                    }
                }
            });
        }

        function loadTables() {
            loadTopProductsTable();
            loadTopProfitableTable();
            loadCouponInfluencedTable();
            loadCouponRedemptionsTable();
            loadManufacturersTable();
        }

        function loadTopProductsTable() {
            const tbody = document.querySelector('#topProductsTable tbody');
            tbody.innerHTML = '';
            
            dashboardData.topProducts.forEach((product, index) => {
                const row = document.createElement('tr');
                if (index >= 10) {
                    row.classList.add('hidden-row');
                }
                
                const productName = `${product.brand} ${product.product_type} ${product.package_size}`.trim();
                
                row.innerHTML = `
                    <td>${product.product_id}</td>
                    <td>${productName}</td>
                    <td>${product.brand}</td>
                    <td>${product.product_category}</td>
                    <td>${product.department}</td>
                    <td>$${product.sales_value.toLocaleString()}</td>
                    <td>$${product.profit.toLocaleString()}</td>
                    <td>${product.margin}%</td>
                    <td>${product.coupon_campaigns}</td>
                    <td>${product.promotion_weeks}</td>
                `;
                tbody.appendChild(row);
            });
        }

        function loadTopProfitableTable() {
            const tbody = document.querySelector('#topProfitableTable tbody');
            tbody.innerHTML = '';
            
            dashboardData.topProfitable.forEach((product, index) => {
                const row = document.createElement('tr');
                if (index >= 10) {
                    row.classList.add('hidden-row');
                }
                
                const productName = `${product.brand} ${product.product_type} ${product.package_size}`.trim();
                
                row.innerHTML = `
                    <td>${index + 1}</td>
                    <td>${product.product_id}</td>
                    <td>${productName}</td>
                    <td>${product.brand}</td>
                    <td>${product.product_category}</td>
                    <td>${product.department}</td>
                    <td>$${product.sales_value.toLocaleString()}</td>
                    <td>$${product.profit.toLocaleString()}</td>
                    <td>${product.margin}%</td>
                    <td>${product.coupon_campaigns}</td>
                    <td>${product.promotion_weeks}</td>
                `;
                tbody.appendChild(row);
            });
        }

        function loadCouponInfluencedTable() {
            const tbody = document.querySelector('#couponInfluencedTable tbody');
            tbody.innerHTML = '';
            
            dashboardData.couponInfluenced.forEach((product, index) => {
                const row = document.createElement('tr');
                if (index >= 10) {
                    row.classList.add('hidden-row');
                }
                
                const productName = `${product.brand} ${product.product_type} ${product.package_size}`.trim();
                const couponDiscount = product.coupon_disc + product.coupon_match_disc;
                
                row.innerHTML = `
                    <td>${index + 1}</td>
                    <td>${product.product_id}</td>
                    <td>${productName}</td>
                    <td>${product.brand}</td>
                    <td>${product.product_category}</td>
                    <td>${product.department}</td>
                    <td>$${product.sales_value.toLocaleString()}</td>
                    <td>$${couponDiscount.toLocaleString()}</td>
                    <td>${product.coupon_share}%</td>
                    <td class="influence-score">${product.coupon_influence_score.toFixed(1)}%</td>
                    <td>${product.coupon_campaigns}</td>
                `;
                tbody.appendChild(row);
            });
        }

        function loadCouponRedemptionsTable() {
            const tbody = document.querySelector('#couponRedemptionsTable tbody');
            tbody.innerHTML = '';
            
            dashboardData.topCouponRedemptions.forEach((product, index) => {
                const row = document.createElement('tr');
                if (index >= 10) {
                    row.classList.add('hidden-row');
                }
                
                const productName = `${product.brand} ${product.product_type} ${product.package_size}`.trim();
                
                row.innerHTML = `
                    <td>${index + 1}</td>
                    <td>${product.product_id}</td>
                    <td>${productName}</td>
                    <td>${product.brand}</td>
                    <td>${product.product_category}</td>
                    <td>${product.department}</td>
                    <td>$${product.sales_value.toLocaleString()}</td>
                    <td>${product.coupon_redemptions.toLocaleString()}</td>
                    <td>${product.coupon_share}%</td>
                    <td>${product.coupon_campaigns}</td>
                `;
                tbody.appendChild(row);
            });
        }

        function loadManufacturersTable() {
            const tbody = document.querySelector('#manufacturersTable tbody');
            tbody.innerHTML = '';
            
            dashboardData.manufacturers.forEach((mfg, index) => {
                const row = document.createElement('tr');
                if (index >= 10) {
                    row.classList.add('hidden-row');
                }
                
                row.innerHTML = `
                    <td>${mfg.manufacturer_id}</td>
                    <td>${mfg.brand}</td>
                    <td>${mfg.department}</td>
                    <td>$${mfg.sales_value.toLocaleString()}</td>
                    <td>${mfg.discount_rate}%</td>
                    <td>${mfg.coupon_redemptions.toLocaleString()}</td>
                    <td>${mfg.coupon_usage_rate}%</td>
                `;
                tbody.appendChild(row);
            });
        }

        function toggleMoreRows(tableId, dataType) {
            const table = document.getElementById(tableId);
            const rows = table.querySelectorAll('tbody tr');
            const button = event.target;
            
            let hiddenRows = 0;
            rows.forEach((row, index) => {
                if (row.classList.contains('hidden-row')) {
                    if (hiddenRows < 20) {
                        row.classList.remove('hidden-row');
                        hiddenRows++;
                    }
                }
            });
            
            if (hiddenRows === 0) {
                button.textContent = 'Show Less';
                button.onclick = function() {
                    showLessRows(tableId);
                };
            }
        }

        function showLessRows(tableId) {
            const table = document.getElementById(tableId);
            const rows = table.querySelectorAll('tbody tr');
            const button = event.target;
            
            let shownRows = 0;
            rows.forEach((row, index) => {
                if (index >= 10 && shownRows < 20) {
                    row.classList.add('hidden-row');
                    shownRows++;
                }
            });
            
            button.textContent = 'Show More (20 additional)';
            button.onclick = function() {
                toggleMoreRows(tableId, '');
            };
        }
    </script>
</body>
</html>'''
    
    # Write the new HTML file
    with open('coupon_influence_dashboard.html', 'w') as f:
        f.write(html_template)
    
    print("Created coupon_influence_dashboard.html with coupon influence analysis!")
    print(f"Total households: {js_data['totalHouseholds']:,}")
    print(f"Total transactions: {js_data['totalTransactions']:,}")
    print(f"Total sales: ${js_data['totalSales']:,.2f}")
    print(f"Coupon influenced products: {len(js_data['couponInfluenced'])}")
    print(f"Top coupon redemptions: {len(js_data['topCouponRedemptions'])}")

if __name__ == "__main__":
    create_coupon_influence_html()
