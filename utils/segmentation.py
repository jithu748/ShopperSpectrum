import pandas as pd


def get_customer(customer_id, rfm):

    customer_id = pd.to_numeric(customer_id, errors="coerce")

    customer = rfm[pd.to_numeric(rfm["CustomerID"], errors="coerce") == customer_id]

    return customer


def get_segment_count(rfm):

    return (
        rfm["Customer_Segment"]
        .value_counts()
        .reset_index()
        .rename(
            columns={
                "index": "Segment",
                "Customer_Segment": "Count"
            }
        )
    )



def total_segments(rfm):

    return rfm["Customer_Segment"].unique()