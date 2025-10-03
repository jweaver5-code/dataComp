import json
import os

def fix_dashboard_data():
    """Fix the dashboard to ensure all data is showing"""
    
    print("Fixing dashboard data display...")
    
    # Load the before/after data
    with open('../outputs/before_after_visualization_data.json', 'r') as f:
        before_after_data = json.load(f)
    
    # Read the current index.html
    with open('../index.html', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Check if dashboardData exists
    if 'const dashboardData =' not in content:
        print("ERROR: dashboardData not found in index.html")
        return
    
    # Find the dashboardData section and add before/after data
    start_pos = content.find('const dashboardData =')
    if start_pos == -1:
        print("Could not find dashboardData")
        return
    
    # Find the end of the dashboardData object
    brace_count = 0
    i = start_pos + len('const dashboardData = ')
    while i < len(content):
        if content[i] == '{':
            brace_count += 1
        elif content[i] == '}':
            brace_count -= 1
            if brace_count == 0:
                break
        i += 1
    
    # Insert before/after data
    before_after_json = f',\n        "before_after_data": {json.dumps(before_after_data["products"])},\n        "before_after_summary": {json.dumps(before_after_data["summary_stats"])}'
    new_content = content[:i] + before_after_json + content[i:]
    
    # Add the before/after section to HTML
    before_after_html = '''
        <!-- Before/After Sales Analysis Section -->
        <div class="row mb-5">
            <div class="col-12">
                <h2 class="section-title">Top 20 Products: Sales Before vs After Coupons & Promotions</h2>
            </div>
            
            <!-- Summary Cards -->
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
                    <h3 id="avgLift">-</h3>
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
        '''
    
    # Insert before discount analysis section
    insert_pos = new_content.find('<!-- Discount Analysis Section -->')
    if insert_pos != -1:
        new_content = new_content[:insert_pos] + before_after_html + '\n        ' + new_content[insert_pos:]
    
    # Add before/after chart initialization
    chart_js = '''
        function initializeBeforeAfterCharts() {
            // Before vs After Chart
            const beforeAfterCtx = document.getElementById('beforeAfterChart').getContext('2d');
            new Chart(beforeAfterCtx, {
                type: 'bar',
                data: {
                    labels: dashboardData.before_after_data.map(p => p.product_name.length > 25 ? p.product_name.substring(0, 25) + '...' : p.product_name),
                    datasets: [{
                        label: 'Baseline Sales (No Discount)',
                        data: dashboardData.before_after_data.map(p => p.baseline_sales),
                        backgroundColor: 'rgba(54, 162, 235, 0.8)',
                        borderColor: 'rgba(54, 162, 235, 1)',
                        borderWidth: 1
                    }, {
                        label: 'Promotional Sales (With Discount)',
                        data: dashboardData.before_after_data.map(p => p.promotional_sales),
                        backgroundColor: 'rgba(255, 99, 132, 0.8)',
                        borderColor: 'rgba(255, 99, 132, 1)',
                        borderWidth: 1
                    }]
                },
                options: {
                    responsive: true,
                    scales: {
                        y: {
                            beginAtZero: true,
                            stacked: false
                        }
                    },
                    plugins: {
                        legend: {
                            position: 'top'
                        }
                    }
                }
            });
            
            // Promotional Share Chart
            const promotionalShareCtx = document.getElementById('promotionalShareChart').getContext('2d');
            new Chart(promotionalShareCtx, {
                type: 'bar',
                data: {
                    labels: dashboardData.before_after_data.map(p => p.product_name.length > 20 ? p.product_name.substring(0, 20) + '...' : p.product_name),
                    datasets: [{
                        label: 'Promotional Share (%)',
                        data: dashboardData.before_after_data.map(p => p.promotional_share),
                        backgroundColor: 'rgba(75, 192, 192, 0.8)',
                        borderColor: 'rgba(75, 192, 192, 1)',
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
                    },
                    plugins: {
                        legend: {
                            display: false
                        }
                    }
                }
            });
            
            // Populate table
            const tbody = document.getElementById('beforeAfterTableBody');
            tbody.innerHTML = '';
            dashboardData.before_after_data.forEach(product => {
                const row = tbody.insertRow();
                row.innerHTML = `
                    <td>${product.product_name}</td>
                    <td>${product.department}</td>
                    <td>$${product.baseline_sales.toLocaleString()}</td>
                    <td>$${product.promotional_sales.toLocaleString()}</td>
                    <td>$${product.total_sales.toLocaleString()}</td>
                    <td>${product.promotional_share}%</td>
                    <td>$${product.sales_lift.toLocaleString()}</td>
                    <td>${product.promotional_discount_rate}%</td>
                `;
            });
        }
        
        function populateBeforeAfterMetrics() {
            document.getElementById('baselineSales').textContent = '$' + dashboardData.before_after_summary.total_baseline_sales.toLocaleString();
            document.getElementById('promotionalSales').textContent = '$' + dashboardData.before_after_summary.total_promotional_sales.toLocaleString();
            document.getElementById('promotionalShare').textContent = dashboardData.before_after_summary.promotional_share + '%';
            document.getElementById('avgLift').textContent = dashboardData.before_after_summary.avg_lift_percent + '%';
        }
    '''
    
    # Add function call to initializeCharts
    init_charts_pos = new_content.find('function initializeCharts() {')
    if init_charts_pos != -1:
        # Find the end of initializeCharts function
        brace_count = 0
        i = init_charts_pos + len('function initializeCharts() {')
        while i < len(new_content):
            if new_content[i] == '{':
                brace_count += 1
            elif new_content[i] == '}':
                brace_count -= 1
                if brace_count == 0:
                    break
            i += 1
        
        # Insert function calls
        function_calls = '\n            initializeBeforeAfterCharts();\n            populateBeforeAfterMetrics();\n        '
        new_content = new_content[:i] + function_calls + new_content[i:]
    
    # Add the chart functions before closing script
    script_end = new_content.find('</script>')
    if script_end != -1:
        new_content = new_content[:script_end] + chart_js + '\n    ' + new_content[script_end:]
    
    # Write the fixed content
    with open('../index.html', 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    print("Dashboard data fixed! All data should now be showing.")

if __name__ == "__main__":
    fix_dashboard_data()
