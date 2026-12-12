"""Category and sub-category profitability, including the effect of discounting."""
import pandas as pd


def _summarise(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    total = df["sales"].sum()
    g = df.groupby(by).agg(
        revenue=("sales", "sum"),
        profit=("profit", "sum"),
        orders=("order_id", "nunique"),
        avg_discount=("discount", "mean"),
    )
    g["margin"] = g["profit"] / g["revenue"]
    g["revenue_share"] = g["revenue"] / total
    return g.sort_values("revenue", ascending=False).reset_index()


def category_table(df):
    return _summarise(df, ["category"])


def subcategory_table(df):
    return _summarise(df, ["category", "sub_category"])


def discount_bands(df: pd.DataFrame) -> pd.DataFrame:
    bins = [-0.01, 0.0, 0.1, 0.2, 0.3, 0.5, 1.0]
    labels = ["0%", "1-10%", "11-20%", "21-30%", "31-50%", ">50%"]
    d = df.assign(discount_band=pd.cut(df["discount"], bins=bins, labels=labels))
    g = d.groupby(["category", "discount_band"], observed=True).agg(
        revenue=("sales", "sum"), profit=("profit", "sum"), lines=("sales", "size"))
    g["margin"] = g["profit"] / g["revenue"]
    return g.reset_index()


def monthly_trend(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("order_month").agg(revenue=("sales", "sum"), profit=("profit", "sum"),
                                      customers=("customer_id", "nunique"))
    g = g.reset_index()
    g["month"] = g["order_month"].dt.strftime("%Y-%m")
    return g.drop(columns="order_month")
