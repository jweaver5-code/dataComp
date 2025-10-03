import pandas as pd
import os
import json

DATA_DIR = "../completejourney_py/completejourney_py/data"

def add_pie_chart_safely():
    """Add campaign pie chart safely without breaking existing data"""
    
    print("Adding campaign pie chart safely...")
    
    # Load campaign data
    campaign_desc = pd.read_parquet(os.path.join(DATA_DIR, "campaign_descriptions.parquet"))
    
    # Count campaign instances by type
    campaign_counts = campaign_desc.groupby('campaign_type').size().reset_index()
    campaign_counts.columns = ['campaign_type', 'count']
    
    # Calculate percentages
    total_campaigns = campaign_counts['count'].sum()
    campaign_counts['percentage'] = (campaign_counts['count'] / total_campaigns * 100).round(1)
    
    # Read the current index.html
    with open('../index.html', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Find the dashboardData section and add campaign counts
    start_pos = content.find('const dashboardData =')
    if start_pos == -1:
        print("Could not find dashboardData section")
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
    
    # Insert campaign counts data
    campaign_counts_json = f',\n        "campaign_counts": {json.dumps(campaign_counts.to_dict("records"))}'
    new_content = content[:i] + campaign_counts_json + content[i:]
    
    # Add pie chart section after the title but before engagement analysis
    engagement_section = new_content.find('<!-- Engagement Analysis -->')
    if engagement_section == -1:
        print("Could not find engagement section")
        return
    
    pie_chart_section = '''
        <!-- Campaign Distribution -->
        <div class="row mb-5">
            <div class="col-12">
                <h2 class="section-title">Campaign Distribution</h2>
            </div>
            <div class="col-md-6">
                <div class="chart-container">
                    <h4>Campaign Instances by Type</h4>
                    <canvas id="campaignPieChart"></canvas>
                </div>
            </div>
            <div class="col-md-6">
                <div class="table-responsive">
                    <h4>Campaign Counts & Percentages</h4>
                    <div class="table-responsive">
                        <table class="table table-striped" id="campaignCountsTable">
                            <thead>
                                <tr>
                                    <th>Campaign Type</th>
                                    <th>Number of Campaigns</th>
                                    <th>Percentage</th>
                                </tr>
                            </thead>
                            <tbody id="campaignCountsTableBody">
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>
        
        '''
    
    new_content = new_content[:engagement_section] + pie_chart_section + new_content[engagement_section:]
    
    # Add pie chart initialization function
    pie_chart_function = '''
        function initializeCampaignPieChart() {
            // Campaign Pie Chart
            const campaignPieCtx = document.getElementById('campaignPieChart').getContext('2d');
            new Chart(campaignPieCtx, {
                type: 'pie',
                data: {
                    labels: dashboardData.campaign_counts.map(c => c.campaign_type),
                    datasets: [{
                        data: dashboardData.campaign_counts.map(c => c.count),
                        backgroundColor: [
                            'rgba(255, 99, 132, 0.8)',
                            'rgba(54, 162, 235, 0.8)',
                            'rgba(255, 205, 86, 0.8)',
                            'rgba(75, 192, 192, 0.8)',
                            'rgba(153, 102, 255, 0.8)',
                            'rgba(255, 159, 64, 0.8)'
                        ],
                        borderColor: [
                            'rgba(255, 99, 132, 1)',
                            'rgba(54, 162, 235, 1)',
                            'rgba(255, 205, 86, 1)',
                            'rgba(75, 192, 192, 1)',
                            'rgba(153, 102, 255, 1)',
                            'rgba(255, 159, 64, 1)'
                        ],
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            position: 'bottom'
                        },
                        tooltip: {
                            callbacks: {
                                label: function(context) {
                                    const label = context.label || '';
                                    const value = context.parsed;
                                    const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                    const percentage = ((value / total) * 100).toFixed(1);
                                    return label + ': ' + value + ' campaigns (' + percentage + '%)';
                                }
                            }
                        }
                    }
                }
            });
            
            // Populate campaign counts table
            const campaignCountsTbody = document.getElementById('campaignCountsTableBody');
            campaignCountsTbody.innerHTML = '';
            dashboardData.campaign_counts.forEach(campaign => {
                const row = campaignCountsTbody.insertRow();
                row.innerHTML = `
                    <td>${campaign.campaign_type}</td>
                    <td>${campaign.count.toLocaleString()}</td>
                    <td>${campaign.percentage}%</td>
                `;
            });
        }
        
        '''
    
    # Add the pie chart function call to initializeCharts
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
        
        # Insert pie chart initialization
        pie_chart_call = '\n            initializeCampaignPieChart();\n        '
        new_content = new_content[:i] + pie_chart_call + new_content[i:]
    
    # Add the pie chart function before the closing script tag
    script_end = new_content.find('</script>')
    if script_end != -1:
        new_content = new_content[:script_end] + pie_chart_function + '\n    ' + new_content[script_end:]
    
    # Write the updated content
    with open('../index.html', 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    print("Campaign pie chart added safely!")
    print("Campaign distribution:")
    for _, row in campaign_counts.iterrows():
        print(f"  {row['campaign_type']}: {row['count']} campaigns ({row['percentage']}%)")

if __name__ == "__main__":
    add_pie_chart_safely()
