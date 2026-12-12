"""Load and clean the Sample Superstore transactions."""
import pandas as pd

from .config import DATA_PATH


def load_transactions(path=DATA_PATH) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["Order Date", "Ship Date"])
    df.columns = [c.strip().lower().replace(" ", "_").replace("-", "_") for c in df.columns]

    # The raw file has one line that is an exact duplicate of another apart from
    # its Row ID. Drop it so revenue isn't double counted (9,994 -> 9,993 rows).
    df = df.drop_duplicates(subset=[c for c in df.columns if c != "row_id"])

    df = df.dropna(subset=["customer_id", "order_id", "order_date", "sales"])
    df["margin"] = df["profit"] / df["sales"]
    df["order_month"] = df["order_date"].dt.to_period("M").dt.to_timestamp()
    return df.reset_index(drop=True)


def snapshot_date(df: pd.DataFrame) -> pd.Timestamp:
    """Reference date for recency: the day after the last order in the data."""
    return df["order_date"].max() + pd.Timedelta(days=1)
