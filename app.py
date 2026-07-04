from utils.recommendation import load_rules
from utils.recommendation import get_products
from utils.recommendation import get_rule_products
from utils.recommendation import recommend_product
from utils.recommendation import recommend_products_for_customer





import streamlit as st
import pandas as pd
import plotly.express as px
from utils.data_loader import load_data
from utils.segmentation import get_customer

# ----------------------------------
# Page Configuration
# ----------------------------------

st.set_page_config(
    page_title="Shopper Spectrum",
    layout="wide"
)

# ----------------------------------
# Load Data
# ----------------------------------

df, rfm = load_data()
rules = load_rules()

# ----------------------------------
# Sidebar
# ----------------------------------

st.sidebar.title("Shopper Spectrum")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Customer Segmentation",
        "Product Recommendation",
        "Business Insights",
        "About"
    ]
)

# ==========================================
# DASHBOARD
# ==========================================

if page == "Dashboard":

    st.title("Customer Analytics Dashboard")

    # Dashboard Metrics
    revenue = df["Revenue"].sum()
    customers = df["CustomerID"].nunique()
    products = df["Description"].nunique()
    orders = df["InvoiceNo"].nunique()

    average_order = (
        df.groupby("InvoiceNo")["Revenue"]
        .sum()
        .mean()
    )

    top_country = (
        df.groupby("Country")["Revenue"]
        .sum()
        .idxmax()
    )

    top_customer = (
        df.groupby("CustomerID")["Revenue"]
        .sum()
        .idxmax()
    )

    

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Revenue", f"${revenue:,.2f}")
    c2.metric("Customers", customers)
    c3.metric("Products", products)

    c4, c5, c6 = st.columns(3)

    c4.metric("Orders", orders)
    c5.metric("Average Order Value", f"${average_order:,.2f}")
    c6.metric("Top Customer", int(top_customer))

    st.info(
    f"""
    Business Summary

    • Total Revenue Generated: ${revenue:,.2f}

    • Highest Revenue Country: {top_country}

    • Total Customers: {customers}

    • Total Orders: {orders}
    """
)

    st.divider()

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("Top Selling Products")

        top_products = (
            df.groupby("Description")["Quantity"]
            .sum()
            .sort_values(ascending=False)
            .head(10)
            .reset_index()
        )

        fig = px.bar(
            top_products,
            x="Quantity",
            y="Description",
            orientation="h"
        )

        st.plotly_chart(fig, use_container_width=True)

    with col2:

        st.subheader("Country Revenue")

        country = (
            df.groupby("Country")["Revenue"]
            .sum()
            .sort_values(ascending=False)
            .head(10)
            .reset_index()
        )

        fig = px.bar(
            country,
            x="Country",
            y="Revenue"
        )

        st.plotly_chart(fig, use_container_width=True)

    st.divider()

    monthly = df.copy()

    monthly["Month"] = (
        pd.to_datetime(monthly["InvoiceDate"])
        .dt.to_period("M")
        .astype(str)
    )

    monthly = (
        monthly.groupby("Month")["Revenue"]
        .sum()
        .reset_index()
    )

    fig = px.line(
        monthly,
        x="Month",
        y="Revenue",
        markers=True
    )

    st.subheader("Monthly Revenue Trend")

    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    st.subheader("Customer Segments")

    segments = (
        rfm["Customer_Segment"]
        .value_counts()
        .reset_index()
    )

    segments.columns = ["Segment", "Count"]

    fig = px.pie(
        segments,
        names="Segment",
        values="Count"
    )

    st.plotly_chart(fig, use_container_width=True)

# ==========================================
# CUSTOMER SEGMENTATION
# ==========================================


