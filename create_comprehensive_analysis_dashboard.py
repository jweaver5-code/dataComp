import pandas as pd
import json
import os

DATA_DIR = "completejourney_py/completejourney_py/data"

def load_comprehensive_analysis():
    """Load data to answer all specific questions"""
    
    # Load all required data
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))
    products = pd.read_parquet(os.path.join(DATA_DIR, "products.parquet"))
    coupons = pd.read_parquet(os.path.join(DATA_DIR, "coupons.parquet"))
    coupon_redemptions = pd.read_parquet(os.path.join(DATA_DIR, "coupon_redemptions.parquet"))
    campaigns = pd.read_parquet(os.path.join(DATA_DIR, "campaigns.parquet"))
    campaign_descriptions = pd.read_parquet(os.path.join(DATA_DIR, "campaign_descriptions.parquet"))
    promotions = pd.read_parquet(os.path.join(DATA_DIR, "promotions.parquet"))
    
    print("Loading comprehensive analysis data...")
    
    # QUESTION 1: Campaign Analysis
    cd = campaign_descriptions.copy()
    cd['start_date'] = pd.to_datetime(cd['start_date'])
    cd['end_date'] = pd.to_datetime(cd['end_date'])
    cd['duration_days'] = (cd['end_date'] - cd['start_date']).dt.days
    
    # Campaign types and durations
    campaign_summary = cd.groupby('campaign_type').agg({
        'campaign_id': 'count',
        'duration_days': ['mean', 'min', 'max']
    }).round(1)
    campaign_summary.columns = ['count', 'avg_duration', 'min_duration', 'max_duration']
    campaign_summary = campaign_summary.reset_index()
    
    # Campaigns by store (simplified - just show campaign types distribution)
    campaigns_by_store_pivot = {}
    
    # QUESTION 2: Household Engagement
    total_households = transactions['household_id'].nunique()
    
    # Coupon engagement
    coupon_households = coupon_redemptions['household_id'].nunique()
    coupon_engagement_rate = round(coupon_households / total_households * 100, 1)
    
    # Promotion engagement
    promo_households = transactions[(transactions['retail_disc'] + transactions['coupon_disc'] + transactions['coupon_match_disc']) > 0]['household_id'].nunique()
    promo_engagement_rate = round(promo_households / total_households * 100, 1)
    
    # Purchasing behavior comparison
    with_coupons = transactions[transactions['coupon_disc'] > 0]['sales_value'].mean()
    without_coupons = transactions[transactions['coupon_disc'] == 0]['sales_value'].mean()
    with_promotions = transactions[(transactions['retail_disc'] + transactions['coupon_disc'] + transactions['coupon_match_disc']) > 0]['sales_value'].mean()
    without_promotions = transactions[(transactions['retail_disc'] + transactions['coupon_disc'] + transactions['coupon_match_disc']) == 0]['sales_value'].mean()
    
    # QUESTION 3: Product Responsiveness
    tx_prod = transactions.merge(products[['product_id', 'department', 'manufacturer_id', 'brand', 'product_category', 'product_type', 'package_size']], on='product_id', how='left')
    
    product_responsiveness = tx_prod.groupby('product_id').agg({
        'sales_value': 'sum',
        'quantity': 'sum',
        'retail_disc': 'sum',
        'coupon_disc': 'sum',
        'coupon_match_disc': 'sum',
        'department': 'first',
        'brand': 'first',
        'product_category': 'first',
        'product_type': 'first',
        'package_size': 'first'
    }).reset_index()
    
    product_responsiveness['total_discount'] = product_responsiveness['retail_disc'] + product_responsiveness['coupon_disc'] + product_responsiveness['coupon_match_disc']
    product_responsiveness['promo_share'] = (product_responsiveness['retail_disc'] / product_responsiveness['sales_value'] * 100).round(1)
    product_responsiveness['coupon_share'] = ((product_responsiveness['coupon_disc'] + product_responsiveness['coupon_match_disc']) / product_responsiveness['sales_value'] * 100).round(1)
    product_responsiveness['has_coupon'] = (product_responsiveness['coupon_disc'] + product_responsiveness['coupon_match_disc']) > 0
    product_responsiveness['has_promo'] = product_responsiveness['retail_disc'] > 0
    
    # Top responsive products
    top_coupon_products = product_responsiveness[product_responsiveness['has_coupon']].nlargest(20, 'coupon_share')
    top_promo_products = product_responsiveness[product_responsiveness['has_promo']].nlargest(20, 'promo_share')
    
    # QUESTION 4: Redemption rates by category and store
    # By category
    category_analysis = tx_prod.groupby('product_category').agg({
        'sales_value': 'sum',
        'coupon_disc': 'sum',
        'coupon_match_disc': 'sum',
        'retail_disc': 'sum'
    }).reset_index()
    category_analysis['coupon_share'] = ((category_analysis['coupon_disc'] + category_analysis['coupon_match_disc']) / category_analysis['sales_value'] * 100).round(1)
    category_analysis['promo_share'] = (category_analysis['retail_disc'] / category_analysis['sales_value'] * 100).round(1)
    category_analysis = category_analysis.nlargest(15, 'sales_value')
    
    # By store
    store_analysis = tx_prod.groupby('store_id').agg({
        'sales_value': 'sum',
        'coupon_disc': 'sum',
        'coupon_match_disc': 'sum',
        'retail_disc': 'sum',
        'household_id': 'nunique'
    }).reset_index()
    store_analysis['coupon_share'] = ((store_analysis['coupon_disc'] + store_analysis['coupon_match_disc']) / store_analysis['sales_value'] * 100).round(1)
    store_analysis['promo_share'] = (store_analysis['retail_disc'] / store_analysis['sales_value'] * 100).round(1)
    store_analysis = store_analysis.nlargest(15, 'sales_value')
    
    # QUESTION 5: Manufacturer Success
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
    top_manufacturers = mfg_analysis.nlargest(15, 'sales_value')
    
    # QUESTION 6: Discount Depth and Frequency
    transactions['total_discount'] = transactions['retail_disc'] + transactions['coupon_disc'] + transactions['coupon_match_disc']
    transactions['discount_depth'] = (transactions['total_discount'] / transactions['sales_value']).clip(lower=0).fillna(0)
    
    # Discount depth buckets
    bins = [0, 0.05, 0.10, 0.20, 0.50, 1.0, float('inf')]
    labels = ['0-5%','5-10%','10-20%','20-50%','50-100%','>100%']
    transactions['discount_bucket'] = pd.cut(transactions['discount_depth'], bins=bins, labels=labels, include_lowest=True)
    discount_analysis = transactions.groupby('discount_bucket').agg({
        'product_id': 'count',
        'sales_value': ['sum', 'mean'],
        'quantity': 'sum'
    }).round(2)
    discount_analysis.columns = ['transactions', 'total_sales', 'avg_sales', 'total_quantity']
    discount_analysis = discount_analysis.reset_index()
    
    # Promotion frequency analysis
    promo_frequency = promotions.groupby('product_id').size().reset_index(name='promo_weeks')
    promo_frequency_analysis = promo_frequency.groupby('promo_weeks').size().reset_index(name='product_count')
    
    # Convert to JavaScript format
    js_data = {
        'campaignSummary': campaign_summary.to_dict('records'),
        'campaignsByStore': campaigns_by_store_pivot,
        'householdEngagement': {
            'totalHouseholds': int(total_households),
            'couponHouseholds': int(coupon_households),
            'couponEngagementRate': float(coupon_engagement_rate),
            'promoHouseholds': int(promo_households),
            'promoEngagementRate': float(promo_engagement_rate)
        },
        'purchasingBehavior': {
            'withCoupons': round(with_coupons, 2),
            'withoutCoupons': round(without_coupons, 2),
            'withPromotions': round(with_promotions, 2),
            'withoutPromotions': round(without_promotions, 2)
        },
        'topCouponProducts': top_coupon_products.to_dict('records'),
        'topPromoProducts': top_promo_products.to_dict('records'),
        'categoryAnalysis': category_analysis.to_dict('records'),
        'storeAnalysis': store_analysis.to_dict('records'),
        'topManufacturers': top_manufacturers.to_dict('records'),
        'discountAnalysis': discount_analysis.to_dict('records'),
        'promoFrequencyAnalysis': promo_frequency_analysis.to_dict('records'),
        'totalTransactions': int(len(transactions)),
        'totalSales': float(transactions['sales_value'].sum())
    }
    
    return js_data

