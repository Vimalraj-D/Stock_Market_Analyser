import os
import re
import time
import yfinance as yf
from typing import Optional
from datetime import datetime, timedelta
import requests
from bs4 import BeautifulSoup
import feedparser


class WebSearchAgent:
    def __init__(self):
        self.enabled = True
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def search(self, query: str) -> dict:
        """Fetch real market information"""
        print(f"WebSearchAgent received query: {query}")
        
        # Check for market overview request first
        query_lower = query.lower()
        if "market overview" in query_lower or "market state" in query_lower or "major indices" in query_lower:
            print("Detected market overview request")
            return {
                "content": self._fetch_market_overview(),
                "query": query
            }
        
        # Extract ticker from query
        ticker = self._extract_ticker(query)
        print(f"Extracted ticker: {ticker}")
        
        if not ticker:
            print("No ticker extracted, falling back to market overview")
            return {
                "content": self._fetch_market_overview(),
                "query": query
            }
        
        return {
            "content": self._fetch_news_content(ticker),
            "query": query
        }
    
    def _extract_ticker(self, query: str) -> str:
        """Extract ticker symbol from query"""
        matches = re.findall(r'\b[A-Z]{1,5}\b', query)
        if matches:
            common_words = {'LATEST', 'STOCK', 'MARKET', 'NEWS', 'FOR', 'THE', 'AND', 'OR', 'WITH', 'IN'}
            for match in matches:
                if match not in common_words:
                    return match
        return ""
    
    def _fetch_news_content(self, ticker: str) -> str:
        """Fetch news for a ticker with multiple fallback sources"""
        try:
            if not ticker:
                return "## Market News\n\nUnable to determine stock ticker. Please provide a valid ticker symbol."
            
            print(f"Fetching news for ticker: {ticker}")
            
            stock = yf.Ticker(ticker)
            
            # Verify stock exists and get info
            company_name = ticker
            try:
                info = stock.info
                symbol = info.get('symbol', '')
                company_name = info.get('longName') or info.get('shortName') or ticker
                
                if not symbol:
                    return f"## News for {ticker}\n\n**Error:** Invalid ticker symbol. Please verify and try again."
            except Exception as e:
                print(f"Error verifying ticker: {e}")
                return f"## News for {ticker}\n\n**Error:** Unable to fetch data for this ticker."
            
            content = f"## Latest News for {company_name} ({ticker})\n\n"
            
            # Try Yahoo Finance news first
            yf_news = self._fetch_yfinance_news(stock, ticker)
            
            # If Yahoo Finance has sufficient news, use it
            if yf_news and len(yf_news) >= 3:
                content += "### Market Headlines\n\n"
                for idx, article in enumerate(yf_news[:10], 1):
                    content += f"**{idx}. {article['title']}**\n"
                    content += f"*{article['publisher']} • {article['date']}*\n"
                    if article.get('link'):
                        content += f"[Read full article]({article['link']})\n"
                    content += "\n"
                
                content += f"\n*Found {len(yf_news[:10])} articles from Yahoo Finance*\n"
            else:
                # Fallback to Google Finance RSS
                print(f"Yahoo Finance news limited ({len(yf_news)} articles), trying Google Finance RSS...")
                google_news = self._fetch_google_finance_news(ticker)
                
                if google_news:
                    content += "### Market Headlines\n\n"
                    for idx, article in enumerate(google_news[:10], 1):
                        content += f"**{idx}. {article['title']}**\n"
                        content += f"*{article['publisher']} • {article['date']}*\n"
                        if article.get('link'):
                            content += f"[Read full article]({article['link']})\n"
                        content += "\n"
                    
                    content += f"\n*Found {len(google_news[:10])} articles from Google News*\n"
                else:
                    # No news from any source
                    content += f"### Market News\n\n"
                    content += f"Recent news for {company_name} is temporarily unavailable from automated sources.\n\n"
                    content += self._get_news_alternatives(ticker, company_name)
            
            content += "\n---\n\n"
            content += "*News aggregated from Yahoo Finance, Google News, and other financial sources*\n"
            
            return content
            
        except Exception as e:
            print(f"Error in _fetch_news_content: {e}")
            import traceback
            traceback.print_exc()
            return f"## News for {ticker}\n\n**Error:** {str(e)}\n\nPlease try again or check financial news sites directly."
    
    def _fetch_yfinance_news(self, stock, ticker: str) -> list:
        """Fetch news from Yahoo Finance"""
        articles = []
        try:
            news_items = stock.news
            print(f"Found {len(news_items)} Yahoo Finance news items")
            
            for item in news_items:
                try:
                    title = item.get('title', '').strip()
                    
                    # Skip invalid titles
                    if not title or len(title) < 5:
                        continue
                    
                    placeholder_titles = ['no title', 'untitled', 'n/a', 'null']
                    if title.lower() in placeholder_titles:
                        continue
                    
                    # Parse timestamp
                    timestamp = item.get('providerPublishTime', 0)
                    date_str = self._format_timestamp(timestamp)
                    
                    articles.append({
                        'title': title,
                        'publisher': item.get('publisher', 'Unknown Source'),
                        'date': date_str,
                        'link': item.get('link', '')
                    })
                    
                except Exception as e:
                    print(f"Error processing Yahoo Finance article: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error fetching Yahoo Finance news: {e}")
        
        return articles
    
    def _fetch_google_finance_news(self, ticker: str) -> list:
        """Fetch news from Google Finance RSS feed"""
        articles = []
        try:
            # Google Finance RSS feed
            rss_url = f"https://news.google.com/rss/search?q={ticker}+stock&hl=en-US&gl=US&ceid=US:en"
            
            print(f"Fetching Google Finance RSS for {ticker}...")
            
            # Use feedparser to parse RSS
            feed = feedparser.parse(rss_url)
            
            print(f"Found {len(feed.entries)} Google News articles")
            
            for entry in feed.entries[:15]:  # Get up to 15 articles
                try:
                    title = entry.get('title', '').strip()
                    
                    if not title or len(title) < 5:
                        continue
                    
                    # Extract publisher from title (Google News format: "Title - Publisher")
                    publisher = "Google News"
                    if ' - ' in title:
                        parts = title.rsplit(' - ', 1)
                        if len(parts) == 2:
                            title = parts[0].strip()
                            publisher = parts[1].strip()
                    
                    # Parse published date
                    date_str = 'Recent'
                    if hasattr(entry, 'published_parsed') and entry.published_parsed:
                        try:
                            pub_date = datetime(*entry.published_parsed[:6])
                            date_str = self._format_date(pub_date)
                        except:
                            pass
                    
                    articles.append({
                        'title': title,
                        'publisher': publisher,
                        'date': date_str,
                        'link': entry.get('link', '')
                    })
                    
                except Exception as e:
                    print(f"Error processing Google News article: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error fetching Google Finance news: {e}")
        
        return articles
    
    def _format_timestamp(self, timestamp: int) -> str:
        """Format timestamp to readable date"""
        if not timestamp:
            return 'Recent'
        
        try:
            date_obj = datetime.fromtimestamp(timestamp)
            return self._format_date(date_obj)
        except:
            return 'Recent'
    
    def _format_date(self, date_obj: datetime) -> str:
        """Format datetime to readable string"""
        try:
            now = datetime.now()
            days_ago = (now - date_obj).days
            
            if days_ago == 0:
                hours_ago = int((now - date_obj).seconds / 3600)
                if hours_ago < 1:
                    minutes_ago = int((now - date_obj).seconds / 60)
                    if minutes_ago < 1:
                        return 'Just now'
                    else:
                        return f'{minutes_ago} minute{"s" if minutes_ago > 1 else ""} ago'
                elif hours_ago == 1:
                    return '1 hour ago'
                else:
                    return f'{hours_ago} hours ago'
            elif days_ago == 1:
                return 'Yesterday'
            elif days_ago < 7:
                return f'{days_ago} days ago'
            elif days_ago < 30:
                weeks = days_ago // 7
                return f'{weeks} week{"s" if weeks > 1 else ""} ago'
            else:
                return date_obj.strftime('%B %d, %Y')
        except:
            return 'Recent'
    
    def _get_news_alternatives(self, ticker: str, company_name: str) -> str:
        """Provide alternative news sources"""
        return f"""**Alternative News Sources:**

- [Yahoo Finance - {ticker}](https://finance.yahoo.com/quote/{ticker}/news)
- [Google Finance - {ticker}](https://www.google.com/finance/quote/{ticker})
- [MarketWatch - {ticker}](https://www.marketwatch.com/investing/stock/{ticker})
- [Seeking Alpha - {ticker}](https://seekingalpha.com/symbol/{ticker})
- [Bloomberg - {ticker}](https://www.bloomberg.com/quote/{ticker}:US)
- [Reuters - {ticker}](https://www.reuters.com/companies/{ticker})

**What to look for:**
- Latest earnings reports and guidance updates
- Analyst ratings and price target changes
- Product announcements and strategic initiatives
- Industry trends affecting {company_name}
- SEC filings and insider trading activity
- Merger & acquisition news
"""
    
    def _fetch_market_overview(self) -> str:
        """Fetch market overview with real data"""
        try:
            print("Fetching market overview...")
            current_date = datetime.now().strftime("%B %d, %Y at %I:%M %p")
            
            content = f"## Stock Market Overview\n\n**Last Updated:** {current_date}\n\n"
            
            # Get major indices
            indices = {
                "S&P 500": "^GSPC",
                "Nasdaq": "^IXIC",
                "Dow Jones": "^DJI",
                "Russell 2000": "^RUT"
            }
            
            content += "### Major US Indices\n\n"
            content += "| Index | Current Price | Change | Change % |\n"
            content += "|-------|---------------|--------|----------|\n"
            
            indices_data = {}
            
            for name, symbol in indices.items():
                try:
                    print(f"Fetching {name} ({symbol})...")
                    ticker = yf.Ticker(symbol)
                    
                    # Get recent data
                    hist = ticker.history(period="5d")
                    
                    if not hist.empty and len(hist) >= 2:
                        current_price = hist['Close'].iloc[-1]
                        prev_close = hist['Close'].iloc[-2]
                        change = current_price - prev_close
                        change_pct = (change / prev_close) * 100
                        
                        indices_data[name] = {
                            'price': current_price,
                            'change': change,
                            'change_pct': change_pct
                        }
                        
                        emoji = "🟢" if change >= 0 else "🔴"
                        change_str = f"${abs(change):.2f}" if change >= 0 else f"-${abs(change):.2f}"
                        change_pct_str = f"+{change_pct:.2f}%" if change_pct >= 0 else f"{change_pct:.2f}%"
                        
                        content += f"| {emoji} **{name}** | ${current_price:,.2f} | {change_str} | {change_pct_str} |\n"
                        print(f"  ✓ {name}: ${current_price:,.2f} ({change_pct:+.2f}%)")
                    else:
                        content += f"| **{name}** | N/A | N/A | N/A |\n"
                        print(f"  ✗ No data for {name}")
                        
                except Exception as e:
                    print(f"  ✗ Error fetching {name}: {e}")
                    content += f"| **{name}** | N/A | N/A | N/A |\n"
            
            # Market Analysis
            if "S&P 500" in indices_data:
                content += "\n### Market Sentiment\n\n"
                sp_change = indices_data["S&P 500"]['change_pct']
                
                if sp_change > 1:
                    content += "**🟢 Strong Bullish**\n\n"
                    content += f"- S&P 500 up {sp_change:.2f}% with strong momentum\n"
                    content += "- Broad market strength across sectors\n"
                    content += "- High investor confidence and buying activity\n"
                elif sp_change > 0:
                    content += "**🟡 Moderately Bullish**\n\n"
                    content += f"- S&P 500 up {sp_change:.2f}% showing positive movement\n"
                    content += "- Steady gains with selective buying\n"
                    content += "- Market showing resilience\n"
                elif sp_change > -1:
                    content += "**🟠 Moderately Bearish**\n\n"
                    content += f"- S&P 500 down {abs(sp_change):.2f}% under pressure\n"
                    content += "- Minor pullback or profit-taking\n"
                    content += "- Cautious investor sentiment\n"
                else:
                    content += "**🔴 Strong Bearish**\n\n"
                    content += f"- S&P 500 down {abs(sp_change):.2f}% with significant decline\n"
                    content += "- Widespread selling pressure\n"
                    content += "- Risk-off sentiment dominating\n"
            
            # Sector Performance
            content += "\n### Sector Performance\n\n"
            
            sectors = {
                "Technology": "XLK",
                "Healthcare": "XLV",
                "Financials": "XLF",
                "Energy": "XLE",
                "Consumer": "XLY"
            }
            
            content += "| Sector | Change % | Trend |\n"
            content += "|--------|----------|-------|\n"
            
            for name, symbol in sectors.items():
                try:
                    sector = yf.Ticker(symbol)
                    hist = sector.history(period="5d")
                    
                    if not hist.empty and len(hist) >= 2:
                        current = hist['Close'].iloc[-1]
                        prev = hist['Close'].iloc[-2]
                        change_pct = ((current - prev) / prev) * 100
                        
                        emoji = "🟢" if change_pct >= 0 else "🔴"
                        
                        if abs(change_pct) > 2:
                            trend = "Strong"
                        elif abs(change_pct) > 1:
                            trend = "Moderate"
                        else:
                            trend = "Slight"
                        
                        content += f"| {emoji} {name} | {change_pct:+.2f}% | {trend} |\n"
                    else:
                        content += f"| {name} | N/A | N/A |\n"
                        
                except Exception as e:
                    print(f"Error fetching {name} sector: {e}")
                    content += f"| {name} | N/A | N/A |\n"
            
            content += "\n---\n\n"
            content += "*Real-time data from market feeds • Market hours: 9:30 AM - 4:00 PM ET*\n"
            
            print("Market overview completed successfully")
            return content
            
        except Exception as e:
            print(f"Error in market overview: {e}")
            return f"## Market Overview\n\n**Error:** Unable to fetch market data.\n\n{str(e)}\n\nPlease try again."


