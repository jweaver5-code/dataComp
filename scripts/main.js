// Complete Journey Analytics Dashboard - Main JavaScript

// Fallback values (will be overridden by CSVs if served via http)
const dashboardData = {
  // Overview metrics
  totalHouseholds: 2469,
  totalTransactions: 1469307,
  totalSales: 4596039.58,
  couponEngagement: 51.2,
  
  // Campaign data
  campaigns: {
    total: 27,
    types: [
      { type: 'Type B', count: 17, avgDuration: 36.6 },
      { type: 'Type C', count: 6, avgDuration: 74.5 },
      { type: 'Type A', count: 4, avgDuration: 49.0 }
    ],
    duration: {
      average: 46.9,
      median: 37,
      min: 32,
      max: 161
    }
  },
  
  // Department performance
  departments: [
    { name: 'FUEL', promoShare: 91.07, sales: 329594, couponRedemptions: 0 },
    { name: 'SEAFOOD-PCKGD', promoShare: 68.81, sales: 232283, couponRedemptions: 49581 },
    { name: 'MEAT-PCKGD', promoShare: 63.95, sales: 232283, couponRedemptions: 271691 },
    { name: 'GROCERY', promoShare: 57.94, sales: 2316394, couponRedemptions: 611020 },
    { name: 'MEAT', promoShare: 55.66, sales: 308575, couponRedemptions: 302822 },
    { name: 'PRODUCE', promoShare: 24.25, sales: 322859, couponRedemptions: 274476 },
    { name: 'DRUG GM', promoShare: 30.82, sales: 596827, couponRedemptions: 366752 },
    { name: 'DELI', promoShare: 42.45, sales: 148344, couponRedemptions: 0 },
    { name: 'NUTRITION', promoShare: 43.7, sales: 57261, couponRedemptions: 49613 },
    { name: 'COSMETICS', promoShare: 40.9, sales: 0, couponRedemptions: 93336 }
  ],
  
  // Store performance
  topStores: [
    { id: 406, couponTx: 740, name: 'Store 406' },
    { id: 367, couponTx: 676, name: 'Store 367' },
    { id: 427, couponTx: 617, name: 'Store 427' },
    { id: 362, couponTx: 534, name: 'Store 362' },
    { id: 31782, couponTx: 528, name: 'Store 31782' },
    { id: 321, couponTx: 454, name: 'Store 321' },
    { id: 368, couponTx: 445, name: 'Store 368' },
    { id: 408, couponTx: 445, name: 'Store 408' },
    { id: 323, couponTx: 427, name: 'Store 323' },
    { id: 327, couponTx: 399, name: 'Store 327' }
  ],
  
  // Manufacturer performance
  manufacturers: [
    { id: 69, brand: 'Private', department: 'GROCERY', sales: 1262305, discountRate: 15.0, couponRedemptions: 289385 },
    { id: 2, brand: 'National', department: 'PRODUCE', sales: 197928, discountRate: 10.9, couponRedemptions: 96942 },
    { id: 764, brand: 'National', department: 'GROCERY', sales: 95022, discountRate: 12.9, couponRedemptions: 23329 },
    { id: 103, brand: 'National', department: 'GROCERY', sales: 66110, discountRate: 37.4, couponRedemptions: 374 },
    { id: 1208, brand: 'National', department: 'GROCERY', sales: 63641, discountRate: 44.3, couponRedemptions: 1841 },
    { id: 544, brand: 'National', department: 'GROCERY', sales: 58121, discountRate: 12.1, couponRedemptions: 1230 },
    { id: 317, brand: 'National', department: 'GROCERY', sales: 56979, discountRate: 22.1, couponRedemptions: 21052 }
  ],
  
  // Discount depth analysis
  discountDepth: [
    { range: '0-5%', transactions: 747807, avgSales: 3.46 },
    { range: '5-10%', transactions: 64849, avgSales: 3.84 },
    { range: '10-20%', transactions: 151316, avgSales: 3.05 },
    { range: '20-50%', transactions: 277556, avgSales: 2.70 },
    { range: '50-100%', transactions: 183182, avgSales: 2.47 },
    { range: '>100%', transactions: 44597, avgSales: 2.09 }
  ],
  
  // Purchasing behavior
  purchasingBehavior: {
    withCoupons: { transactions: 21889, avgValue: 3.53, avgQuantity: 1.21 },
    withoutCoupons: { transactions: 1447418, avgValue: 3.12, avgQuantity: 105.63 },
    withPromotions: { transactions: 746192, avgValue: 3.17, avgQuantity: 203.67 },
    withoutPromotions: { transactions: 723115, avgValue: 3.09, avgQuantity: 1.31 }
  }
};