def create_comprehensive_html():
    """Create HTML that directly answers all questions"""
    
    js_data = load_comprehensive_analysis()
    js_data_str = json.dumps(js_data, indent=2)
    
    html_template = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Complete Journey Analytics - Executive Summary</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f8f9fa; }}
        .question-section {{ margin-bottom: 3rem; padding: 2rem; background: white; border-radius: 0.5rem; box-shadow: 0 0.125rem 0.25rem rgba(0,0,0,0.075); }}
        .question-title {{ color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 0.5rem; margin-bottom: 1.5rem; }}
        .metric-card {{ text-align: center; padding: 1rem; background: #f8f9fa; border-radius: 0.5rem; margin: 0.5rem; }}
        .metric-value {{ font-size: 2rem; font-weight: bold; color: #2c3e50; }}
        .metric-label {{ color: #6c757d; font-size: 0.9rem; }}
        canvas {{ max-width: 100%; height: 300px; }}
        table {{ font-size: 0.9rem; }}
        .highlight {{ background-color: #fff3cd; }}
    </style>
</head>
<body>
    <div class="container mt-4">
        <h1 class="text-center mb-5">Complete Journey Analytics - Executive Summary</h1>
        
        <!-- QUESTION 1: Campaign Analysis -->
        <div class="question-section">
            <h2 class="question-title">1. Campaign Analysis: Types, Durations & Store Variations</h2>
            <div class="row mb-4">
                <div class="col-md-6">
                    <canvas id="campaignTypesChart"></canvas>
                </div>
                <div class="col-md-6">
                    <canvas id="campaignDurationChart"></canvas>
                </div>
            </div>
            <div class="row">
                <div class="col-12">
                    <h4>Campaign Summary</h4>
                    <table class="table table-striped" id="campaignSummaryTable"></table>
                </div>
            </div>
        </div>

        <!-- QUESTION 2: Household Engagement -->
        <div class="question-section">
            <h2 class="question-title">2. Household Engagement with Coupons & Promotions</h2>
            <div class="row mb-4">
                <div class="col-md-3">
                    <div class="metric-card">
                        <div class="metric-value" id="total-households">0</div>
                        <div class="metric-label">Total Households</div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="metric-card">
                        <div class="metric-value" id="coupon-households">0</div>
                        <div class="metric-label">Coupon Engaged</div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="metric-card">
                        <div class="metric-value" id="promo-households">0</div>
                        <div class="metric-label">Promotion Engaged</div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="metric-card">
                        <div class="metric-value" id="engagement-rate">0%</div>
                        <div class="metric-label">Combined Engagement</div>
                    </div>
                </div>
            </div>
            <div class="row">
                <div class="col-md-6">
                    <canvas id="purchasingBehaviorChart"></canvas>
                </div>
                <div class="col-md-6">
                    <canvas id="engagementChart"></canvas>
                </div>
            </div>
        </div>

        <!-- QUESTION 3: Product Responsiveness -->
        <div class="question-section">
            <h2 class="question-title">3. Most Responsive Products to Coupons & Promotions</h2>
            <div class="row">
                <div class="col-md-6">
                    <h4>Top Products by Coupon Responsiveness</h4>
                    <table class="table table-striped" id="couponProductsTable"></table>
                </div>
                <div class="col-md-6">
                    <h4>Top Products by Promotion Responsiveness</h4>
                    <table class="table table-striped" id="promoProductsTable"></table>
                </div>
            </div>
        </div>

        <!-- QUESTION 4: Redemption Rates by Category & Store -->
        <div class="question-section">
            <h2 class="question-title">4. Redemption Rates by Product Category & Store Location</h2>
            <div class="row">
                <div class="col-md-6">
                    <canvas id="categoryChart"></canvas>
                </div>
                <div class="col-md-6">
                    <canvas id="storeChart"></canvas>
                </div>
            </div>
        </div>

        <!-- QUESTION 5: Manufacturer Success -->
        <div class="question-section">
            <h2 class="question-title">5. Manufacturer Success with Promotions & Coupons</h2>
            <div class="row">
                <div class="col-12">
                    <table class="table table-striped" id="manufacturersTable"></table>
                </div>
            </div>
        </div>

        <!-- QUESTION 6: Discount Depth & Frequency -->
        <div class="question-section">
            <h2 class="question-title">6. Role of Discount Depth & Frequency in Response</h2>
            <div class="row">
                <div class="col-md-6">
                    <canvas id="discountDepthChart"></canvas>
                </div>
                <div class="col-md-6">
                    <canvas id="promoFrequencyChart"></canvas>
                </div>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        const data = {js_data_str};
        
        document.addEventListener('DOMContentLoaded', function() {{
            loadAllCharts();
            loadAllTables();
        }});

        function loadAllCharts() {{
            createCampaignTypesChart();
            createCampaignDurationChart();
            createPurchasingBehaviorChart();
            createEngagementChart();
            createCategoryChart();
            createStoreChart();
            createDiscountDepthChart();
            createPromoFrequencyChart();
        }}

        function loadAllTables() {{
            loadCampaignSummaryTable();
            loadCouponProductsTable();
            loadPromoProductsTable();
            loadManufacturersTable();
        }}

        // Chart functions
        function createCampaignTypesChart() {{
            const ctx = document.getElementById('campaignTypesChart').getContext('2d');
            new Chart(ctx, {{
                type: 'bar',
                data: {{
                    labels: data.campaignSummary.map(c => c.campaign_type),
                    datasets: [{{
                        label: 'Number of Campaigns',
                        data: data.campaignSummary.map(c => c.count),
                        backgroundColor: 'rgba(52, 152, 219, 0.8)',
                        borderColor: 'rgba(52, 152, 219, 1)',
                        borderWidth: 1
                    }}]
                }},
                options: {{ responsive: true, scales: {{ y: {{ beginAtZero: true }} }} }}
            }});
        }}

        function createCampaignDurationChart() {{
            const ctx = document.getElementById('campaignDurationChart').getContext('2d');
            new Chart(ctx, {{
                type: 'bar',
                data: {{
                    labels: data.campaignSummary.map(c => c.campaign_type),
                    datasets: [{{
                        label: 'Average Duration (Days)',
                        data: data.campaignSummary.map(c => c.avg_duration),
                        backgroundColor: 'rgba(46, 204, 113, 0.8)',
                        borderColor: 'rgba(46, 204, 113, 1)',
                        borderWidth: 1
                    }}]
                }},
                options: {{ responsive: true, scales: {{ y: {{ beginAtZero: true }} }} }}
            }});
        }}

        function createPurchasingBehaviorChart() {{
            const ctx = document.getElementById('purchasingBehaviorChart').getContext('2d');
            new Chart(ctx, {{
                type: 'bar',
                data: {{
                    labels: ['With Coupons', 'Without Coupons', 'With Promotions', 'Without Promotions'],
                    datasets: [{{
                        label: 'Average Transaction Value ($)',
                        data: [
                            data.purchasingBehavior.withCoupons,
                            data.purchasingBehavior.withoutCoupons,
                            data.purchasingBehavior.withPromotions,
                            data.purchasingBehavior.withoutPromotions
                        ],
                        backgroundColor: ['rgba(231, 76, 60, 0.8)', 'rgba(149, 165, 166, 0.8)', 'rgba(52, 152, 219, 0.8)', 'rgba(149, 165, 166, 0.8)'],
                        borderColor: ['rgba(231, 76, 60, 1)', 'rgba(149, 165, 166, 1)', 'rgba(52, 152, 219, 1)', 'rgba(149, 165, 166, 1)'],
                        borderWidth: 1
                    }}]
                }},
                options: {{ responsive: true, scales: {{ y: {{ beginAtZero: true }} }} }}
            }});
        }}

        function createEngagementChart() {{
            const ctx = document.getElementById('engagementChart').getContext('2d');
            new Chart(ctx, {{
                type: 'doughnut',
                data: {{
                    labels: ['Coupon Engaged', 'Promotion Engaged', 'Not Engaged'],
                    datasets: [{{
                        data: [
                            data.householdEngagement.couponHouseholds,
                            data.householdEngagement.promoHouseholds - data.householdEngagement.couponHouseholds,
                            data.householdEngagement.totalHouseholds - data.householdEngagement.promoHouseholds
                        ],
                        backgroundColor: ['rgba(52, 152, 219, 0.8)', 'rgba(46, 204, 113, 0.8)', 'rgba(149, 165, 166, 0.8)'],
                        borderColor: ['rgba(52, 152, 219, 1)', 'rgba(46, 204, 113, 1)', 'rgba(149, 165, 166, 1)'],
                        borderWidth: 1
                    }}]
                }},
                options: {{ responsive: true }}
            }});
        }}

        function createCategoryChart() {{
            const ctx = document.getElementById('categoryChart').getContext('2d');
            new Chart(ctx, {{
                type: 'bar',
                data: {{
                    labels: data.categoryAnalysis.slice(0, 10).map(c => c.product_category),
                    datasets: [{{
                        label: 'Coupon Share (%)',
                        data: data.categoryAnalysis.slice(0, 10).map(c => c.coupon_share),
                        backgroundColor: 'rgba(231, 76, 60, 0.8)',
                        borderColor: 'rgba(231, 76, 60, 1)',
                        borderWidth: 1
                    }}, {{
                        label: 'Promotion Share (%)',
                        data: data.categoryAnalysis.slice(0, 10).map(c => c.promo_share),
                        backgroundColor: 'rgba(52, 152, 219, 0.8)',
                        borderColor: 'rgba(52, 152, 219, 1)',
                        borderWidth: 1
                    }}]
                }},
                options: {{ responsive: true, scales: {{ y: {{ beginAtZero: true }} }} }}
            }});
        }}

        function createStoreChart() {{
            const ctx = document.getElementById('storeChart').getContext('2d');
            new Chart(ctx, {{
                type: 'scatter',
                data: {{
                    datasets: [{{
                        label: 'Stores',
                        data: data.storeAnalysis.map(s => ({{
                            x: s.coupon_share,
                            y: s.promo_share,
                            label: `Store ${{s.store_id}}`
                        }})),
                        backgroundColor: 'rgba(52, 152, 219, 0.8)',
                        borderColor: 'rgba(52, 152, 219, 1)',
                        borderWidth: 1
                    }}]
                }},
                options: {{
                    responsive: true,
                    scales: {{
                        x: {{ title: {{ display: true, text: 'Coupon Share (%)' }} }},
                        y: {{ title: {{ display: true, text: 'Promotion Share (%)' }} }}
                    }}
                }}
            }});
        }}

        function createDiscountDepthChart() {{
            const ctx = document.getElementById('discountDepthChart').getContext('2d');
            new Chart(ctx, {{
                type: 'bar',
                data: {{
                    labels: data.discountAnalysis.map(d => d.discount_bucket),
                    datasets: [{{
                        label: 'Number of Transactions',
                        data: data.discountAnalysis.map(d => d.transactions),
                        backgroundColor: 'rgba(155, 89, 182, 0.8)',
                        borderColor: 'rgba(155, 89, 182, 1)',
                        borderWidth: 1
                    }}]
                }},
                options: {{ responsive: true, scales: {{ y: {{ beginAtZero: true }} }} }}
            }});
        }}

        function createPromoFrequencyChart() {{
            const ctx = document.getElementById('promoFrequencyChart').getContext('2d');
            new Chart(ctx, {{
                type: 'line',
                data: {{
                    labels: data.promoFrequencyAnalysis.map(p => `${{p.promo_weeks}} weeks`),
                    datasets: [{{
                        label: 'Number of Products',
                        data: data.promoFrequencyAnalysis.map(p => p.product_count),
                        backgroundColor: 'rgba(230, 126, 34, 0.8)',
                        borderColor: 'rgba(230, 126, 34, 1)',
                        borderWidth: 2,
                        fill: false
                    }}]
                }},
                options: {{ responsive: true, scales: {{ y: {{ beginAtZero: true }} }} }}
            }});
        }}

        // Table functions
        function loadCampaignSummaryTable() {{
            const tbody = document.querySelector('#campaignSummaryTable tbody') || document.querySelector('#campaignSummaryTable');
            let html = '<thead><tr><th>Campaign Type</th><th>Count</th><th>Avg Duration</th><th>Min Duration</th><th>Max Duration</th></tr></thead><tbody>';
            data.campaignSummary.forEach(c => {{
                html += `<tr><td>${{c.campaign_type}}</td><td>${{c.count}}</td><td>${{c.avg_duration}} days</td><td>${{c.min_duration}} days</td><td>${{c.max_duration}} days</td></tr>`;
            }});
            html += '</tbody>';
            tbody.innerHTML = html;
        }}

        function loadCouponProductsTable() {{
            const tbody = document.querySelector('#couponProductsTable tbody') || document.querySelector('#couponProductsTable');
            let html = '<thead><tr><th>Product</th><th>Category</th><th>Coupon Share %</th><th>Sales</th></tr></thead><tbody>';
            data.topCouponProducts.slice(0, 10).forEach(p => {{
                const productName = `${{p.brand}} ${{p.product_type}} ${{p.package_size}}`.trim();
                html += `<tr><td>${{productName}}</td><td>${{p.product_category}}</td><td>${{p.coupon_share}}%</td><td>$${{p.sales_value.toLocaleString()}}</td></tr>`;
            }});
            html += '</tbody>';
            tbody.innerHTML = html;
        }}

        function loadPromoProductsTable() {{
            const tbody = document.querySelector('#promoProductsTable tbody') || document.querySelector('#promoProductsTable');
            let html = '<thead><tr><th>Product</th><th>Category</th><th>Promo Share %</th><th>Sales</th></tr></thead><tbody>';
            data.topPromoProducts.slice(0, 10).forEach(p => {{
                const productName = `${{p.brand}} ${{p.product_type}} ${{p.package_size}}`.trim();
                html += `<tr><td>${{productName}}</td><td>${{p.product_category}}</td><td>${{p.promo_share}}%</td><td>$${{p.sales_value.toLocaleString()}}</td></tr>`;
            }});
            html += '</tbody>';
            tbody.innerHTML = html;
        }}

        function loadManufacturersTable() {{
            const tbody = document.querySelector('#manufacturersTable tbody') || document.querySelector('#manufacturersTable');
            let html = '<thead><tr><th>Manufacturer</th><th>Brand</th><th>Sales</th><th>Coupon Usage %</th><th>Discount Rate %</th><th>Redemptions</th></tr></thead><tbody>';
            data.topManufacturers.forEach(m => {{
                html += `<tr><td>${{m.manufacturer_id}}</td><td>${{m.brand}}</td><td>$${{m.sales_value.toLocaleString()}}</td><td>${{m.coupon_usage_rate}}%</td><td>${{m.discount_rate}}%</td><td>${{m.coupon_redemptions.toLocaleString()}}</td></tr>`;
            }});
            html += '</tbody>';
            tbody.innerHTML = html;
        }}

        // Update metrics
        document.getElementById('total-households').textContent = data.householdEngagement.totalHouseholds.toLocaleString();
        document.getElementById('coupon-households').textContent = data.householdEngagement.couponHouseholds.toLocaleString();
        document.getElementById('promo-households').textContent = data.householdEngagement.promoHouseholds.toLocaleString();
        document.getElementById('engagement-rate').textContent = Math.round((data.householdEngagement.promoHouseholds / data.householdEngagement.totalHouseholds) * 100) + '%';
    </script>
</body>
</html>'''
    
    with open('comprehensive_analysis_dashboard.html', 'w') as f:
        f.write(html_template)
    
    print("Created comprehensive_analysis_dashboard.html!")
    print(f"Total households: {js_data['householdEngagement']['totalHouseholds']:,}")
    print(f"Coupon engagement: {js_data['householdEngagement']['couponEngagementRate']}%")
    print(f"Promotion engagement: {js_data['householdEngagement']['promoEngagementRate']}%")

if __name__ == "__main__":
    create_comprehensive_html()
