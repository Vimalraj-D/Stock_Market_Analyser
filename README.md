# Finance Agent AI 📊

AI-Powered Stock Market Analysis with beautiful visualizations and accurate insights.

## 🎯 Key Improvements

### Fixed Issues:
✅ **No more "Running:" messages** - Clean, professional output  
✅ **Tool calls hidden** - Only shows relevant analysis  
✅ **Better error handling** - User-friendly error messages  
✅ **Proper data parsing** - Accurate metric extraction  

### New Features:
🎨 **Beautiful UI/UX** - Modern, gradient design with smooth animations  
📊 **Interactive Charts** - Visual comparison with Chart.js  
📈 **Metric Cards** - Quick overview of key stock metrics  
🔍 **Clean Data Display** - Formatted tables and structured information  
⚡ **Fast & Responsive** - Optimized loading states and transitions  

## 📋 Prerequisites

- Python 3.8+
- Node.js (optional, for testing)
- Groq API Key (free at https://console.groq.com)

## 🚀 Installation

### 1. Clone or Set Up Your Project

```bash
# Create project directory
mkdir finance-agent-ai
cd finance-agent-ai

# Create backend and frontend folders
mkdir backend frontend
mkdir frontend/css frontend/js
```

### 2. Set Up Backend

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install phidata groq fastapi uvicorn python-dotenv yfinance duckduckgo-search
```

### 3. Configure Environment Variables

Create `.env` file in the `backend` directory:

```env
GROQ_API_KEY=your_groq_api_key_here
```

Get your free Groq API key from: https://console.groq.com

### 4. Add Python Files

Place these files in the `backend` directory:
- `agents.py` (Updated version provided)
- `main.py` (Your existing file)

### 5. Add Frontend Files

Place these files in the `frontend` directory:

**frontend/index.html** (Enhanced version provided)

**frontend/css/style.css** (Enhanced version provided)

**frontend/js/api.js** (Your existing file)

**frontend/js/app.js** (Enhanced version provided)

## 🎮 Usage

### 1. Start the Backend Server

```bash
cd backend
python main.py
```

Server will run at: `http://localhost:8000`

### 2. Open the Frontend

Open `frontend/index.html` in your web browser, or use a local server:

```bash
# Using Python
cd frontend
python -m http.server 8080

# Using Node.js
npx http-server -p 8080
```

Then visit: `http://localhost:8080`

## 📱 Features

### 1. Stock Analysis
- Enter any stock ticker (e.g., AAPL, GOOGL, TSLA)
- Get comprehensive analysis with:
  - Current price
  - Market capitalization
  - P/E ratio
  - 52-week range
  - Latest market news
  - Detailed fundamentals

### 2. Compare Stocks
- Compare 2-5 stocks side-by-side
- Visual charts showing:
  - Price comparison
  - P/E ratio comparison
- Individual metric cards for each stock

### 3. Market Overview
- Current market conditions
- Major indices performance
- Market trends and news

## 🎨 UI Features

- **Modern Gradient Design** - Eye-catching blue gradients
- **Smooth Animations** - Fade-in effects and hover animations
- **Responsive Layout** - Works on desktop, tablet, and mobile
- **Loading States** - Clear feedback during API calls
- **Error Handling** - User-friendly error messages
- **Metric Cards** - Visual display of key metrics
- **Interactive Charts** - Compare multiple stocks visually

## 🔧 Troubleshooting

### Issue: "Running:" messages still showing
**Solution**: Make sure you're using the updated `agents.py` file with `show_tool_calls=False`

### Issue: CORS errors
**Solution**: Make sure the frontend is accessing the correct backend URL in `api.js`:
```javascript
const API_BASE_URL = 'http://localhost:8000/api';
```

### Issue: No data showing
**Solution**: 
1. Check that your Groq API key is valid
2. Verify the backend server is running
3. Check browser console for errors

### Issue: Chart not displaying
**Solution**: Make sure Chart.js CDN is loading:
```html
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
```

## 📊 API Endpoints

- `POST /api/analyze` - Analyze a single stock
- `POST /api/compare` - Compare multiple stocks
- `GET /api/market-overview` - Get market overview

## 🔐 Security Notes

- Never commit your `.env` file with API keys
- Use environment variables for sensitive data
- Consider rate limiting for production use

## 📝 Customization

### Change Colors
Edit CSS variables in `style.css`:
```css
:root {
    --primary-color: #2563eb;  /* Change to your preferred color */
    --primary-hover: #1d4ed8;
}
```

### Modify Chart Styles
Edit chart configuration in `app.js`:
```javascript
backgroundColor: 'rgba(37, 99, 235, 0.7)'  // Change colors
```

## 🤝 Contributing

Feel free to fork and customize this project for your needs!

## 📄 License

This project is open source and available under the MIT License.

## 🙏 Credits

- **Groq** - Fast LLM inference
- **PhiData** - Agent framework
- **Chart.js** - Beautiful charts
- **Marked.js** - Markdown rendering

## 📞 Support

If you encounter issues:
1. Check the troubleshooting section
2. Verify all dependencies are installed
3. Ensure your API key is valid
4. Check browser console for errors

---

**Enjoy analyzing stocks with AI! 📈💹**