// Chart configurations
const chartConfigs = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      position: 'top',
    },
    tooltip: {
      mode: 'index',
      intersect: false,
    }
  }
};

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', async function() {
  try {
    // Attempt to load real CSVs when served via a local server
    await loadDashboardCSVs();
  } catch (e) {
    console.warn('Falling back to embedded data; to load CSVs, serve via http.');
  }
  initializeCharts();
  await loadTopProducts();
  updateMetrics();
});

async function loadCSV(path) {
  try {
    const res = await fetch(path);
    if (!res.ok) {
      throw new Error(`HTTP error! status: ${res.status}`);
    }
    const text = await res.text();
    const lines = text.trim().split(/\r?\n/);
    if (lines.length < 2) {
      console.warn(`CSV file ${path} has no data rows`);
      return [];
    }
    const [headerLine, ...rows] = lines;
    const headers = headerLine.split(',');
    return rows.map(r => {
      const cols = r.split(',');
      const obj = {};
      headers.forEach((h, i) => obj[h] = cols[i] || '');
      return obj;
    });
  } catch (error) {
    console.error(`Error loading CSV ${path}:`, error);
    return [];
  }
}

async function loadDashboardCSVs() {
  console.log('Loading dashboard CSVs...');
  
  // campaigns_summary.csv
  const campaigns = await loadCSV('outputs/campaigns_summary.csv');
  console.log('Campaigns loaded:', campaigns.length);
  if (campaigns.length) {
    dashboardData.campaigns.types = campaigns.map(r => ({
      type: r.campaign_type,
      count: Number(r.count),
      avgDuration: Number(Number(r.avg_duration_days).toFixed(1))
    }));
  }

  // department_promo_summary.csv
  const dept = await loadCSV('outputs/department_promo_summary.csv');
  if (dept.length) {
    dashboardData.departments = dept.map(r => ({
      name: r.department,
      promoShare: Number((Number(r.promo_share) * 100).toFixed(2)),
      sales: Number(r.sales),
      couponRedemptions: Number(r.coupon_redemptions)
    }));
  }

  // detailed_manufacturer_analysis.csv
  const mfg = await loadCSV('outputs/detailed_manufacturer_analysis.csv');
  if (mfg.length) {
    dashboardData.manufacturers = mfg
      .sort((a,b) => Number(b.sales_value) - Number(a.sales_value))
      .slice(0, 10)
      .map(m => ({
        id: Number(m.manufacturer_id),
        brand: m.brand,
        department: m.department,
        sales: Number(m.sales_value),
        discountRate: Number((Number(m.discount_rate) * 100).toFixed(1)),
        couponRedemptions: Number(m.coupon_redemptions),
        couponUsageRate: Number((Number(m.coupon_usage_rate) * 100).toFixed(1)),
        effectiveness: Number(Number(m.coupon_effectiveness).toFixed(2))
      }));
  }

  // discount_depth_summary.csv
  const depth = await loadCSV('outputs/discount_depth_summary.csv');
  if (depth.length) {
    dashboardData.discountDepth = depth.map(d => ({
      range: d.discount_bucket,
      transactions: Number(d.tx_count),
      avgSales: Number(Number(d.avg_sales).toFixed(2))
    }));
  }

  // purchasing_behavior.csv
  const pb = await loadCSV('outputs/purchasing_behavior.csv');
  if (pb.length) {
    const find = m => Number(pb.find(r => r.metric === m)?.avg_value || 0);
    dashboardData.purchasingBehavior = {
      withCoupons: { transactions: 0, avgValue: find('with_coupons'), avgQuantity: 0 },
      withoutCoupons: { transactions: 0, avgValue: find('without_coupons'), avgQuantity: 0 },
      withPromotions: { transactions: 0, avgValue: find('with_promotions'), avgQuantity: 0 },
      withoutPromotions: { transactions: 0, avgValue: find('without_promotions'), avgQuantity: 0 }
    }
  }
}

// Initialize all charts
function initializeCharts() {
  createPurchasingBehaviorChart();
  createDepartmentChart();
  createCampaignTypesChart();
  createPromoShareChart();
  createCouponRedemptionsChart();
  createManufacturerSalesChart();
  createDiscountStrategyChart();
}

