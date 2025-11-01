from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from agents import WebSearchAgent, FinanceAgent
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Finance Agent AI")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files (frontend)
try:
    app.mount("/static", StaticFiles(directory="../frontend"), name="static")
except:
    print("Warning: Static files directory not found")

# Initialize agents
web_agent = WebSearchAgent()
finance_agent = FinanceAgent()

# Models
class StockRequest(BaseModel):
    ticker: str
    company_name: str

class CompareRequest(BaseModel):
    tickers: list[str]

class HistoricalRequest(BaseModel):
    ticker: str
    period: str = "1mo"

# Routes
@app.get("/")
async def root():
    return {"message": "Finance Agent AI API is running"}


@app.post("/api/analyze")
async def analyze_stock(request: StockRequest):
    """Analyze a stock with news and technical data"""
    try:
        ticker = request.ticker.upper().strip()
        company_name = request.company_name.strip()
        
        print(f"\n=== API /analyze called ===")
        print(f"Ticker: {ticker}")
        print(f"Company: {company_name}")
        
        # Get stock analysis (this includes all technical data)
        print("Calling finance_agent.analyze()...")
        stock_data = finance_agent.analyze(ticker)
        print(f"Stock data received: {stock_data.get('ticker', 'N/A')}")
        
        # Get market news for this specific ticker
        print("Calling web_agent.search() for news...")
        # Pass the ticker directly in a format the agent can parse
        news_query = f"Latest stock market news {ticker} {company_name}"
        market_news = web_agent.search(news_query)
        print(f"News data received: {len(market_news.get('content', ''))} chars")
        
        response = {
            "success": True,
            "ticker": ticker,
            "company_name": company_name,
            "market_news": market_news,
            "stock_analysis": stock_data
        }
        
        print("=== API response prepared ===\n")
        return response
        
    except Exception as e:
        print(f"ERROR in /api/analyze: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/compare")
async def compare_stocks(request: CompareRequest):
    """Compare multiple stocks"""
    try:
        print(f"\n=== API /compare called ===")
        print(f"Tickers: {request.tickers}")
        
        results = []
        for ticker in request.tickers:
            ticker = ticker.upper().strip()
            print(f"Analyzing {ticker}...")
            data = finance_agent.analyze(ticker)
            results.append(data)
        
        response = {
            "success": True,
            "comparison": results
        }
        
        print("=== Comparison complete ===\n")
        return response
        
    except Exception as e:
        print(f"ERROR in /api/compare: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/market-overview")
async def market_overview():
    """Get market overview with indices and sectors"""
    try:
        print(f"\n=== API /market-overview called ===")
        
        # Call with explicit market overview query
        result = web_agent.search("Current state of the stock market today - major indices and trends market overview")
        
        print(f"Market overview received: {len(result.get('content', ''))} chars")
        
        response = {
            "success": True,
            "data": result
        }
        
        print("=== Market overview complete ===\n")
        return response
        
    except Exception as e:
        print(f"ERROR in /api/market-overview: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/historical")
async def get_historical_data(request: HistoricalRequest):
    """Get historical price data for a stock"""
    try:
        print(f"\n=== API /historical called ===")
        print(f"Ticker: {request.ticker}, Period: {request.period}")
        
        data = finance_agent.get_historical_data(request.ticker, request.period)
        
        if "error" in data:
            raise HTTPException(status_code=404, detail=data["error"])
        
        response = {
            "success": True,
            "data": data
        }
        
        print(f"Historical data returned: {len(data.get('dates', []))} data points\n")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"ERROR in /api/historical: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    print("\n" + "="*50)
    print("Starting Finance Agent AI Server")
    print("="*50 + "\n")
    uvicorn.run(app, host="127.0.0.1", port=8000)