import pandas as pd
import re


def _normalize_product_name(value):

    return str(value).strip().casefold()


def _extract_products(value):

    if pd.isna(value):

        return []

    return [item.strip() for item in re.findall(r"'([^']+)'", str(value)) if item.strip()]


def _first_product(value):

    products = _extract_products(value)

    if products:

        return products[0]

    return str(value).strip()


def load_rules():
    return pd.read_csv("data/association_rules.csv")


def get_products(df):
    return sorted(df["Description"].dropna().unique())


def get_rule_products(rules):

    product_names = set()

    for column in ("antecedents", "consequents"):

        if column not in rules.columns:

            continue

        for value in rules[column].dropna():

            product_names.update(_extract_products(value))

    return sorted(product_names)


def get_best_selling_products(df, top_n=5):

    return (
        df.groupby("Description", as_index=False)["Quantity"]
        .sum()
        .sort_values(by=["Quantity", "Description"], ascending=[False, True])
        .head(top_n)
        .rename(
            columns={
                "Description": "Recommended Product",
                "Quantity": "Units Sold"
            }
        )
    )


def recommend_product(product_name, rules):

    product_name = _normalize_product_name(product_name)

    filtered_rules = rules.copy()
    filtered_rules["_antecedent_items"] = filtered_rules["antecedents"].apply(_extract_products)
    filtered_rules["_consequent_items"] = filtered_rules["consequents"].apply(_extract_products)

    recommendations = filtered_rules[
        filtered_rules["_antecedent_items"].apply(
            lambda items: any(_normalize_product_name(item) == product_name for item in items)
        )
    ]

    if recommendations.empty:

        recommendations = filtered_rules[
            filtered_rules["_consequent_items"].apply(
                lambda items: any(_normalize_product_name(item) == product_name for item in items)
            )
        ]

    recommendations = recommendations.drop(
        columns=["_antecedent_items", "_consequent_items"],
        errors="ignore"
    )

    recommendations = recommendations.sort_values(
        by="lift",
        ascending=False
    )

    return recommendations.head(10)


def recommend_products_for_customer(customer_id, df, rules, top_n=5):

    customer_id = pd.to_numeric(customer_id, errors="coerce")

    customer_history = (
        df[pd.to_numeric(df["CustomerID"], errors="coerce") == customer_id]["Description"]
        .dropna()
        .astype(str)
        .str.strip()
    )

    customer_history = [product for product in customer_history if product]

    if not customer_history:

        fallback = get_best_selling_products(df, top_n=top_n)
        fallback["Recommendation Source"] = "Best Sellers"

        return fallback

    customer_history = list(dict.fromkeys(customer_history))

    recommendations = []

    for source_product in customer_history:

        product_recommendations = recommend_product(source_product, rules)

        if product_recommendations.empty:

            continue

        cleaned = product_recommendations.copy()
        cleaned["Source Product"] = source_product
        cleaned["Recommended Product"] = cleaned["consequents"].apply(_first_product)
        cleaned = cleaned[["Source Product", "Recommended Product", "confidence", "lift"]]
        recommendations.append(cleaned)

    if recommendations:

        recommendations = pd.concat(recommendations, ignore_index=True)

        recommendations = recommendations[
            recommendations["Recommended Product"].astype(str).str.strip() != ""
        ]

        purchased_products = {
            _normalize_product_name(product)
            for product in customer_history
        }

        recommendations = recommendations[
            ~recommendations["Recommended Product"].apply(_normalize_product_name).isin(purchased_products)
        ]

        if not recommendations.empty:

            recommendations["Confidence (%)"] = (recommendations["confidence"] * 100).round(2)
            recommendations = recommendations.sort_values(
                by=["lift", "Confidence (%)"],
                ascending=[False, False]
            )
            recommendations = recommendations.drop_duplicates(
                subset=["Recommended Product"],
                keep="first"
            ).head(top_n)

            return recommendations[
                ["Source Product", "Recommended Product", "Confidence (%)", "lift"]
            ].rename(columns={"lift": "Lift"})

    fallback = get_best_selling_products(df, top_n=top_n)
    fallback["Recommendation Source"] = "Best Sellers"

    return fallback