// Purchasing Behavior Comparison Chart
function createPurchasingBehaviorChart() {
  const ctx = document.getElementById('purchasingBehaviorChart').getContext('2d');
  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: ['With Coupons', 'Without Coupons', 'With Promotions', 'Without Promotions'],
      datasets: [{
        label: 'Average Sales Value ($)',
        data: [
          dashboardData.purchasingBehavior.withCoupons.avgValue,
          dashboardData.purchasingBehavior.withoutCoupons.avgValue,
          dashboardData.purchasingBehavior.withPromotions.avgValue,
          dashboardData.purchasingBehavior.withoutPromotions.avgValue
        ],
        backgroundColor: [
          'rgba(54, 162, 235, 0.8)',
          'rgba(255, 99, 132, 0.8)',
          'rgba(75, 192, 192, 0.8)',
          'rgba(255, 205, 86, 0.8)'
        ],
        borderColor: [
          'rgba(54, 162, 235, 1)',
          'rgba(255, 99, 132, 1)',
          'rgba(75, 192, 192, 1)',
          'rgba(255, 205, 86, 1)'
        ],
        borderWidth: 1
      }]
    },
    options: {
      ...chartConfigs,
      scales: {
        y: {
          beginAtZero: true,
          title: {
            display: true,
            text: 'Average Sales Value ($)'
          }
        }
      }
    }
  });
}

// Department Performance Chart
function createDepartmentChart() {
  const ctx = document.getElementById('departmentChart').getContext('2d');
  const topDepartments = dashboardData.departments.slice(0, 6);
  
  new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: topDepartments.map(d => d.name),
      datasets: [{
        data: topDepartments.map(d => d.sales),
        backgroundColor: [
          '#FF6384',
          '#36A2EB',
          '#FFCE56',
          '#4BC0C0',
          '#9966FF',
          '#FF9F40'
        ],
        borderWidth: 2,
        borderColor: '#fff'
      }]
    },
    options: {
      ...chartConfigs,
      plugins: {
        ...chartConfigs.plugins,
        tooltip: {
          callbacks: {
            label: function(context) {
              const label = context.label || '';
              const value = context.parsed;
              const total = context.dataset.data.reduce((a, b) => a + b, 0);
              const percentage = ((value / total) * 100).toFixed(1);
              return `${label}: $${value.toLocaleString()} (${percentage}%)`;
            }
          }
        }
      }
    }
  });
}

// Campaign Types Chart
function createCampaignTypesChart() {
  const ctx = document.getElementById('campaignTypesChart').getContext('2d');
  
  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: dashboardData.campaigns.types.map(c => c.type),
      datasets: [{
        label: 'Number of Campaigns',
        data: dashboardData.campaigns.types.map(c => c.count),
        backgroundColor: 'rgba(54, 162, 235, 0.8)',
        borderColor: 'rgba(54, 162, 235, 1)',
        borderWidth: 1
      }, {
        label: 'Average Duration (days)',
        data: dashboardData.campaigns.types.map(c => c.avgDuration),
        backgroundColor: 'rgba(255, 99, 132, 0.8)',
        borderColor: 'rgba(255, 99, 132, 1)',
        borderWidth: 1,
        yAxisID: 'y1'
      }]
    },
    options: {
      ...chartConfigs,
      scales: {
        y: {
          type: 'linear',
          display: true,
          position: 'left',
          title: {
            display: true,
            text: 'Number of Campaigns'
          }
        },
        y1: {
          type: 'linear',
          display: true,
          position: 'right',
          title: {
            display: true,
            text: 'Average Duration (days)'
          },
          grid: {
            drawOnChartArea: false,
          },
        }
      }
    }
  });
}

// Promo Share Chart
function createPromoShareChart() {
  const ctx = document.getElementById('promoShareChart').getContext('2d');
  const topDepts = dashboardData.departments.slice(0, 8);
  
  new Chart(ctx, {
        type: 'bar',
    data: {
      labels: topDepts.map(d => d.name),
      datasets: [{
        label: 'Promo Share (%)',
        data: topDepts.map(d => d.promoShare),
        backgroundColor: 'rgba(75, 192, 192, 0.8)',
        borderColor: 'rgba(75, 192, 192, 1)',
        borderWidth: 1
      }]
    },
    options: {
      ...chartConfigs,
      scales: {
        y: {
          beginAtZero: true,
          max: 100,
          title: {
            display: true,
            text: 'Promo Share (%)'
          }
        }
      }
    }
  });
}

