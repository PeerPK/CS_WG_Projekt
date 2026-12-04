"""Rating predictions for the recipe app.

One ridge regression per flatmate, trained on their 1-10 ratings.
Features are 0/1 columns for cuisine, diet, tags and some ingredients.
"""
import pandas as pd
from sklearn.linear_model import Ridge

MIN_RATINGS = 3   # below this we don't train, cooking.py uses a fallback
NEUTRAL = 5.5     # middle of 1-10

# ingredient words we look for in the ingredient text
INGREDIENTS = ("chicken beef bacon sausage salmon tuna shrimp tofu egg cheese cheddar parmesan mozzarella feta "
               "cream yogurt mushroom garlic onion tomato chili ginger coconut cilantro basil lemon olives spinach potato "
               "rice pasta spaghetti noodle bean lentil chickpea avocado broccoli eggplant zucchini carrot pumpkin peanut "
               "honey chocolate curry").split()

DIETS = {"meat": "dishes with meat", "pesce": "fish dishes", "veg": "vegetarian dishes", "vegan": "vegan dishes"}

# Idea: our own. Implementation: written with help from Claude.
def features(recipes: pd.DataFrame) -> pd.DataFrame:
    """Recipes -> 0/1 feature matrix, indexed by recipe id."""
    X = pd.get_dummies(recipes[["cuisine", "diet"]], dtype=float)
    tags = recipes["tags"].fillna("").str.get_dummies(sep=",").add_prefix("tag_")
    # also matches plurals, e.g. tomato/tomatoes, mushroom/Mushrooms
    ing = pd.DataFrame({"ing_" + w: recipes["ingredients"].str.contains(rf"\b{w}(?:e?s)?\b", case=False, na=False)
                        for w in INGREDIENTS}, dtype=float)
    X = pd.concat([X, tags, ing], axis=1)
    X.index = recipes["id"]
    return X.drop(columns="tag_", errors="ignore")  # empty tag column, if there is one

# Written by us; Claude only used for error checking and tidying up the comments.
def train(ratings: pd.DataFrame, X: pd.DataFrame):
    """Fit a model on one person's ratings (columns recipe, score). None if there are too few."""
    ratings = ratings[ratings["recipe"].isin(X.index)]  # skip deleted recipes
    if len(ratings) < MIN_RATINGS:
        return None
    model = Ridge(alpha=1.0)  # regularisation keeps weights small with only a few ratings
    model.fit(X.loc[ratings["recipe"]], ratings["score"])
    return model

# Written by us; Claude only used for error checking and tidying up the comments.
def predict(model, X: pd.DataFrame) -> pd.Series:
    # linear model can go below 1 or above 10
    return pd.Series(model.predict(X), index=X.index).clip(1, 10)

# Idea: our own. Implementation: written with help from Claude.
def weights(model, X: pd.DataFrame) -> pd.Series:
    """Weight per feature with readable labels, for the chart in cooking.py."""
    def label(col):
        return col.replace("cuisine_", "cuisine: ").replace("diet_", "diet: ").replace("tag_", "tag: ")
    return pd.Series(model.coef_, index=[label(c) for c in X.columns]).sort_values()

# Written by us; Claude only used for error checking and tidying up the comments.
def explain(model, X: pd.DataFrame, k: int = 3) -> tuple[list, list]:
    """Top k likes and dislikes, ignoring weights between -0.1 and 0.1."""
    coefs = pd.Series(model.coef_, index=X.columns).sort_values()
    likes = [friendly(c) for c, w in coefs[::-1].items() if w > 0.1][:k]
    dislikes = [friendly(c) for c, w in coefs.items() if w < -0.1][:k]
    return likes, dislikes

# Written by us; Claude only used for error checking and tidying up the comments.
def friendly(col: str) -> str:
    """'cuisine_indian' -> 'Indian food', 'tag_cakes' -> 'cakes'"""
    if col.startswith("cuisine_"):
        return "dishes from other cuisines" if col == "cuisine_other" else col[8:].title() + " food"
    if col.startswith("diet_"):
        return DIETS[col[5:]]
    return col[4:]  