class FinanceAgent:
    def __init__(self):
        self.last_request_time = {}
        self.rate_limit_delay = 0.5
        self.cache = {}
        self.cache_duration = 300
    
    def analyze(self, ticker: str) -> dict:
        """Analyze a stock"""
        try:
            ticker = ticker.upper().strip()
            print(f"\n=== Analyzing {ticker} ===")
            
            # Validate format
            if not re.match(r'^[A-Z]{1,5}$', ticker):
                print(f"Invalid ticker format: {ticker}")
                return self._error_result(ticker, "Invalid ticker format. Use 1-5 uppercase letters.")
            
            # Check cache
            cache_key = f"{ticker}_{int(time.time() // self.cache_duration)}"
            if cache_key in self.cache:
                print(f"Using cached data for {ticker}")
                return self.cache[cache_key]
            
            # Rate limiting
            self._rate_limit(ticker)
            
            # Fetch stock data
            print(f"Fetching yfinance data for {ticker}...")
            stock = yf.Ticker(ticker)
            
            # Get info and history
            info = {}
            try:
                info = stock.info
                print(f"Got info with {len(info)} fields")
            except Exception as e:
                print(f"Error getting info: {e}")
            
            # Get historical data as backup
            hist = None
            try:
                hist = stock.history(period="1y")
                print(f"Got {len(hist)} days of historical data")
            except Exception as e:
                print(f"Error getting history: {e}")
            
            # Verify we have data
            if not info and (hist is None or hist.empty):
                print(f"No data available for {ticker}")
                return self._error_result(ticker, "No data available. Ticker may be invalid or delisted.")
            
            # Extract metrics
            structured_data = self._extract_structured_data(ticker, info, hist)
            print(f"Extracted metrics: {structured_data}")
            
            # Build analysis content
            content = self._build_detailed_analysis(ticker, info, hist, structured_data)
            
            result = {
                "ticker": ticker,
                "content": content,
                "structured_data": structured_data
            }
            
            # Cache result
            self.cache[cache_key] = result
            print(f"✓ Analysis complete for {ticker}\n")
            
            return result
            
        except Exception as e:
            print(f"Error analyzing {ticker}: {e}")
            import traceback
            traceback.print_exc()
            return self._error_result(ticker, f"Analysis failed: {str(e)}")
    
    def get_historical_data(self, ticker: str, period: str = "1mo") -> dict:
        """Get historical price data for charting"""
        try:
            ticker = ticker.upper().strip()
            print(f"Fetching historical data for {ticker} ({period})...")
            
            stock = yf.Ticker(ticker)
            hist = stock.history(period=period)
            
            if hist.empty:
                return {"error": "No historical data available"}
            
            # Format data for frontend
            dates = [date.strftime('%Y-%m-%d') for date in hist.index]
            prices = [float(price) for price in hist['Close'].values]
            volumes = [int(vol) for vol in hist['Volume'].values]
            
            return {
                "dates": dates,
                "prices": prices,
                "volumes": volumes,
                "ticker": ticker
            }
            
        except Exception as e:
            print(f"Error fetching historical data: {e}")
            return {"error": str(e)}
    
    def _rate_limit(self, ticker: str):
        """Simple rate limiting"""
        current_time = time.time()
        last_time = self.last_request_time.get(ticker, 0)
        elapsed = current_time - last_time
        
        if elapsed < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - elapsed)
        
        self.last_request_time[ticker] = time.time()
    
    def _extract_structured_data(self, ticker: str, info: dict, hist) -> dict:
        """Extract structured metrics from info and history"""
        data = {
            "ticker": ticker,
            "price": None,
            "market_cap": None,
            "pe_ratio": None,
            "week_52_high": None,
            "week_52_low": None,
            "volume": None,
            "beta": None
        }
        
        # Try to get from info first
        if info:
            data["price"] = info.get('currentPrice') or info.get('regularMarketPrice')
            data["market_cap"] = info.get('marketCap')
            data["pe_ratio"] = info.get('trailingPE') or info.get('forwardPE')
            data["week_52_high"] = info.get('fiftyTwoWeekHigh')
            data["week_52_low"] = info.get('fiftyTwoWeekLow')
            data["volume"] = info.get('volume') or info.get('regularMarketVolume')
            data["beta"] = info.get('beta')
        
        # Fill missing data from history
        if hist is not None and not hist.empty:
            if data["price"] is None and len(hist) > 0:
                data["price"] = float(hist['Close'].iloc[-1])
            if data["volume"] is None and len(hist) > 0:
                data["volume"] = int(hist['Volume'].iloc[-1])
            if data["week_52_high"] is None and len(hist) >= 252:
                data["week_52_high"] = float(hist['High'].tail(252).max())
            if data["week_52_low"] is None and len(hist) >= 252:
                data["week_52_low"] = float(hist['Low'].tail(252).min())
        
        return data
    
    def _build_detailed_analysis(self, ticker: str, info: dict, hist, structured_data: dict) -> str:
        """Build comprehensive analysis"""
        
        # Get company name
        company_name = ticker
        if info:
            company_name = info.get('longName') or info.get('shortName') or ticker
        
        # Get current metrics
        price = structured_data.get('price')
        market_cap = structured_data.get('market_cap')
        pe_ratio = structured_data.get('pe_ratio')
        week_52_high = structured_data.get('week_52_high')
        week_52_low = structured_data.get('week_52_low')
        volume = structured_data.get('volume')
        beta = structured_data.get('beta')
        
        # Calculate additional metrics from history
        prev_close = None
        day_high = None
        day_low = None
        avg_volume = None
        
        if hist is not None and not hist.empty:
            if len(hist) >= 2:
                prev_close = float(hist['Close'].iloc[-2])
            if len(hist) >= 1:
                day_high = float(hist['High'].iloc[-1])
                day_low = float(hist['Low'].iloc[-1])
            if len(hist) >= 20:
                avg_volume = int(hist['Volume'].tail(20).mean())
        
        # Get from info if not in history
        if info:
            if prev_close is None:
                prev_close = info.get('previousClose')
            if day_high is None:
                day_high = info.get('dayHigh')
            if day_low is None:
                day_low = info.get('dayLow')
            if avg_volume is None:
                avg_volume = info.get('averageVolume')
        
        dividend_yield = info.get('dividendYield', 0) if info else 0
        
        # Format values
        def fmt_price(val):
            return f"${val:.2f}" if val else "N/A"
        
        def fmt_large(val):
            if not val:
                return "N/A"
            if val >= 1e12:
                return f"${val/1e12:.2f}T"
            elif val >= 1e9:
                return f"${val/1e9:.2f}B"
            elif val >= 1e6:
                return f"${val/1e6:.2f}M"
            return f"${val:,.0f}"
        
        def fmt_volume(val):
            return f"{val:,.0f}" if val else "N/A"
        
        # Price change
        price_change_str = ""
        if price and prev_close:
            change = price - prev_close
            change_pct = (change / prev_close) * 100
            price_change_str = f" ({change:+.2f} / {change_pct:+.2f}%)"
        
        # Build content
        content = f"""## {company_name} ({ticker})

### Key Metrics

| Metric | Value |
|--------|-------|
| **Current Price** | {fmt_price(price)}{price_change_str} |
| **Market Cap** | {fmt_large(market_cap)} |
| **P/E Ratio** | {f"{pe_ratio:.2f}" if pe_ratio else "N/A"} |
| **52-Week Range** | {fmt_price(week_52_low)} - {fmt_price(week_52_high)} |
| **Day Range** | {fmt_price(day_low)} - {fmt_price(day_high)} |
| **Volume** | {fmt_volume(volume)} |
| **Avg Volume** | {fmt_volume(avg_volume)} |
| **Dividend Yield** | {f"{dividend_yield*100:.2f}%" if dividend_yield else "N/A"} |
| **Beta** | {f"{beta:.2f}" if beta else "N/A"} |

### Analysis

"""
        
        # Add analysis sections
        if pe_ratio:
            if pe_ratio < 15:
                content += f"**Valuation:** P/E of {pe_ratio:.2f} suggests potential value (below market average)\n\n"
            elif pe_ratio > 30:
                content += f"**Valuation:** High P/E of {pe_ratio:.2f} indicates growth premium or overvaluation\n\n"
            else:
                content += f"**Valuation:** Moderate P/E of {pe_ratio:.2f} suggests fair valuation\n\n"
        
        if price and week_52_high and week_52_low:
            position = (price - week_52_low) / (week_52_high - week_52_low) * 100
            if position > 80:
                content += f"**Price Position:** Near 52-week high ({position:.0f}% of range) - potential resistance\n\n"
            elif position < 20:
                content += f"**Price Position:** Near 52-week low ({position:.0f}% of range) - potential support\n\n"
            else:
                content += f"**Price Position:** Mid-range ({position:.0f}% of 52-week range)\n\n"
        
        if beta:
            if beta > 1.5:
                content += f"**Volatility:** High beta ({beta:.2f}) - more volatile than market\n\n"
            elif beta < 0.5:
                content += f"**Volatility:** Low beta ({beta:.2f}) - less volatile, defensive stock\n\n"
            else:
                content += f"**Volatility:** Moderate beta ({beta:.2f}) - moves with market\n\n"
        
        if market_cap:
            if market_cap >= 200e9:
                content += "**Size:** Mega Cap (>$200B) - Industry leader\n\n"
            elif market_cap >= 10e9:
                content += "**Size:** Large Cap ($10B-$200B) - Established company\n\n"
            elif market_cap >= 2e9:
                content += "**Size:** Mid Cap ($2B-$10B) - Growth opportunity\n\n"
            else:
                content += "**Size:** Small Cap (<$2B) - Higher risk/reward\n\n"
        
        content += """### Investment Considerations

- Review earnings reports and financials
- Monitor industry trends and competition
- Evaluate management and governance
- Consider macro factors and sector outlook

---

**⚠️ Disclaimer:** For informational purposes only. Not financial advice. Consult advisors before investing.
"""
        
        return content
    
    def _error_result(self, ticker: str, message: str) -> dict:
        """Return error result"""
        return {
            "ticker": ticker,
            "content": f"## {ticker} - Error\n\n**{message}**\n\nPlease verify the ticker and try again.",
            "structured_data": None
        }