// Coupon Redemptions Chart
function createCouponRedemptionsChart() {
  const ctx = document.getElementById('couponRedemptionsChart').getContext('2d');
  const topDepts = dashboardData.departments.filter(d => d.couponRedemptions > 0).slice(0, 6);
  
  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: topDepts.map(d => d.name),
      datasets: [{
        label: 'Coupon Redemptions',
        data: topDepts.map(d => d.couponRedemptions),
        backgroundColor: 'rgba(255, 159, 64, 0.8)',
        borderColor: 'rgba(255, 159, 64, 1)',
        borderWidth: 1
      }]
    },
    options: {
      ...chartConfigs,
      scales: {
        y: {
          beginAtZero: true,
          title: {
            display: true,
            text: 'Coupon Redemptions'
          }
        }
      }
    }
  });
}

// Top Stores Chart
function createTopStoresChart() {
  const ctx = document.getElementById('topStoresChart').getContext('2d');
  
  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: dashboardData.topStores.map(s => s.name),
      datasets: [{
        label: 'Coupon Transactions',
        data: dashboardData.topStores.map(s => s.couponTx),
        backgroundColor: 'rgba(153, 102, 255, 0.8)',
        borderColor: 'rgba(153, 102, 255, 1)',
        borderWidth: 1
      }]
    },
    options: {
      ...chartConfigs,
      scales: {
        y: {
          beginAtZero: true,
          title: {
            display: true,
            text: 'Coupon Transactions'
          }
        }
      }
    }
  });
}

// Manufacturer Sales Chart
function createManufacturerSalesChart() {
  const ctx = document.getElementById('manufacturerSalesChart').getContext('2d');
  
  new Chart(ctx, {
    type: 'scatter',
    data: {
      datasets: [{
        label: 'Manufacturers',
        data: dashboardData.manufacturers.map(m => ({
          x: m.discountRate,
          y: m.sales,
          label: `Mfg ${m.id} (${m.brand})`
        })),
        backgroundColor: 'rgba(255, 99, 132, 0.8)',
        borderColor: 'rgba(255, 99, 132, 1)',
        borderWidth: 1
      }]
    },
    options: {
      ...chartConfigs,
      scales: {
        x: {
          title: {
            display: true,
            text: 'Discount Rate (%)'
          }
        },
        y: {
          title: {
            display: true,
            text: 'Sales ($)'
          }
        }
      },
      plugins: {
        ...chartConfigs.plugins,
        tooltip: {
          callbacks: {
            title: function(context) {
              return context[0].raw.label;
            },
            label: function(context) {
              return `Sales: $${context.parsed.y.toLocaleString()}, Discount Rate: ${context.parsed.x}%`;
            }
          }
        }
      }
    }
  });
}

// Discount Strategy Chart
function createDiscountStrategyChart() {
  const ctx = document.getElementById('discountStrategyChart').getContext('2d');
  
  new Chart(ctx, {
    type: 'line',
    data: {
      labels: dashboardData.discountDepth.map(d => d.range),
      datasets: [{
        label: 'Average Sales per Transaction ($)',
        data: dashboardData.discountDepth.map(d => d.avgSales),
        borderColor: 'rgba(54, 162, 235, 1)',
        backgroundColor: 'rgba(54, 162, 235, 0.2)',
        tension: 0.1,
        fill: true
      }]
    },
    options: {
      ...chartConfigs,
      scales: {
        y: {
          beginAtZero: true,
          title: {
            display: true,
            text: 'Average Sales per Transaction ($)'
          }
        },
        x: {
          title: {
            display: true,
            text: 'Discount Depth Range'
          }
        }
      }
    }
  });
}

