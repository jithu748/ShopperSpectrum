from utils.data_loader import load_data
from utils.recommendation import load_rules
from utils.recommendation import recommend_product

df, rfm = load_data()

rules = load_rules()

print(
    recommend_product(
        "WHITE HANGING HEART",
        rules
    ).head()
)