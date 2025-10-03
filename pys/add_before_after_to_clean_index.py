import json
import os

def add_before_after_to_clean_index():
    """Add before/after visualization to the clean index.html"""
    
    print("Adding before/after visualization to clean index.html...")
    
    # Load the visualization data
    with open('../outputs/before_after_visualization_data.json', 'r') as f:
        data = json.load(f)
    
    summary_stats = data['summary_stats']
    products = data['products']
    
    # Read the clean index.html
    with open('../index.html', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Find where to insert the new section (before Discount Analysis)
    insert_marker = '<!-- Discount Analysis Section -->'
    insert_position = content.find(insert_marker)
    
    if insert_position == -1:
        print("Could not find insertion point")
        return
    
    # Create the HTML section
    before_after_section = f"""
        <!-- Before/After Sales Analysis Section -->
        <div class="row mb-5">
            <div class="col-12">
                <h2 class="section-title">Top 20 Products: Sales Before vs After Coupons & Promotions</h2>
            </div>
            
            <!-- Summary Cards -->
            <div class="col-md-3">
                <div class="metric-card text-center">
                    <h3>${summary_stats['total_baseline_sales']:,.0f}</h3>
                    <p>Baseline Sales<br>(No Discount)</p>
                </div>
            </div>
            <div class="col-md-3">
                <div class="metric-card text-center">
                    <h3>${summary_stats['total_promotional_sales']:,.0f}</h3>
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
    
    # Insert the section
    new_content = content[:insert_position] + before_after_section + content[insert_position:]
    
    # Find the dashboardData section and add before/after data
    data_section = 'const dashboardData = {json.dumps(dashboard_data)};'
    data_insert_position = new_content.find('const dashboardData =')
    
    if data_insert_position != -1:
        # Find the end of the dashboardData object
        brace_count = 0
        start_pos = data_insert_position + len('const dashboardData = ')
        i = start_pos
        while i < len(new_content):
            if new_content[i] == '{':
                brace_count += 1
            elif new_content[i] == '}':
                brace_count -= 1
                if brace_count == 0:
                    break
            i += 1
        
        # Insert before/after data
        before_after_data = f',\n        "before_after_data": {json.dumps(products)},\n        "before_after_summary": {json.dumps(summary_stats)}'
        new_content = new_content[:i] + before_after_data + new_content[i:]
    
    # Add the chart initialization function
    chart_function = '''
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
    '''
    
    # Add the function to the initializeCharts function
    init_charts_pos = new_content.find('function initializeCharts() {')
    if init_charts_pos != -1:
        # Find the end of initializeCharts function
        brace_count = 0
        start_pos = init_charts_pos + len('function initializeCharts() {')
        i = start_pos
        while i < len(new_content):
            if new_content[i] == '{':
                brace_count += 1
            elif new_content[i] == '}':
                brace_count -= 1
                if brace_count == 0:
                    break
            i += 1
        
        # Insert the function call
        function_call = '\n            initializeBeforeAfterCharts();\n        '
        new_content = new_content[:i] + function_call + new_content[i:]
    
    # Add the chart function before the closing script tag
    script_end = new_content.find('</script>')
    if script_end != -1:
        new_content = new_content[:script_end] + chart_function + '\n    ' + new_content[script_end:]
    
    # Write the updated content
    with open('../index.html', 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    print("Successfully added before/after visualization to index.html!")

if __name__ == "__main__":
    add_before_after_to_clean_index()
