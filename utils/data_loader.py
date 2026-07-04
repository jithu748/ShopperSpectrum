import pandas as pd


def load_data():

    df = pd.read_csv("data/cleaned_online_retail.csv")
    rfm = pd.read_csv("data/rfm_data.csv")

    if "Revenue" not in df.columns:
        df["Revenue"] = df["Quantity"] * df["UnitPrice"]

    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])

    return df, rfm