elif page == "Customer Segmentation":

    st.title("Customer Segmentation")

    customer_id = st.selectbox(
        "Select Customer ID",
        sorted(rfm["CustomerID"].astype(int).unique())
    )

    if st.button("Search Customer"):

        customer = get_customer(customer_id, rfm)

        if customer.empty:

            st.error("Customer not found.")

        else:

            customer = customer.iloc[0]

            st.success("Customer Found")

            col1, col2 = st.columns(2)

            with col1:

                st.metric(
                    "Customer ID",
                    int(customer["CustomerID"])
                )

                st.metric(
                    "Recency (Days)",
                    int(customer["Recency"])
                )

                st.metric(
                    "Frequency",
                    int(customer["Frequency"])
                )

            with col2:

                st.metric(
                    "Monetary Value",
                    f"${customer['Monetary']:,.2f}"
                )

                st.metric(
                    "RFM Score",
                    customer["RFM_Score"]
                )

                st.metric(
                    "Customer Segment",
                    customer["Customer_Segment"]
                )

            st.divider()

            st.subheader("Customer Summary")

            st.write(
                f"""
                **Customer ID:** {int(customer["CustomerID"])}

                **Customer Segment:** {customer["Customer_Segment"]}

                **RFM Score:** {customer["RFM_Score"]}
                """
            )

            st.subheader("Customer Details Table")

            st.dataframe(customer.to_frame().T, use_container_width=True)

            st.subheader("Recommended Products")

            customer_recommendations = recommend_products_for_customer(
                customer_id,
                df,
                rules,
                top_n=5
            )

            st.dataframe(
                customer_recommendations,
                use_container_width=True
            )



# ==========================================
# PRODUCT RECOMMENDATION
# ==========================================

elif page == "Product Recommendation":

    st.title("Product Recommendation System")

    st.write("Select a product to view the top recommendations.")

    products = get_rule_products(rules)

    selected_product = st.selectbox(
        "Select Product",
        products
    )

    if st.button("Get Recommendations"):

        recommendations = recommend_product(
            selected_product,
            rules
        )

        if recommendations.empty:

            st.warning(
                "No recommendations found for the selected product."
            )

        else:

            st.success(
                f"Top Recommendations for '{selected_product}'"
            )

            recommendations = recommendations.copy()

            recommendations["confidence"] = (
                recommendations["confidence"] * 100
            ).round(2)

            recommendations = recommendations.rename(
                columns={
                    "antecedents": "Selected Product",
                    "consequents": "Recommended Product",
                    "confidence": "Confidence (%)",
                    "lift": "Lift"
                }
            )

            st.dataframe(
                recommendations,
                use_container_width=True
            )

            csv = recommendations.to_csv(index=False)

            st.download_button(
                "Download Recommendations",
                csv,
                file_name="recommendations.csv",
                mime="text/csv"
            )

# ==========================================
# BUSINESS INSIGHTS
# ==========================================

elif page == "Business Insights":

    st.title("Business Insights")

    revenue = df["Revenue"].sum()

    highest_country = (
        df.groupby("Country")["Revenue"]
        .sum()
        .idxmax()
    )

    highest_country_revenue = (
        df.groupby("Country")["Revenue"]
        .sum()
        .max()
    )

    top_customer = (
        df.groupby("CustomerID")["Revenue"]
        .sum()
        .idxmax()
    )

    top_customer_revenue = (
        df.groupby("CustomerID")["Revenue"]
        .sum()
        .max()
    )

    top_product = (
        df.groupby("Description")["Revenue"]
        .sum()
        .idxmax()
    )

    average_order = (
        df.groupby("InvoiceNo")["Revenue"]
        .sum()
        .mean()
    )

    monthly = df.copy()
    monthly["Month"] = pd.to_datetime(
        monthly["InvoiceDate"]
    ).dt.to_period("M")

    best_month = (
        monthly.groupby("Month")["Revenue"]
        .sum()
        .idxmax()
    )

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "Total Revenue",
            f"${revenue:,.2f}"
        )

        st.metric(
            "Highest Revenue Country",
            highest_country
        )

        st.metric(
            "Top Customer",
            int(top_customer)
        )

    with col2:

        st.metric(
            "Average Order Value",
            f"${average_order:,.2f}"
        )

        st.metric(
            "Best Sales Month",
            str(best_month)
        )

        st.metric(
            "Top Product",
            top_product
        )

    st.divider()

    st.subheader("Business Summary")

    st.write(f"""
**Total Revenue:** ${revenue:,.2f}

**Highest Revenue Country:** {highest_country}

**Country Revenue:** ${highest_country_revenue:,.2f}

**Top Customer:** {int(top_customer)}

**Customer Revenue:** ${top_customer_revenue:,.2f}

**Top Product:** {top_product}

**Best Sales Month:** {best_month}
""")

# ==========================================
# ABOUT
# ==========================================

elif page == "About":

    st.title("About")

    st.write(
        """
        Shopper Spectrum is a customer analytics project
        developed using the Online Retail Dataset.

        Features:

        • Customer Segmentation using RFM

        • Product Recommendation using Apriori

        • Business Dashboard

        • Interactive Visualizations

        Technologies:

        Python

        Pandas

        Plotly

        Streamlit

        Mlxtend
        """
    )