from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sklearn.ensemble import RandomForestRegressor
import yfinance as yf
import pandas as pd
import numpy as np

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def root():
    return FileResponse("static/index.html")

@app.get("/api/predict")
def predict_stock(ticker: str, estimators: int = 100):
    try:
        stock_data = yf.download(ticker, period="2y")

        if(stock_data.empty):
            raise HTTPException(status_code=404, detail="Stock ticker not found.")
        
        df = stock_data[["Close"]].copy()
        df.columns = ["Close"]

        df["MA_10"] = df["Close"].rolling(window=10).mean()
        df["MA_30"] = df["Close"].rolling(window=30).mean()
        df = df.dropna()

        if(len(df) < 50):
            raise HTTPException(status_code=400, detail="Not enough data for analysis.")
        
        x = df[["Close", "MA_10", "MA_30"]].values
        y = df["Close"].shift(-1).dropna().values
        x_train = x[:-1]

        model = RandomForestRegressor(n_estimators=estimators, random_state=42)
        model.fit(x_train, y)

        last_features = x[-1].reshape(1, -1)
        predicted_price = float(model.predict(last_features)[0])
        current_price = float(df["Close"].iloc[-1])

        price_change_pct = ((predicted_price - current_price) / current_price) * 100
        
        if price_change_pct > 1.5:
            recomendation = "Buy"
            reason = f"The system predicts a {price_change_pct:.2f}% growth. The trend is positive."
        elif price_change_pct < -1.5:
            recomendation = "Sell"
            reason = f"The system predicts a {abs(price_change_pct):.2f}% drop. The risk is high."
        else:
            recomendation = "Hold"
            reason = f"The predicted change is minimal ({price_change_pct:.2f}%). The market is stagnant."

        history_tail = df.tail(30)
        dates = history_tail.index.strftime("%Y-%m-%d").tolist()
        prices = history_tail["Close"].tolist()

        return{
            "ticker" : ticker.upper(),
            "current_price" : round(current_price, 2),
            "predicted_price" : round(predicted_price, 2),
            "recommendation" : recomendation,
            "reason" : reason,
            "chart_dates" : dates,
            "chart_prices" : prices
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)