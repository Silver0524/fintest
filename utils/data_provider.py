import os
import pandas as pd
import yfinance as yf

def get_historical_data(ticker: str, start_date: str, end_date: str, cache_dir: str = "data") -> pd.DataFrame:
    """
    Retrieves historical stock/crypto daily price data from yfinance.
    Caches the results locally as CSV to prevent repeated network requests.
    """
    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, f"{ticker}_{start_date}_{end_date}.csv")
    
    if os.path.exists(cache_path):
        print(f"Loading cached data for {ticker} from {cache_path}")
        df = pd.read_csv(cache_path, index_col="Date", parse_dates=True)
        return df
        
    print(f"Downloading historical data for {ticker} from {start_date} to {end_date}...")
    try:
        # Download historical data
        ticker_data = yf.Ticker(ticker)
        df = ticker_data.history(start=start_date, end=end_date, interval="1d")
        
        if df.empty:
            raise ValueError(f"No data returned for ticker '{ticker}' in the specified range.")
            
        # Standardize index name and timezone info if any
        df.index = pd.to_datetime(df.index).tz_localize(None)
        
        # Save to cache
        df.to_csv(cache_path)
        print(f"Successfully cached data to {cache_path}")
        return df
    except Exception as e:
        print(f"Error fetching data for {ticker}: {e}")
        raise
