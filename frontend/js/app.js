let priceHistoryChart = null;
let compareChart1 = null;
let compareChart2 = null;
let sectorChart = null;
let currentTicker = '';
let compareTicker1 = '';
let compareTicker2 = '';

// Show Section
function showSection(sectionName) {
    document.querySelectorAll('.content-section').forEach(section => {
        section.classList.remove('active');
    });
    
    document.querySelectorAll('.nav-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    
    document.getElementById(`${sectionName}-section`).classList.add('active');
    if (event && event.target) {
        const navBtn = event.target.closest('.nav-btn');
        if (navBtn) navBtn.classList.add('active');
    }
    
    hideError();
}

// Loading State
function setLoading(formId, isLoading) {
    const form = document.getElementById(formId);
    const btn = form?.querySelector('button[type="submit"]') || document.getElementById(formId);
    const btnText = btn.querySelector('.btn-text');
    const loader = btn.querySelector('.loader');
    
    if (isLoading) {
        btn.disabled = true;
        btnText.textContent = 'Loading...';
        loader.style.display = 'inline-block';
    } else {
        btn.disabled = false;
        const originalText = {
            'analyze-form': 'Analyze Stock',
            'compare-form': 'Compare Stocks',
            'market-btn': 'Get Market Overview'
        };
        btnText.textContent = originalText[formId] || 'Submit';
        loader.style.display = 'none';
    }
}

// Error Handling
function showError(message) {
    const errorDiv = document.getElementById('error-message');
    const errorText = document.getElementById('error-text');
    errorText.textContent = message;
    errorDiv.style.display = 'flex';
    errorDiv.scrollIntoView({ behavior: 'smooth', block: 'center' });
    
    setTimeout(() => {
        errorDiv.style.display = 'none';
    }, 6000);
}

function hideError() {
    document.getElementById('error-message').style.display = 'none';
}

// Render Markdown
function renderMarkdown(content) {
    if (!content) return '<p>No data available</p>';
    
    let cleaned = content
        .replace(/Running:[\s\S]*?(?=\n\n|\n[A-Z#]|$)/g, '')
        .replace(/duckduckgo_[^\n]*/g, '')
        .replace(/<function=[^>]*>/g, '')
        .trim();
    
    return marked.parse(cleaned);
}

// Format Currency
function formatCurrency(value) {
    if (!value || value === 'N/A') return '--';
    const num = typeof value === 'string' ? parseFloat(value.replace(/[$,]/g, '')) : value;
    if (isNaN(num)) return '--';
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD',
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }).format(num);
}

// Format Large Numbers
function formatLargeNumber(value) {
    if (!value || value === 'N/A') return '--';
    const num = typeof value === 'string' ? parseFloat(value.replace(/[$,]/g, '')) : value;
    if (isNaN(num)) return '--';
    if (num >= 1e12) return `$${(num / 1e12).toFixed(2)}T`;
    if (num >= 1e9) return `$${(num / 1e9).toFixed(2)}B`;
    if (num >= 1e6) return `$${(num / 1e6).toFixed(2)}M`;
    return formatCurrency(num);
}

// Format Volume
function formatVolume(value) {
    if (!value || value === 'N/A') return '--';
    const num = typeof value === 'string' ? parseFloat(value.replace(/[,]/g, '')) : value;
    if (isNaN(num)) return '--';
    if (num >= 1e9) return `${(num / 1e9).toFixed(2)}B`;
    if (num >= 1e6) return `${(num / 1e6).toFixed(2)}M`;
    if (num >= 1e3) return `${(num / 1e3).toFixed(2)}K`;
    return num.toFixed(0);
}

// Update Metrics
function updateMetrics(stockAnalysis) {
    console.log('Updating metrics with:', stockAnalysis);
    
    let metrics = {
        price: '--',
        marketCap: '--',
        peRatio: '--',
        weekRange: '--'
    };
    
    if (stockAnalysis.structured_data) {
        const data = stockAnalysis.structured_data;
        console.log('Using structured data:', data);
        
        metrics.price = data.price ? formatCurrency(data.price) : '--';
        metrics.marketCap = data.market_cap ? formatLargeNumber(data.market_cap) : '--';
        metrics.peRatio = data.pe_ratio ? parseFloat(data.pe_ratio).toFixed(2) : '--';
        metrics.weekRange = (data.week_52_low && data.week_52_high) 
            ? `${formatCurrency(data.week_52_low)} - ${formatCurrency(data.week_52_high)}` 
            : '--';
    } else {
        console.log('No structured data, extracting from content');
        metrics = extractMetricsFromContent(stockAnalysis.content);
    }
    
    console.log('Final metrics:', metrics);
    
    document.getElementById('current-price').textContent = metrics.price;
    document.getElementById('market-cap').textContent = metrics.marketCap;
    document.getElementById('pe-ratio').textContent = metrics.peRatio;
    document.getElementById('week-range').textContent = metrics.weekRange;
}

// Extract Metrics from Content
function extractMetricsFromContent(content) {
    const metrics = {
        price: '--',
        marketCap: '--',
        peRatio: '--',
        weekRange: '--'
    };
    
    if (!content) return metrics;
    
    const lines = content.split('\n');
    
    for (const line of lines) {
        if (line.includes('|') && line.includes('**')) {
            const parts = line.split('|').map(p => p.trim()).filter(p => p);
            
            if (parts.length >= 2) {
                const label = parts[0].replace(/\*\*/g, '').toLowerCase();
                const value = parts[1].replace(/\*\*/g, '').trim();
                
                if (label.includes('current price')) {
                    const match = value.match(/\$[\d,.]+/);
                    metrics.price = match ? match[0] : value;
                }
                else if (label.includes('market cap')) {
                    metrics.marketCap = value;
                }
                else if (label.includes('p/e ratio')) {
                    const match = value.match(/[\d.]+/);
                    metrics.peRatio = match ? match[0] : value;
                }
                else if (label.includes('52-week range')) {
                    metrics.weekRange = value;
                }
            }
        }
    }
    
    return metrics;
}

// Create Price History Line Chart
async function createPriceHistoryChart(ticker, period = '5d') {
    const canvas = document.getElementById('price-history-chart');
    if (!canvas) {
        console.error('Canvas element not found');
        return;
    }
    
    try {
        console.log(`Fetching historical data for ${ticker} with period ${period}...`);
        const result = await api.getHistoricalData(ticker, period);
        console.log('Historical data result:', result);
        
        if (!result.success || !result.data) {
            console.error('Failed to load historical data:', result);
            showError('Failed to load price history data');
            return;
        }
        
        const data = result.data;
        console.log(`Received ${data.dates.length} data points`);
        
        const ctx = canvas.getContext('2d');
        
        if (priceHistoryChart) {
            priceHistoryChart.destroy();
        }
        
        // Determine if prices are going up or down
        const startPrice = data.prices[0];
        const endPrice = data.prices[data.prices.length - 1];
        const isPositive = endPrice >= startPrice;
        
        console.log(`Creating chart - Start: $${startPrice}, End: $${endPrice}, Positive: ${isPositive}`);
        
        priceHistoryChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.dates,
                datasets: [{
                    label: `${ticker} Price`,
                    data: data.prices,
                    borderColor: isPositive ? 'rgba(34, 197, 94, 1)' : 'rgba(239, 68, 68, 1)',
                    backgroundColor: isPositive ? 'rgba(34, 197, 94, 0.1)' : 'rgba(239, 68, 68, 0.1)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.4,
                    pointRadius: 0,
                    pointHoverRadius: 6,
                    pointHoverBackgroundColor: isPositive ? 'rgba(34, 197, 94, 1)' : 'rgba(239, 68, 68, 1)',
                    pointHoverBorderColor: '#fff',
                    pointHoverBorderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    mode: 'index',
                    intersect: false,
                },
                plugins: {
                    legend: {
                        display: true,
                        position: 'top',
                        labels: {
                            color: '#f9fafb',
                            font: { size: 13, weight: '600' },
                            padding: 15
                        }
                    },
                    tooltip: {
                        backgroundColor: 'rgba(15, 20, 25, 0.95)',
                        titleColor: '#f9fafb',
                        bodyColor: '#9ca3af',
                        borderColor: 'rgba(255, 255, 255, 0.1)',
                        borderWidth: 1,
                        padding: 12,
                        displayColors: false,
                        callbacks: {
                            label: function(context) {
                                return `Price: $${context.parsed.y.toFixed(2)}`;
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        ticks: {
                            color: '#9ca3af',
                            maxTicksLimit: 8,
                            maxRotation: 0
                        },
                        grid: { 
                            color: 'rgba(255, 255, 255, 0.06)',
                            drawBorder: false
                        }
                    },
                    y: {
                        ticks: {
                            color: '#9ca3af',
                            callback: value => '$' + value.toFixed(2)
                        },
                        grid: { 
                            color: 'rgba(255, 255, 255, 0.06)',
                            drawBorder: false
                        }
                    }
                }
            }
        });
        
        console.log('Chart created successfully');
    } catch (error) {
        console.error('Error creating price history chart:', error);
        showError('Failed to create price history chart: ' + error.message);
    }
}

// Create Comparison Charts
async function createComparisonCharts(ticker1, ticker2, period = '5d') {
    try {
        console.log(`Fetching comparison data for ${ticker1} and ${ticker2} with period ${period}...`);
        
        const [result1, result2] = await Promise.all([
            api.getHistoricalData(ticker1, period),
            api.getHistoricalData(ticker2, period)
        ]);
        
        if (!result1.success || !result2.success) {
            console.error('Failed to load comparison data');
            showError('Failed to load comparison price history');
            return;
        }
        
        const data1 = result1.data;
        const data2 = result2.data;
        
        console.log(`Received ${data1.dates.length} points for ${ticker1}, ${data2.dates.length} points for ${ticker2}`);
        
        // Chart 1
        const canvas1 = document.getElementById('compare-chart-1');
        if (canvas1) {
            const ctx1 = canvas1.getContext('2d');
            
            if (compareChart1) {
                compareChart1.destroy();
            }
            
            const startPrice1 = data1.prices[0];
            const endPrice1 = data1.prices[data1.prices.length - 1];
            const isPositive1 = endPrice1 >= startPrice1;
            
            compareChart1 = new Chart(ctx1, {
                type: 'line',
                data: {
                    labels: data1.dates,
                    datasets: [{
                        label: `${ticker1} Price`,
                        data: data1.prices,
                        borderColor: isPositive1 ? 'rgba(34, 197, 94, 1)' : 'rgba(239, 68, 68, 1)',
                        backgroundColor: isPositive1 ? 'rgba(34, 197, 94, 0.1)' : 'rgba(239, 68, 68, 0.1)',
                        borderWidth: 2,
                        fill: true,
                        tension: 0.4,
                        pointRadius: 0,
                        pointHoverRadius: 6
                    }]
                },
                options: getCompareChartOptions(ticker1)
            });
            
            console.log(`Chart 1 created for ${ticker1}`);
        }
        
        // Chart 2
        const canvas2 = document.getElementById('compare-chart-2');
        if (canvas2) {
            const ctx2 = canvas2.getContext('2d');
            
            if (compareChart2) {
                compareChart2.destroy();
            }
            
            const startPrice2 = data2.prices[0];
            const endPrice2 = data2.prices[data2.prices.length - 1];
            const isPositive2 = endPrice2 >= startPrice2;
            
            compareChart2 = new Chart(ctx2, {
                type: 'line',
                data: {
                    labels: data2.dates,
                    datasets: [{
                        label: `${ticker2} Price`,
                        data: data2.prices,
                        borderColor: isPositive2 ? 'rgba(34, 197, 94, 1)' : 'rgba(239, 68, 68, 1)',
                        backgroundColor: isPositive2 ? 'rgba(34, 197, 94, 0.1)' : 'rgba(239, 68, 68, 0.1)',
                        borderWidth: 2,
                        fill: true,
                        tension: 0.4,
                        pointRadius: 0,
                        pointHoverRadius: 6
                    }]
                },
                options: getCompareChartOptions(ticker2)
            });
            
            console.log(`Chart 2 created for ${ticker2}`);
        }
    } catch (error) {
        console.error('Error creating comparison charts:', error);
        showError('Failed to create comparison charts: ' + error.message);
    }
}

function getCompareChartOptions(ticker) {
    return {
        responsive: true,
        maintainAspectRatio: false,
        interaction: {
            mode: 'index',
            intersect: false,
        },
        plugins: {
            legend: {
                display: true,
                position: 'top',
                labels: {
                    color: '#f9fafb',
                    font: { size: 12, weight: '600' },
                    padding: 10
                }
            },
            tooltip: {
                backgroundColor: 'rgba(15, 20, 25, 0.95)',
                titleColor: '#f9fafb',
                bodyColor: '#9ca3af',
                borderColor: 'rgba(255, 255, 255, 0.1)',
                borderWidth: 1,
                padding: 10,
                displayColors: false,
                callbacks: {
                    label: function(context) {
                        return `Price: $${context.parsed.y.toFixed(2)}`;
                    }
                }
            }
        },
        scales: {
            x: {
                ticks: {
                    color: '#9ca3af',
                    maxTicksLimit: 6,
                    maxRotation: 0,
                    font: { size: 10 }
                },
                grid: { 
                    color: 'rgba(255, 255, 255, 0.06)',
                    drawBorder: false
                }
            },
            y: {
                ticks: {
                    color: '#9ca3af',
                    font: { size: 10 },
                    callback: value => '$' + value.toFixed(2)
                },
                grid: { 
                    color: 'rgba(255, 255, 255, 0.06)',
                    drawBorder: false
                }
            }
        }
    };
}

// Setup Period Selectors - Must be called after DOM loads
function setupPeriodSelectors() {
    // Period Selector for Analyze Section
    const analyzePeriodBtns = document.querySelectorAll('#analyze-section .period-selector .period-btn');
    console.log('Found analyze period buttons:', analyzePeriodBtns.length);
    
    analyzePeriodBtns.forEach(btn => {
        btn.addEventListener('click', function(e) {
            e.preventDefault();
            console.log('Analyze period button clicked:', this.dataset.period);
            
            // Remove active class from all analyze section buttons
            analyzePeriodBtns.forEach(b => b.classList.remove('active'));
            
            // Add active class to clicked button
            this.classList.add('active');
            
            // Get period and update chart
            const period = this.dataset.period;
            if (currentTicker) {
                console.log(`Updating chart for ${currentTicker} with period ${period}`);
                createPriceHistoryChart(currentTicker, period);
            } else {
                console.log('No current ticker set');
            }
        });
    });

    // Period Selector for Compare Section
    const comparePeriodBtns = document.querySelectorAll('#compare-section .period-selector .period-btn');
    console.log('Found compare period buttons:', comparePeriodBtns.length);
    
    comparePeriodBtns.forEach(btn => {
        btn.addEventListener('click', function(e) {
            e.preventDefault();
            console.log('Compare period button clicked:', this.dataset.period);
            
            // Remove active class from all compare section buttons
            comparePeriodBtns.forEach(b => b.classList.remove('active'));
            
            // Add active class to clicked button
            this.classList.add('active');
            
            // Get period and update charts
            const period = this.dataset.period;
            if (compareTicker1 && compareTicker2) {
                console.log(`Updating comparison charts with period ${period}`);
                createComparisonCharts(compareTicker1, compareTicker2, period);
            } else {
                console.log('No comparison tickers set');
            }
        });
    });
}

// Analyze Stock Form
document.getElementById('analyze-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    hideError();
    
    const ticker = document.getElementById('ticker').value.trim().toUpperCase();
    const company = document.getElementById('company').value.trim() || ticker;
    
    if (!ticker) {
        showError('Please enter a stock ticker symbol');
        return;
    }
    
    if (!/^[A-Z]{1,5}$/.test(ticker)) {
        showError('Please enter a valid ticker symbol (1-5 letters, e.g., AAPL)');
        return;
    }
    
    setLoading('analyze-form', true);
    
    try {
        console.log('Analyzing:', ticker, company);
        const result = await api.analyzeStock(ticker, company);
        console.log('API Result:', result);
        
        if (result.success) {
            currentTicker = ticker;
            console.log('Set currentTicker to:', currentTicker);
            
            updateMetrics(result.stock_analysis);
            
            // Reset period selector to 5D
            const analyzePeriodBtns = document.querySelectorAll('#analyze-section .period-selector .period-btn');
            analyzePeriodBtns.forEach(btn => {
                btn.classList.remove('active');
                if (btn.dataset.period === '5d') {
                    btn.classList.add('active');
                }
            });
            
            // Create price history chart with default 5d period
            await createPriceHistoryChart(ticker, '5d');
            
            const newsContent = result.market_news?.content || '';
            const renderedNews = renderMarkdown(newsContent);
            document.getElementById('market-news-content').innerHTML = renderedNews || '<p>No recent news available</p>';
            
            const analysisContent = result.stock_analysis?.content || '';
            const renderedAnalysis = renderMarkdown(analysisContent);
            document.getElementById('stock-analysis-content').innerHTML = renderedAnalysis || '<p>Analysis not available</p>';
            
            document.getElementById('analyze-results').style.display = 'block';
            document.getElementById('analyze-results').scrollIntoView({ behavior: 'smooth' });
        } else {
            showError('Failed to analyze stock. Please try again.');
        }
    } catch (error) {
        console.error('Error:', error);
        showError(error.message || 'An error occurred while analyzing the stock');
    } finally {
        setLoading('analyze-form', false);
    }
});

// Compare Stocks Form
document.getElementById('compare-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    hideError();
    
    const ticker1 = document.getElementById('ticker1').value.trim().toUpperCase();
    const ticker2 = document.getElementById('ticker2').value.trim().toUpperCase();
    
    if (!ticker1 || !ticker2) {
        showError('Please enter both stock ticker symbols');
        return;
    }
    
    if (!/^[A-Z]{1,5}$/.test(ticker1) || !/^[A-Z]{1,5}$/.test(ticker2)) {
        showError('Please enter valid ticker symbols (1-5 letters, e.g., AAPL)');
        return;
    }
    
    if (ticker1 === ticker2) {
        showError('Please enter two different stock tickers');
        return;
    }
    
    setLoading('compare-form', true);
    
    try {
        console.log('Comparing:', ticker1, ticker2);
        const result = await api.compareStocks([ticker1, ticker2]);
        console.log('Comparison result:', result);
        
        if (result.success) {
            compareTicker1 = ticker1;
            compareTicker2 = ticker2;
            console.log('Set comparison tickers:', compareTicker1, compareTicker2);
            
            const resultsDiv = document.getElementById('compare-results');
            const detailsDiv = document.getElementById('compare-details');
            detailsDiv.innerHTML = '';
            
            // Reset period selector to 5D
            const comparePeriodBtns = document.querySelectorAll('#compare-section .period-selector .period-btn');
            comparePeriodBtns.forEach(btn => {
                btn.classList.remove('active');
                if (btn.dataset.period === '5d') {
                    btn.classList.add('active');
                }
            });
            
            // Create comparison charts
            await createComparisonCharts(ticker1, ticker2, '5d');
            
            result.comparison.forEach((stock) => {
                let data = stock.structured_data || {};
                
                // Extract metrics
                const price = data.price || 0;
                const marketCap = data.market_cap || 0;
                const peRatio = data.pe_ratio || 0;
                const volume = data.volume || 0;
                const beta = data.beta || 1;
                const week52Low = data.week_52_low || 0;
                const week52High = data.week_52_high || 0;
                
                // Calculate position
                let position = 50;
                if (price && week52Low && week52High) {
                    position = ((price - week52Low) / (week52High - week52Low)) * 100;
                }
                
                // Create card
                const card = document.createElement('div');
                card.className = 'compare-card';
                card.innerHTML = `
                    <div class="compare-card-header">
                        <h3>${stock.ticker}</h3>
                        <div class="compare-price">${formatCurrency(price)}</div>
                    </div>
                    
                    <div class="compare-metrics">
                        <div class="compare-metric">
                            <span class="metric-label">Market Cap</span>
                            <span class="metric-value">${formatLargeNumber(marketCap)}</span>
                        </div>
                        <div class="compare-metric">
                            <span class="metric-label">P/E Ratio</span>
                            <span class="metric-value">${peRatio ? peRatio.toFixed(2) : '--'}</span>
                        </div>
                        <div class="compare-metric">
                            <span class="metric-label">Volume</span>
                            <span class="metric-value">${formatVolume(volume)}</span>
                        </div>
                        <div class="compare-metric">
                            <span class="metric-label">Beta</span>
                            <span class="metric-value">${beta ? beta.toFixed(2) : '--'}</span>
                        </div>
                    </div>
                    
                    <div class="compare-position">
                        <div class="position-label">52-Week Position: ${position.toFixed(0)}%</div>
                        <div class="position-bar">
                            <div class="position-fill" style="width: ${position}%"></div>
                        </div>
                        <div class="position-labels">
                            <span>${formatCurrency(week52Low)}</span>
                            <span>${formatCurrency(week52High)}</span>
                        </div>
                    </div>
                    
                    <div class="compare-analysis">
                        ${renderMarkdown(stock.content)}
                    </div>
                `;
                
                detailsDiv.appendChild(card);
            });
            
            resultsDiv.style.display = 'block';
            resultsDiv.scrollIntoView({ behavior: 'smooth' });
        } else {
            showError('Failed to compare stocks. Please try again.');
        }
    } catch (error) {
        console.error('Error:', error);
        showError(error.message || 'An error occurred while comparing stocks');
    } finally {
        setLoading('compare-form', false);
    }
});

