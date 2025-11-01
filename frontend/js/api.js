const API_BASE_URL = 'http://localhost:8000/api';

const api = {
    async analyzeStock(ticker, companyName) {
        const response = await fetch(`${API_BASE_URL}/analyze`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                ticker: ticker.toUpperCase(),
                company_name: companyName
            })
        });
        
        if (!response.ok) {
            throw new Error('Failed to analyze stock');
        }
        
        return await response.json();
    },

    async compareStocks(tickers) {
        const response = await fetch(`${API_BASE_URL}/compare`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                tickers: tickers
            })
        });
        
        if (!response.ok) {
            throw new Error('Failed to compare stocks');
        }
        
        return await response.json();
    },

    async getMarketOverview() {
        const response = await fetch(`${API_BASE_URL}/market-overview`);
        
        if (!response.ok) {
            throw new Error('Failed to get market overview');
        }
        
        return await response.json();
    },

    async getHistoricalData(ticker, period = '1mo') {
        console.log(`API: Fetching historical data for ${ticker} with period ${period}`);
        
        const response = await fetch(`${API_BASE_URL}/historical`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                ticker: ticker.toUpperCase(),
                period: period
            })
        });
        
        if (!response.ok) {
            const errorText = await response.text();
            console.error('API Error:', errorText);
            throw new Error('Failed to get historical data: ' + errorText);
        }
        
        const result = await response.json();
        console.log('API: Historical data received:', result);
        return result;
    }
};

// Make sure api is available globally
window.api = api;
console.log('API module loaded successfully');