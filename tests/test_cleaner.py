import pandas as pd
from cleaner import clean_column_names, clean_dataset, profile_dataset, answer_question


def test_column_names_are_normalised_and_unique():
    result = clean_column_names(pd.DataFrame([[1, 2]], columns=[" Order Date ", "Order Date"]))
    assert list(result.columns) == ["order_date", "order_date_2"]


def test_clean_dataset_removes_duplicates_and_converts_currency():
    source = pd.DataFrame({" Amount ": ["₹1,200", "₹1,200", "$500"], "Name ": [" A ", " A ", "B"]})
    cleaned, report = clean_dataset(source)
    assert len(cleaned) == 2
    assert cleaned["amount"].tolist() == [1200, 500]
    assert report["duplicates_removed"] == 1


def test_missing_fill_mean_and_mode():
    source = pd.DataFrame({"score": [10.0, None, 30.0], "city": ["Delhi", "Mumbai", "Delhi"]})
    cleaned, report = clean_dataset(source, missing_strategy="fill_mean")
    assert cleaned["score"].isna().sum() == 0
    assert cleaned.loc[1, "score"] == 20
    assert cleaned.loc[1, "city"] == "Delhi"
    assert report["missing_after"] == 0


def test_profile_reports_shape_and_missing():
    profile = profile_dataset(pd.DataFrame({"a": [1, None], "b": ["x", "y"]}))
    assert profile["rows"] == 2
    assert profile["columns"] == 2
    assert profile["missing_cells"] == 1
    assert list(profile["missing_by_column"].columns) == ["column", "missing", "missing_pct"]


def test_profile_works_without_numeric_columns():
    profile = profile_dataset(pd.DataFrame({"name": ["A", "B"], "city": ["Delhi", None]}))
    assert profile["numeric_summary"].empty
    assert profile["completeness"] == 75


def test_local_data_assistant_answers_questions():
    df = pd.DataFrame({"sales": [10, 20, 30], "city": ["A", "B", "A"]})
    assert "20.000" in answer_question(df, "What is the average sales?")
    assert "3 rows" in answer_question(df, "How many rows?")
