import json
import os

def update_index_with_before_after():
    """Update index.html to include before/after sales visualization"""
    
    print("Updating index.html with before/after sales visualization...")
    
    # Load the visualization data
    with open('../outputs/before_after_visualization_data.json', 'r') as f:
        data = json.load(f)
    
    summary_stats = data['summary_stats']
    products = data['products']
    
    # Create the HTML section
    visualization_html = f"""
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
    
    # Create JavaScript for the charts
    chart_js = f"""
        // Before/After Sales Data
        const beforeAfterData = {json.dumps(products)};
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
    
    # Read current index.html
    with open('../index.html', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Find the position to insert the new section (after manufacturer analysis)
    insert_position = content.find('<!-- Discount Analysis Section -->')
    
    if insert_position != -1:
        # Insert the new section before discount analysis
        new_content = content[:insert_position] + visualization_html + '\n        ' + content[insert_position:]
        
        # Add the JavaScript function to the initializeCharts function
        js_insert_position = new_content.find('function initializeCharts() {')
        if js_insert_position != -1:
            # Find the end of the initializeCharts function
            js_end_position = new_content.find('}', js_insert_position)
            if js_end_position != -1:
                # Insert the new chart initialization
                new_content = new_content[:js_end_position] + '\n            initializeBeforeAfterCharts();\n        ' + new_content[js_end_position:]
        
        # Add the new JavaScript function
        script_end_position = new_content.find('</script>')
        if script_end_position != -1:
            new_content = new_content[:script_end_position] + '\n        ' + chart_js + '\n    ' + new_content[script_end_position:]
        
        # Write the updated content
        with open('../index.html', 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        print("Successfully updated index.html with before/after sales visualization!")
    else:
        print("Could not find insertion point in index.html")

if __name__ == "__main__":
    update_index_with_before_after()