// Load top products data
async function loadTopProducts() {
  try {
    console.log('Loading product data...');
    // Load detailed product analysis
    const productData = await loadCSV('outputs/detailed_product_analysis.csv');
    console.log('Product data loaded:', productData.length);
    const topProfitable = await loadCSV('outputs/top_profitable_products.csv');
    console.log('Top profitable loaded:', topProfitable.length);
    
    // Populate top products table
    const tbody = document.querySelector('#topProductsTable tbody');
    tbody.innerHTML = '';
    
    if (productData.length) {
      const topProducts = productData
        .sort((a, b) => Number(b.sales_value) - Number(a.sales_value))
        .slice(0, 15);
      
      topProducts.forEach(product => {
        const profit = Number(product.sales_value) - Number(product.total_discount);
        const margin = (profit / Number(product.sales_value)) * 100;
        const row = document.createElement('tr');
        row.innerHTML = `
          <td>${product.department}</td>
          <td>Product ${product.product_id}</td>
          <td>${product.brand}</td>
          <td>${product.product_category}</td>
          <td>$${Number(product.sales_value).toLocaleString()}</td>
          <td>${(Number(product.promo_share) * 100).toFixed(1)}%</td>
          <td>${Number(product.coupon_disc) + Number(product.coupon_match_disc) > 0 ? 'Yes' : 'No'}</td>
          <td>$${profit.toLocaleString()}</td>
          <td>${margin.toFixed(1)}%</td>
        `;
        tbody.appendChild(row);
      });
    }
    
    // Populate top profitable products table
    const profitableTbody = document.querySelector('#topProfitableTable tbody');
    profitableTbody.innerHTML = '';
    
    if (topProfitable.length) {
      topProfitable.forEach((product, index) => {
        const profit = Number(product.profit);
        const margin = (profit / Number(product.sales_value)) * 100;
        const hasCoupon = Number(product.coupon_disc) + Number(product.coupon_match_disc) > 0;
        const hasPromo = Number(product.retail_disc) > 0;
        const row = document.createElement('tr');
        row.innerHTML = `
          <td>${index + 1}</td>
          <td>Product ${product.product_id}</td>
          <td>${product.brand}</td>
          <td>${product.product_category}</td>
          <td>$${Number(product.sales_value).toLocaleString()}</td>
          <td>$${profit.toLocaleString()}</td>
          <td>${margin.toFixed(1)}%</td>
          <td>${hasCoupon ? 'Yes' : 'No'}</td>
          <td>${hasPromo ? 'Yes' : 'No'}</td>
        `;
        profitableTbody.appendChild(row);
      });
    }
  } catch (error) {
    console.warn('Could not load product data, using fallback');
    // Fallback data
    const topProducts = [
      { department: 'GROCERY', product: 'Product 12345', brand: 'National', category: 'FLUID MILK', sales: 685, promoShare: 100, couponRedemptions: 'Yes', profit: 600, margin: 87.6 },
      { department: 'DRUG GM', product: 'Product 67890', brand: 'National', category: 'INFANT FORMULA', sales: 1923, promoShare: 100, couponRedemptions: 'No', profit: 1700, margin: 88.4 },
      { department: 'MEAT', product: 'Product 11111', brand: 'National', category: 'CHICKEN', sales: 16120, promoShare: 99, couponRedemptions: 'No', profit: 14500, margin: 90.0 }
    ];
    
    const tbody = document.querySelector('#topProductsTable tbody');
    tbody.innerHTML = '';
    
    topProducts.forEach(product => {
      const row = document.createElement('tr');
      row.innerHTML = `
        <td>${product.department}</td>
        <td>${product.product}</td>
        <td>${product.brand}</td>
        <td>${product.category}</td>
        <td>$${product.sales.toLocaleString()}</td>
        <td>${product.promoShare}%</td>
        <td>${product.couponRedemptions}</td>
        <td>$${product.profit.toLocaleString()}</td>
        <td>${product.margin}%</td>
      `;
      tbody.appendChild(row);
    });
  }
}

// Update metrics display
function updateMetrics() {
  document.getElementById('total-households').textContent = dashboardData.totalHouseholds.toLocaleString();
  document.getElementById('total-transactions').textContent = dashboardData.totalTransactions.toLocaleString();
  document.getElementById('coupon-engagement').textContent = `${dashboardData.couponEngagement}%`;
  document.getElementById('total-sales').textContent = `$${(dashboardData.totalSales / 1000000).toFixed(1)}M`;
}

// Smooth scrolling for navigation
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
  anchor.addEventListener('click', function (e) {
    e.preventDefault();
    const target = document.querySelector(this.getAttribute('href'));
    if (target) {
      target.scrollIntoView({
        behavior: 'smooth',
        block: 'start'
      });
    }
  });
});

// Add loading states
function showLoading(element) {
  element.classList.add('loading');
}

function hideLoading(element) {
  element.classList.remove('loading');
}

// Export functionality (if needed)
function exportData() {
  // This would export the current view data
  console.log('Export functionality would go here');
}