// Market Overview Button
document.getElementById('market-btn').addEventListener('click', async () => {
    hideError();
    setLoading('market-btn', true);
    
    try {
        console.log('Fetching market overview...');
        const result = await api.getMarketOverview();
        console.log('Market overview result:', result);
        
        if (result.success) {
            const content = result.data?.content || '';
            const rendered = renderMarkdown(content);
            document.getElementById('market-content').innerHTML = rendered || '<p>Market overview not available</p>';
            
            createSectorChart();
            
            document.getElementById('market-results').style.display = 'block';
            document.getElementById('market-results').scrollIntoView({ behavior: 'smooth' });
        } else {
            showError('Failed to get market overview. Please try again.');
        }
    } catch (error) {
        console.error('Error:', error);
        showError(error.message || 'An error occurred while fetching market overview');
    } finally {
        setLoading('market-btn', false);
    }
});

// Create Sector Performance Chart
function createSectorChart() {
    const canvas = document.getElementById('sector-chart');
    if (!canvas) return;
    
    const ctx = canvas.getContext('2d');
    
    if (sectorChart) {
        sectorChart.destroy();
    }
    
    const sectorData = {
        labels: ['Technology', 'Healthcare', 'Financials', 'Energy', 'Consumer'],
        performance: [2.3, 1.1, -0.5, 3.2, 0.8]
    };
    
    const colors = sectorData.performance.map(val => 
        val >= 0 ? 'rgba(34, 197, 94, 0.7)' : 'rgba(239, 68, 68, 0.7)'
    );
    
    const borderColors = sectorData.performance.map(val => 
        val >= 0 ? 'rgba(34, 197, 94, 1)' : 'rgba(239, 68, 68, 1)'
    );
    
    sectorChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: sectorData.labels,
            datasets: [{
                label: 'Sector Performance (%)',
                data: sectorData.performance,
                backgroundColor: colors,
                borderColor: borderColors,
                borderWidth: 2,
                borderRadius: 6
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                title: {
                    display: true,
                    text: 'Sector Performance Today',
                    color: '#f9fafb',
                    font: { size: 16, weight: '600' }
                }
            },
            scales: {
                x: {
                    ticks: {
                        color: '#9ca3af',
                        callback: value => value + '%'
                    },
                    grid: { color: 'rgba(255, 255, 255, 0.06)' }
                },
                y: {
                    ticks: {
                        color: '#f9fafb',
                        font: { size: 12, weight: '600' }
                    },
                    grid: { display: false }
                }
            }
        }
    });
}

// Initialize period selectors when DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM loaded, setting up period selectors...');
    setupPeriodSelectors();
});