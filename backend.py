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
        stock_data = yf.download(ticker, period="2y", auto_adjust=False)

        if(stock_data.empty):
            raise HTTPException(status_code=404, detail="Stock ticker not found.")
        
        df = stock_data[["Open", "High", "Low", "Close", "Volume"]].copy()
        df.columns = ["Open", "High", "Low", "Close", "Volume"]

        df["MA_10"] = df["Close"].rolling(window=10).mean()
        df["MA_30"] = df["Close"].rolling(window=30).mean()

        delta = df["Close"].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / (loss + 1e-9)
        df["RSI"] = 100 - (100 / (1 + rs))
        df["Avg_volume"] = df["Volume"].rolling(window=20).mean()
        df = df.dropna()

        if(len(df) < 50):
            raise HTTPException(status_code=400, detail="Not enough data for analysis.")
        
        features = ["Close", "MA_10", "MA_30", "RSI", "Volume"]
        x = df[features].values
        y = df["Close"].shift(-1).dropna().values
        x_train = x[:-1]

        model = RandomForestRegressor(n_estimators=estimators, random_state=42)
        model.fit(x_train, y)

        last_row = df.iloc[-1]
        last_features = x[-1].reshape(1, -1)

        predicted_price = float(model.predict(last_features)[0])
        current_price = float(last_row["Close"])
        current_rsi = float(last_row["RSI"])
        current_vol = float(last_row["Volume"])
        avg_vol = float(last_row["Avg_volume"])

        price_change_pct = ((predicted_price - current_price) / current_price) * 100

        reason_list = []
        
        if price_change_pct > 1.5:
            recomendation = "Buy"
            reason_list.append(f"AI predicts upward momentum of +{price_change_pct:.2f}%.")
        elif price_change_pct < -1.5:
            recomendation = "Sell"
            reason_list.append(f"AI predicts downward pressure of {price_change_pct:.2f}%.")
        else:
            recomendation = "Hold"
            reason_list.append(f"AI predicts market stability ({price_change_pct:.2f}%).")

        if current_rsi > 70:
            reason_list.append(f"RSI is {current_rsi:.1f} (Overbought zone - asset is overvalued).")
            if(recomendation == "Buy"):
                recomendation = "Hold"
                reason_list.append("Correction: Buy signal downgraded to HOLD due to overbought risk.")
        elif current_rsi < 35:
            reason_list.append(f"RSI is {current_rsi:.1f} (Oversold zone - good entry price).")
            if (recomendation == "Hold"):
                recomendation = "Buy"
                reason_list.append("Correction: Upgraded to Buy because the asset is historically cheap")

        if current_vol > avg_vol * 1.3:
            reason_list.append("The trading volume is significantly higher than average, confirming strong institutional interest.")
            if recomendation == "Buy": recomendation = "Strong buy"
            if recomendation == "Sell": recomendation = "Strong sell"
        elif current_vol < avg_vol * 0.7 and recomendation != "Hold":
            reason_list.append("Warning: Trading volume is dangerously low. Trend lacks market support.")

        reason = " | ".join(reason_list)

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