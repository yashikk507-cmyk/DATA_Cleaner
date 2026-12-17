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
    source = pd.DataFrame({"score": [10.0, None, 30.0], "city": ["Delhi", "Mumbai", None]})
    cleaned, report = clean_dataset(source, missing_strategy="fill_mean")
    assert cleaned["score"].isna().sum() == 0
    assert cleaned.loc[1, "score"] == 20
    assert cleaned.loc[2, "city"] == "Delhi"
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


def test_data_pilot_answers_revenue_from_currency_text_amount_column():
    df = pd.DataFrame({"date": ["2026-01-01", "2026-01-02", "2026-01-03"], "description": ["A", "B", "C"], "amount": ["₹1,200", "₹800", "₹1,000"], "type": ["Sale", "Sale", "Sale"]})
    answer = answer_question(df, "What is the average revenue?")
    assert "amount" in answer
    assert "1,000.000" in answer
    assert "Which numeric column" not in answer


def test_profile_infers_currency_text_as_numeric():
    profile = profile_dataset(pd.DataFrame({"amount": ["₹1,200", "₹800", None]}))
    assert "amount" in profile["numeric_summary"]["column"].tolist()



def test_highest_shows_formatted_value_and_record_details_not_row_index():
    df = pd.DataFrame({
        "date": ["01-04-2026", "02-04-2026"],
        "description": ["Salary credit", "Groceries"],
        "amount": ["₹52,000.00", "₹1,200.00"],
        "type": ["credit", "debit"],
    })
    answer = answer_question(df, "What is the highest amount?")
    assert "52,000.00" in answer
    assert "Salary credit" in answer
    assert "01-04-2026" in answer
    assert "credit" in answer
    assert "row index" not in answer


def test_highest_handles_duplicate_dataframe_indexes():
    df = pd.DataFrame({"description": ["First", "Second"], "sales": [10, 50]}, index=[0, 0])
    answer = answer_question(df, "Highest sales")
    assert "50.00" in answer
    assert "Second" in answer
    assert "row index" not in answer

def test_highest_handles_numeric_column_with_no_values():
    df = pd.DataFrame({"sales": [float("nan"), float("nan")]})
    answer = answer_question(df, "What is the highest sales?")
    assert answer == "Column sales has no numeric values to analyse."


def test_lowest_handles_numeric_column_with_no_values():
    df = pd.DataFrame({"sales": [float("nan"), float("nan")]})
    answer = answer_question(df, "What is the lowest sales?")
    assert answer == "Column sales has no numeric values to analyse."



def test_average_without_column_returns_average_for_all_numeric_columns():
    df = pd.DataFrame({"rating": [3, 4, 5], "duration_days": [2, 4, 6], "name": ["A", "B", "C"]})
    answer = answer_question(df, "Average")
    assert "Average of each numeric column" in answer
    assert "**rating**: 4.000" in answer
    assert "**duration_days**: 4.000" in answer
    assert "Which numeric column" not in answer


def test_average_named_column_returns_only_that_column():
    df = pd.DataFrame({"rating": [3, 4, 5], "duration_days": [2, 4, 6]})
    answer = answer_question(df, "Average rating")
    assert answer == "The average of **rating** is **4.000**."
