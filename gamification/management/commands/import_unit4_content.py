import re
from django.core.management.base import BaseCommand
from django.db import transaction

from coding.models import CodingQuestion, TestCase
from curriculum.models import Notes, Topic, Unit
from practice.models import IdealAnswer, Question, QuestionConcept, QuestionKeyword


STOPWORDS = {
    'a', 'an', 'the', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
    'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'from', 'as', 'into',
    'and', 'or', 'but', 'if', 'then', 'so', 'that', 'this', 'these', 'those',
    'it', 'its', 'they', 'their', 'we', 'our', 'you', 'your', 'which', 'who',
    'what', 'when', 'where', 'how', 'can', 'could', 'would', 'should', 'will',
    'do', 'does', 'did', 'has', 'have', 'had', 'also', 'used', 'use', 'using',
    'example', 'examples', 'called', 'means', 'such', 'one', 'two', 'three',
}


def _extract_keywords(text: str, limit: int = 6) -> list[str]:
    tokens = re.findall(r'[A-Za-z0-9_+#=<>!\.\(\)]+', text.lower())
    seen = []
    for tok in tokens:
        clean = tok.strip('.,:;[]"\'')
        if len(clean) >= 3 and clean not in STOPWORDS and clean not in seen:
            seen.append(clean)
        if len(seen) >= limit:
            break
    return seen


def _extract_concepts(answer: str) -> list[str]:
    sentences = [s.strip() for s in re.split(r'[.;]+', answer) if len(s.strip()) > 12]
    return sentences[:3] if sentences else [answer[:120]]


class Command(BaseCommand):
    help = 'Import Unit 4 Notes, 50 Theory Questions, and 30 Descriptive Pandas Coding Questions.'

    @transaction.atomic
    def handle(self, *args, **options):
        unit4 = Unit.objects.get(number=4)
        topics = {t.order: t for t in Topic.objects.filter(unit=unit4).order_by('order')}

        Notes.objects.filter(topic__unit=unit4).delete()
        Question.objects.filter(unit=unit4).exclude(question_type='mcq').delete()
        CodingQuestion.objects.filter(unit=unit4).delete()

        # =========================================================================
        # 1. UNIT 4 NOTES (Mapped to Topics 1..7)
        # =========================================================================
        notes_data = [
            (1, '1. Series & DataFrame Creation', """1.1 What is Pandas?
Pandas is Python's most popular library for data analysis and manipulation—think of it as 'Excel inside Python'. While NumPy excels at homogeneous numerical arrays, Pandas handles labeled tabular data with mixed types (strings, numbers, dates, missing values).

import pandas as pd
print(pd.__version__)

1.2 Pandas Series (1D)
A Series is a 1D labeled array (like a single column in Excel) consisting of values and an `index`.

marks = pd.Series([85, 90, 78], index=["Aarav", "Priya", "Rohan"])
print(marks)
print(marks["Priya"])  # 90

1.3 Pandas DataFrame (2D)
A DataFrame is a 2D labeled table with rows and columns. Each column is a Pandas Series.

data = {
    "Name": ["Aarav", "Priya", "Rohan", "Neha"],
    "Age": [20, 21, 19, 22],
    "Marks": [85, 92, 78, 88]
}
df = pd.DataFrame(data)

Quick Inspection Methods:
• `df.head(2)` -> First 2 rows
• `df.tail(2)` -> Last 2 rows
• `df.shape` -> `(4, 3)`
• `df.columns` -> Column names
• `df.info()` -> Structure, non-null counts & dtypes
• `df.describe()` -> Statistical summary"""),

            (2, '2. Reading & Writing CSV Files', """In real-world projects, datasets are loaded from CSV files using `pd.read_csv()`.

df = pd.read_csv("students.csv")

Useful `read_csv()` Parameters:
• `sep=";"` -> Custom delimiter (e.g., semicolon or tab `\\t`)
• `nrows=10` -> Read only the first 10 rows
• `usecols=["Name", "Salary"]` -> Load only specific columns
• `na_values=["?", "N/A"]` -> Convert custom markers into `NaN`
• `header=None, names=["ID", "Name", "Score"]` -> CSV without header row
• `chunksize=50000` -> Stream massive files in chunks without running out of RAM

Exporting to CSV:
df.to_csv("cleaned_students.csv", index=False)  # index=False avoids saving extra index column"""),

            (3, '3. Data Cleaning Essentials', """Real-world data often has duplicates, wrong data types, or unwanted columns.

Key Cleaning Tools:
• `inplace=True`: Modifies the original DataFrame directly instead of returning a new copy.
• Duplicate Detection & Removal:
  `df.duplicated()` -> Returns Boolean Series
  `df.drop_duplicates()` -> Removes duplicate rows (keeps first by default)
• Safe Type Conversion:
  `pd.to_numeric(df["Price"], errors="coerce")` -> Converts strings to numbers and turns invalid text into `NaN`.
• `df.replace(to_replace, value)` -> Replaces specific values across the DataFrame."""),

            (4, '4. Handling Missing Values (NaN)', """`NaN` (Not a Number) marks missing or undefined data in Pandas.

1. Detecting Missing Values:
`df.isnull().sum()` -> Counts missing values in every column.

2. Removing Missing Values:
`df.dropna()` -> Drops rows containing any `NaN` (`axis=1` drops columns; `how='all'` drops only if all values are NaN).

3. Filling Missing Values:
`df["Score"].fillna(0)` -> Fill with a constant
`df["Age"].fillna(df["Age"].median())` -> Fill with median (robust against outliers)
`df.ffill()` / `df.bfill()` -> Forward / backward fill for time-series"""),

            (5, '5. Renaming Columns', """Use `df.rename()` with a dictionary mapping `{old_name: new_name}`:

df.rename(columns={"emp_id": "ID", "emp_name": "Employee_Name", "sal": "Salary"}, inplace=True)

You can rename one or multiple columns cleanly without affecting the remaining columns."""),

            (6, '6. Dropping Columns & Rows', """Use `df.drop()` to remove unwanted columns or rows:

# Drop a column (axis=1 or columns=[...])
df.drop("Temp_Col", axis=1, inplace=True)
# OR:
df.drop(columns=["Temp_Col"], inplace=True)

# Drop a row by index label (axis=0)
df.drop(1, axis=0, inplace=True)"""),

            (7, '7. Data Aggregation, Grouping & Merging', """5.1 Split-Apply-Combine with groupby()
1. Split data into groups based on a key column.
2. Apply an aggregation (`sum`, `mean`, `count`, `min`, `max`).
3. Combine results into a summary table.

data = {
    "Department": ["CS", "IT", "CS", "IT", "CS"],
    "Marks": [85, 90, 78, 88, 92]
}
df = pd.DataFrame(data)
print(df.groupby("Department")["Marks"].mean())
print(df.groupby("Department")["Marks"].agg(["count", "mean", "max", "min"]))

• `.transform('mean')` broadcasts the group mean back to every original row.
• `pd.pivot_table(df, values='Revenue', index='Region', columns='Category', aggfunc='sum', fill_value=0)` creates a 2D summary table.
• `pd.merge(df1, df2, on='Dept_ID', how='inner'|'left'|'right'|'outer')` performs SQL-style joins."""),
        ]

        for t_order, title, content in notes_data:
            Notes.objects.create(
                topic=topics[t_order],
                title=title,
                note_type='text',
                content_text=content,
                allow_download=True,
                is_published=True,
                order=1,
            )

        # =========================================================================
        # 2. UNIT 4 — 50 THEORY QUESTIONS
        # =========================================================================
        theory_items = [
            # 1. Core Data Structures -> Topic 1
            (1, "easy", "definition", "What is Pandas, and why is it widely used in Data Science?", "Pandas is an open-source Python library built on top of NumPy, designed for fast and flexible data manipulation and analysis. It is widely used because it provides intuitive, tabular data structures (Series and DataFrame) that make loading, cleaning, filtering, and summarizing structured data effortless."),
            (1, "easy", "difference_between", "How is Pandas different from NumPy?", "NumPy is optimized for homogeneous numerical arrays and mathematical computations. Pandas is built for heterogeneous, labeled tabular data (like Excel spreadsheets or SQL tables) where different columns can have different data types (strings, numbers, dates) and missing values."),
            (1, "easy", "definition", "What is a Pandas Series?", "A Pandas Series is a one-dimensional (1D) labeled array capable of holding any data type (integers, strings, floats, Python objects). It consists of two main components: the data values and an associated array of labels called the 'index'."),
            (1, "easy", "definition", "What is a Pandas DataFrame?", "A Pandas DataFrame is a two-dimensional (2D), size-mutable, tabular data structure with labeled axes (rows and columns). You can think of it as an in-memory Excel spreadsheet or a dictionary of Series objects sharing the same index."),
            (1, "easy", "short_answer", "How do you import Pandas in Python?", "By universal convention, Pandas is imported using the alias 'pd': 'import pandas as pd'. This keeps code concise and readable."),
            (1, "easy", "short_answer", "What is the purpose of df.head() and df.tail()?", "df.head(n) returns the first 'n' rows of a DataFrame (default is 5), allowing you to quickly preview the top of your dataset. df.tail(n) returns the last 'n' rows (default is 5), useful for checking the end of a dataset."),
            (1, "medium", "difference_between", "Explain the difference between df.info() and df.describe().", "df.info() provides a concise structural summary of the DataFrame, including the index type, column names, non-null counts, data types (dtypes), and memory usage. df.describe() generates descriptive statistical summaries (count, mean, std, min, 25%, 50%, 75%, max) for numerical columns by default."),
            (1, "medium", "explain_concept", "What is the 'index' in a Pandas Series or DataFrame, and why is it important?", "The index is a label assigned to each row (by default, integers 0, 1, 2, ...). It acts like a primary key or address, enabling fast data lookup, automatic data alignment during arithmetic operations, and meaningful slicing using custom labels (like dates or IDs)."),
            (1, "medium", "short_answer", "How can you create a DataFrame from a Python dictionary?", "You pass a dictionary to pd.DataFrame(data), where the dictionary keys become the column names and the corresponding lists (of equal length) become the column values."),
            (1, "medium", "difference_between", "What is the difference between .loc[] and .iloc[] in Pandas?", ".loc[] is label-based indexing, meaning you select rows and columns by their actual names/labels (e.g., df.loc[0, 'Name']), and the stop label in a slice is inclusive. .iloc[] is integer position-based indexing, meaning you select by 0-based integer positions (e.g., df.iloc[0, 1]), and the stop index is exclusive."),
            (1, "hard", "explain_concept", "Explain how Pandas handles data alignment when performing arithmetic between two Series or DataFrames.", "Pandas automatically aligns data by matching index labels (and column names for DataFrames) before performing arithmetic. If a label exists in one object but not the other, Pandas does not raise an error; instead, it produces NaN (Not a Number) for the mismatched labels in the result."),
            (1, "hard", "explain_concept", "What is 'Copy-on-Write' (CoW) / SettingWithCopyWarning in Pandas, and how do you avoid it?", "SettingWithCopyWarning occurs when you try to modify a DataFrame slice that might be a view rather than a copy, making it unclear whether the original DataFrame will be updated. You avoid it by using explicit .loc[row_indexer, col_indexer] = value for assignments, or by calling .copy() when creating a subset DataFrame."),
            # 2. Reading & Writing CSV -> Topic 2
            (2, "easy", "short_answer", "Which Pandas function is used to read data from a CSV file?", "The pd.read_csv('filename.csv') function is used to load data from a Comma-Separated Values (CSV) file directly into a Pandas DataFrame."),
            (2, "easy", "short_answer", "Which method is used to export a DataFrame to a CSV file?", "The df.to_csv('filename.csv') method writes the contents of a DataFrame to a CSV file on disk."),
            (2, "easy", "explain_concept", "Why do we commonly pass index=False when calling df.to_csv()?", "By default, to_csv() writes the DataFrame's row index as the first column in the CSV file. Passing index=False prevents this extra unnamed index column from being saved."),
            (2, "medium", "short_answer", "How can you read a CSV file that uses a semicolon (;) or tab (\\t) instead of a comma as a separator?", "You use the 'sep' (or 'delimiter') parameter in pd.read_csv(), such as pd.read_csv('file.csv', sep=';') for semicolons or sep='\\t' for tab-separated files."),
            (2, "medium", "short_answer", "How do you read only the first 100 rows or only specific columns from a large CSV file?", "Use the 'nrows' parameter to limit rows (e.g., pd.read_csv('data.csv', nrows=100)) and the 'usecols' parameter to load only specific columns (e.g., usecols=['Name', 'Marks']), which saves memory and speeds up loading."),
            (2, "medium", "explain_concept", "What happens if a CSV file has no header row?", "If you don't specify anything, Pandas treats the first row of data as column names. To prevent this, pass header=None, and optionally provide custom column names using the 'names' parameter: pd.read_csv('file.csv', header=None, names=['Col1', 'Col2'])."),
            (2, "medium", "short_answer", "How can you specify custom missing value markers (like 'NA', '?', or '-') while reading a CSV?", "Use the 'na_values' parameter in pd.read_csv(), e.g., pd.read_csv('data.csv', na_values=['?', 'N/A', '-']). Pandas will automatically convert those strings into standard NaN values."),
            (2, "hard", "explain_concept", "How do you process a massive CSV file (e.g., 10 GB) in Pandas without running out of RAM?", "You use the 'chunksize' parameter in pd.read_csv('big_file.csv', chunksize=50000). This returns an iterator that yields DataFrame chunks of 50,000 rows at a time, allowing you to process, filter, or aggregate each chunk sequentially in memory."),
            # 3. Data Cleaning -> Topics 3, 4, 5, 6
            (4, "easy", "definition", "What does NaN stand for in Pandas?", "NaN stands for 'Not a Number'. It is the standard floating-point marker used by Pandas (and NumPy) to represent missing, undefined, or null values in a dataset."),
            (4, "easy", "short_answer", "How do you check for missing values in a DataFrame?", "You use df.isnull() (or df.isna()), which returns a Boolean DataFrame of True/False values. Calling df.isnull().sum() gives the exact count of missing values in each column."),
            (4, "easy", "short_answer", "What does df.dropna() do?", "df.dropna() removes rows (by default, axis=0) that contain at least one missing (NaN) value. If you pass axis=1, it removes columns that contain any missing values."),
            (4, "easy", "short_answer", "What does df.fillna() do?", "df.fillna(value) replaces all missing (NaN) values in a DataFrame or Series with a specified value, such as 0, 'Unknown', or a calculated statistic like the column's mean."),
            (4, "medium", "difference_between", "When should you use dropna() vs fillna()?", "Use dropna() when the dataset is large and only a tiny fraction of rows have missing values, or when a row is missing critical target information. Use fillna() when dropping rows would lose too much valuable data, and you can reasonably estimate the missing values (e.g., using mean, median, or mode)."),
            (3, "medium", "explain_concept", "What is the purpose of the inplace=True parameter in Pandas?", "By default, most Pandas cleaning methods (like dropna(), fillna(), rename(), drop()) return a new modified DataFrame and leave the original unchanged. Passing inplace=True modifies the original DataFrame directly without needing to reassign it."),
            (5, "medium", "short_answer", "How do you rename specific columns in a DataFrame?", "You use df.rename(columns={'old_name': 'new_name'}, inplace=True). Passing a dictionary lets you rename one or multiple columns cleanly without affecting the rest."),
            (6, "medium", "difference_between", "How do you drop a column vs drop a row using df.drop()?", "To drop a column, specify axis=1 (e.g., df.drop('Age', axis=1)) or use columns=['Age']. To drop a row by its index label, specify axis=0 (default), e.g., df.drop(0, axis=0)."),
            (3, "medium", "short_answer", "How do you detect and remove duplicate rows in Pandas?", "Use df.duplicated() to find duplicate rows (returns True for duplicates) and df.drop_duplicates() to remove them, keeping the first occurrence by default."),
            (4, "medium", "explain_concept", "How do you fill missing values in a numerical column with its median, and why is median often preferred over mean?", "You use df['Col'].fillna(df['Col'].median(), inplace=True). Median is often preferred over mean when the data is skewed or contains extreme outliers, because outliers can distort the mean."),
            (4, "medium", "explain_concept", "What do method='ffill' and method='bfill' (or df.ffill() / df.bfill()) do in missing value handling?", "ffill (forward fill) propagates the last valid observation forward to fill the next NaN. bfill (backward fill) uses the next valid observation to fill the preceding NaN. Both are especially useful in time-series data."),
            (3, "medium", "short_answer", "How do you change the data type of a column in Pandas (e.g., from string to integer)?", "You use the .astype() method, such as df['Age'] = df['Age'].astype(int), or pd.to_numeric(df['Age'], errors='coerce') to safely convert strings and turn invalid values into NaN."),
            (4, "hard", "explain_concept", "Explain the 'how' and 'thresh' parameters in df.dropna().", "In df.dropna(), how='any' (default) drops a row/column if ANY value is NaN, while how='all' drops it only if ALL values are NaN. The 'thresh=k' parameter requires at least 'k' non-NA values to keep the row/column."),
            (3, "hard", "difference_between", "What is the difference between df.replace() and df.fillna()?", "df.fillna() specifically targets only missing values (NaN/None). df.replace(to_replace, value) is more general—it can replace any specified value (like -999, 'N/A', or 'typo') with another value across the DataFrame."),
            # 4. Aggregation & Grouping -> Topic 7
            (7, "easy", "definition", "What is the purpose of the groupby() method in Pandas?", "groupby() is used to group rows that share the same value in one or more columns (e.g., grouping sales by 'Region' or students by 'Department') so you can calculate summary statistics for each group."),
            (7, "easy", "explain_concept", "Explain the 'Split-Apply-Combine' strategy used by groupby().", "Split-Apply-Combine means: (1) Split the data into separate groups based on a key, (2) Apply an aggregation function (like sum, mean, or count) to each group independently, and (3) Combine the results into a new summary DataFrame or Series."),
            (7, "easy", "short_answer", "Name five common aggregation functions used with groupby().", "Five common aggregation functions are: .sum() (total), .mean() (average), .count() (number of non-null items), .min() (minimum), and .max() (maximum)."),
            (7, "medium", "short_answer", "How do you apply multiple aggregation functions at once in Pandas?", "You use the .agg() method and pass a list of function names, e.g., df.groupby('Department')['Marks'].agg(['count', 'mean', 'max', 'min'])."),
            (7, "medium", "short_answer", "Can you group by multiple columns? Give an example.", "Yes, by passing a list of column names to groupby(), such as df.groupby(['Department', 'Gender'])['Marks'].mean(). This creates a hierarchical (MultiIndex) result showing the average marks for each Department-Gender combination."),
            (7, "medium", "difference_between", "What is the difference between .count() and .size() in a groupby object?", ".count() counts only the non-null (non-NaN) values in each column for every group. .size() returns the total number of rows in each group, including rows with NaN values."),
            (7, "medium", "explain_concept", "What does as_index=False do in df.groupby('Col', as_index=False)?", "By default, groupby() turns the grouping column(s) into the index of the resulting DataFrame. Passing as_index=False keeps the grouping column(s) as regular columns, which is often cleaner for further analysis or exporting."),
            (7, "medium", "difference_between", "What is the difference between df.value_counts() and groupby().count()?", "s.value_counts() is a quick Series method that counts the frequency of each unique value in a single column and sorts them in descending order. groupby().count() is more general and computes non-null counts across all columns for each group."),
            (7, "hard", "difference_between", "Explain the difference between .agg(), .transform(), and .filter() on a groupby object.", ".agg() reduces each group to a single summary value (fewer rows than input). .transform() returns a Series/DataFrame with the exact same shape as the original data (e.g., broadcasting group mean back to every row). .filter() keeps or drops entire groups based on a group-level Boolean condition."),
            (7, "hard", "explain_concept", "What is a Pivot Table in Pandas (pd.pivot_table), and how does it relate to groupby()?", "pd.pivot_table() creates a spreadsheet-style summary table by grouping data across two dimensions (index for rows, columns for columns) and aggregating values. It is essentially a multidimensional version of groupby() with built-in support for margins (totals) and missing value filling."),
            # 5. Filtering, Sorting & Combining -> Topics 1 & 7
            (1, "easy", "short_answer", "How do you filter rows in a DataFrame based on a condition?", "You use Boolean indexing: df[df['Marks'] > 80]. Pandas evaluates the condition for each row and returns only the rows where the condition is True."),
            (1, "easy", "short_answer", "How do you sort a DataFrame by a column's values?", "You use df.sort_values(by='ColName', ascending=True). Set ascending=False to sort in descending order (highest to lowest)."),
            (1, "medium", "short_answer", "How do you combine two conditions when filtering a Pandas DataFrame?", "Use '&' for AND and '|' for OR, wrapping each condition in parentheses: df[(df['Age'] > 18) & (df['Marks'] >= 80)]."),
            (7, "medium", "difference_between", "What is the difference between pd.concat() and pd.merge()?", "pd.concat() simply stacks DataFrames together either vertically (row-wise, axis=0) or horizontally (column-wise, axis=1). pd.merge() combines DataFrames based on common key columns, just like SQL JOINs (inner, left, right, outer)."),
            (7, "hard", "explain_concept", "Explain the four join types in pd.merge(): inner, left, right, and outer.", "'inner' keeps only rows with matching keys in both DataFrames; 'left' keeps all rows from the left DataFrame and matching ones from the right (filling non-matches with NaN); 'right' keeps all rows from the right; 'outer' keeps all rows from both DataFrames."),
            (7, "hard", "explain_concept", "What does the .apply() method do in Pandas, and when should you use it?", "df.apply(func) applies a custom Python function along an axis of a DataFrame (or to each element of a Series). It is used when you need custom row-wise or column-wise logic that cannot be expressed with built-in vectorized Pandas/NumPy functions."),
        ]

        marks_by_diff = {'easy': 5, 'medium': 8, 'hard': 10}
        for t_order, diff, q_type, q_text, ideal_ans in theory_items:
            q = Question.objects.create(
                unit=unit4,
                topic=topics[t_order],
                question_type=q_type,
                question_text=q_text,
                difficulty=diff,
                max_marks=marks_by_diff[diff],
                explanation=ideal_ans,
                is_published=True,
            )
            IdealAnswer.objects.create(question=q, ideal_text=ideal_ans, show_model_answer=True)
            for kw in _extract_keywords(ideal_ans):
                QuestionKeyword.objects.create(question=q, keyword=kw)
            for c in _extract_concepts(ideal_ans):
                QuestionConcept.objects.create(question=q, concept_text=c)

        # =========================================================================
        # 3. UNIT 4 — 30 DESCRIPTIVE CODING QUESTIONS WITH TEST CASES
        # =========================================================================
        coding_data = [
            # 1. Series & DataFrame Creation (1-6)
            (1, "Q1. Create a Pandas Series with Custom Index", "easy", 15,
             "Create a Pandas Series from `[100, 200, 300, 400]` with index labels `['A', 'B', 'C', 'D']`. Print the value at index `'C'`.\n\nExpected Output:\n300",
             "import pandas as pd\n# Create Series s and print s['C']\n",
             [("", "300", False)]),

            (1, "Q2. Series from a Dictionary", "easy", 15,
             "Convert `{'Math': 88, 'Science': 92, 'English': 85}` into a Pandas Series and print its `dtype` and `size` on separate lines.\n\nExpected Output:\nint64\n3",
             "import pandas as pd\nd = {'Math': 88, 'Science': 92, 'English': 85}\n# Convert to Series and print dtype and size\n",
             [("", "int64\n3", False)]),

            (1, "Q3. Create a Student DataFrame", "easy", 15,
             "Create a DataFrame from `{'Name': ['Aarav', 'Priya', 'Rohan', 'Neha'], 'Age': [20, 21, 19, 22], 'City': ['Jaipur', 'Pune', 'Delhi', 'Mumbai']}` and print its `shape`.\n\nExpected Output:\n(4, 3)",
             "import pandas as pd\n# Create df and print df.shape\n",
             [("", "(4, 3)", False)]),

            (1, "Q4. DataFrame Inspection (head, tail, columns)", "easy", 15,
             "Given `df = pd.DataFrame({'Name': ['Aarav', 'Priya', 'Rohan', 'Neha'], 'Age': [20, 21, 19, 22]})`, print the first 2 names as a list (`df.head(2)['Name'].tolist()`) and the column names as a list (`list(df.columns)`).\n\nExpected Output:\n['Aarav', 'Priya']\n['Name', 'Age']",
             "import pandas as pd\ndf = pd.DataFrame({'Name': ['Aarav', 'Priya', 'Rohan', 'Neha'], 'Age': [20, 21, 19, 22]})\n# Print first 2 names and column names\n",
             [("", "['Aarav', 'Priya']\n['Name', 'Age']", False)]),

            (1, "Q5. DataFrame Summary Statistics", "medium", 20,
             "Create a DataFrame of 5 products with `Price = [10, 20, 30, 40, 50]` and `Quantity = [2, 1, 3, 2, 4]`. Print the mean Price and max Quantity from `df.describe()` or direct methods on separate lines.\n\nExpected Output:\n30.0\n4",
             "import pandas as pd\ndf = pd.DataFrame({'Price': [10, 20, 30, 40, 50], 'Quantity': [2, 1, 3, 2, 4]})\n# Print mean Price and max Quantity\n",
             [("", "30.0\n4", False)]),

            (1, "Q6. Add a Calculated Column (Total_Value)", "medium", 20,
             "Given `df = pd.DataFrame({'Product': ['Pen', 'Book'], 'Price': [10, 50], 'Quantity': [3, 2]})`, add a column `'Total_Value'` equal to `Price * Quantity`, and print `df['Total_Value'].tolist()`.\n\nExpected Output:\n[30, 100]",
             "import pandas as pd\ndf = pd.DataFrame({'Product': ['Pen', 'Book'], 'Price': [10, 50], 'Quantity': [3, 2]})\n# Add Total_Value and print df['Total_Value'].tolist()\n",
             [("", "[30, 100]", False)]),

            # 2. Reading & Writing CSV Files (7-11)
            (2, "Q7. Write & Read a CSV File (employees.csv)", "easy", 15,
             "Create a DataFrame `{'Name': ['Aarav', 'Priya'], 'Role': ['Dev', 'Analyst']}`, save it to `'employees.csv'` with `index=False`, read it back with `pd.read_csv('employees.csv')`, and print `loaded['Name'].tolist()`.\n\nExpected Output:\n['Aarav', 'Priya']",
             "import pandas as pd\ndf = pd.DataFrame({'Name': ['Aarav', 'Priya'], 'Role': ['Dev', 'Analyst']})\n# Save to employees.csv (index=False), read back, and print Name list\n",
             [("", "['Aarav', 'Priya']", False)]),

            (2, "Q8. Export DataFrame to CSV Without Index", "easy", 15,
             "Create a DataFrame of 3 books (`Title`, `Author`, `Price`), export it to `'books.csv'` with `index=False`, and print the number of columns when read back.\n\nExpected Output:\n3",
             "import pandas as pd\ndf = pd.DataFrame({'Title': ['A', 'B', 'C'], 'Author': ['X', 'Y', 'Z'], 'Price': [100, 200, 300]})\n# Save to books.csv without index, read back, print len(loaded.columns)\n",
             [("", "3", False)]),

            (2, "Q9. Read Specific Columns & Rows from CSV", "medium", 20,
             "Given the starter code that creates `'company_data.csv'` with 5 rows and columns `ID, Name, Salary`, use `pd.read_csv('company_data.csv', nrows=2, usecols=['Name', 'Salary'])` and print the loaded shape.\n\nExpected Output:\n(2, 2)",
             "import pandas as pd\npd.DataFrame({'ID': [1,2,3,4,5], 'Name': ['A','B','C','D','E'], 'Salary': [10,20,30,40,50]}).to_csv('company_data.csv', index=False)\n# Read only 2 rows and columns ['Name', 'Salary'], print shape\n",
             [("", "(2, 2)", False)]),

            (2, "Q10. Custom Separator & Missing Value Markers", "medium", 20,
             "Starter code writes a semicolon-separated file `'data.csv'` with `'?'` as a missing marker. Load it using `sep=';'` and `na_values=['?']`, and print the total number of missing values (`df.isnull().sum().sum()`).\n\nExpected Output:\n1",
             "import pandas as pd\nwith open('data.csv', 'w') as f:\n    f.write('Name;Score\\nAarav;90\\nPriya;?\\n')\n# Load with sep=';' and na_values=['?'], print total nulls\n",
             [("", "1", False)]),

            (2, "Q11. Read CSV Without Header", "medium", 20,
             "Starter code creates `'raw_scores.csv'` with NO header row. Read it using `header=None, names=['ID', 'Name', 'Score']` and print `list(df.columns)`.\n\nExpected Output:\n['ID', 'Name', 'Score']",
             "import pandas as pd\nwith open('raw_scores.csv', 'w') as f:\n    f.write('1,Aarav,95\\n2,Priya,88\\n')\n# Read with header=None and custom names, print list(df.columns)\n",
             [("", "['ID', 'Name', 'Score']", False)]),

            # 3. Data Cleaning (12-19)
            (4, "Q12. Detect Missing Values", "easy", 15,
             "Given `df = pd.DataFrame({'A': [1, np.nan, 3], 'B': [np.nan, np.nan, 6]})`, print the missing value count of column `'A'` and column `'B'` on separate lines.\n\nExpected Output:\n1\n2",
             "import pandas as pd\nimport numpy as np\ndf = pd.DataFrame({'A': [1, np.nan, 3], 'B': [np.nan, np.nan, 6]})\n# Print missing counts for A and B\n",
             [("", "1\n2", False)]),

            (4, "Q13. Drop Rows with Missing Values", "easy", 15,
             "Given `df = pd.DataFrame({'A': [1, np.nan, 3], 'B': [4, 5, 6]})`, drop rows containing any `NaN` using `dropna()` and print the resulting row count (`len(cleaned)`).\n\nExpected Output:\n2",
             "import pandas as pd\nimport numpy as np\ndf = pd.DataFrame({'A': [1, np.nan, 3], 'B': [4, 5, 6]})\n# Drop rows with NaN and print len\n",
             [("", "2", False)]),

            (4, "Q14. Fill Missing Values with Constants", "easy", 15,
             "Given `df = pd.DataFrame({'Score': [80.0, np.nan], 'City': ['Delhi', np.nan]})`, fill missing `'Score'` with `0` and missing `'City'` with `'Unknown'`. Print `df['Score'].tolist()` and `df['City'].tolist()`.\n\nExpected Output:\n[80.0, 0.0]\n['Delhi', 'Unknown']",
             "import pandas as pd\nimport numpy as np\ndf = pd.DataFrame({'Score': [80.0, np.nan], 'City': ['Delhi', np.nan]})\n# Fill missing values and print lists\n",
             [("", "[80.0, 0.0]\n['Delhi', 'Unknown']", False)]),

            (4, "Q15. Fill Missing Ages with Median", "medium", 20,
             "Given `df = pd.DataFrame({'Age': [20.0, np.nan, 30.0, 40.0]})`, fill the missing value in `'Age'` with the median of `'Age'`, and print `df['Age'].tolist()`.\n\nExpected Output:\n[20.0, 30.0, 30.0, 40.0]",
             "import pandas as pd\nimport numpy as np\ndf = pd.DataFrame({'Age': [20.0, np.nan, 30.0, 40.0]})\n# Fill NaN with median and print list\n",
             [("", "[20.0, 30.0, 30.0, 40.0]", False)]),

            (5, "Q16. Rename Columns", "easy", 15,
             "Given `df = pd.DataFrame({'emp_id': [1], 'emp_name': ['Aarav'], 'sal': [50000]})`, rename columns to `['ID', 'Employee_Name', 'Salary']` using `.rename()` and print `list(df.columns)`.\n\nExpected Output:\n['ID', 'Employee_Name', 'Salary']",
             "import pandas as pd\ndf = pd.DataFrame({'emp_id': [1], 'emp_name': ['Aarav'], 'sal': [50000]})\n# Rename columns and print list(df.columns)\n",
             [("", "['ID', 'Employee_Name', 'Salary']", False)]),

            (6, "Q17. Drop Column and Row", "medium", 20,
             "Given `df = pd.DataFrame({'Name': ['A', 'B', 'C'], 'Age': [20, 21, 22], 'Temp_Col': [1, 2, 3]})`, drop `'Temp_Col'` (`axis=1`) and drop row index `1` (`axis=0`). Print `df.shape`.\n\nExpected Output:\n(2, 2)",
             "import pandas as pd\ndf = pd.DataFrame({'Name': ['A', 'B', 'C'], 'Age': [20, 21, 22], 'Temp_Col': [1, 2, 3]})\n# Drop Temp_Col and row 1, print df.shape\n",
             [("", "(2, 2)", False)]),

            (3, "Q18. Remove Duplicate Rows", "medium", 20,
             "Given `df = pd.DataFrame({'A': [1, 1, 2, 2], 'B': [10, 10, 20, 20]})`, print the number of duplicate rows (`df.duplicated().sum()`) and the row count after `drop_duplicates()`.\n\nExpected Output:\n2\n2",
             "import pandas as pd\ndf = pd.DataFrame({'A': [1, 1, 2, 2], 'B': [10, 10, 20, 20]})\n# Print duplicate count and len(df.drop_duplicates())\n",
             [("", "2\n2", False)]),

            (3, "Q19. Safe Numeric Type Conversion (to_numeric)", "medium", 20,
             "Given `df = pd.DataFrame({'Price': ['100', '250', 'invalid', '400']})`, convert `'Price'` using `pd.to_numeric(..., errors='coerce')` so `'invalid'` becomes `NaN`, and print the count of `NaN` values.\n\nExpected Output:\n1",
             "import pandas as pd\ndf = pd.DataFrame({'Price': ['100', '250', 'invalid', '400']})\n# Convert Price safely and print null count\n",
             [("", "1", False)]),

            # 4. Filtering, Sorting & Selection (20-24)
            (1, "Q20. Single Condition Filtering", "easy", 15,
             "Given `df = pd.DataFrame({'Name': ['Aarav', 'Priya', 'Rohan'], 'Marks': [75, 92, 85]})`, filter students with `Marks > 80` and print their names as a list.\n\nExpected Output:\n['Priya', 'Rohan']",
             "import pandas as pd\ndf = pd.DataFrame({'Name': ['Aarav', 'Priya', 'Rohan'], 'Marks': [75, 92, 85]})\n# Print names with Marks > 80\n",
             [("", "['Priya', 'Rohan']", False)]),

            (1, "Q21. Multiple Condition Filtering", "medium", 20,
             "Given `df = pd.DataFrame({'Name': ['A', 'B', 'C'], 'Dept': ['IT', 'HR', 'IT'], 'Salary': [60000, 70000, 45000]})`, filter employees in `'IT'` with `Salary > 50000` and print their names as a list.\n\nExpected Output:\n['A']",
             "import pandas as pd\ndf = pd.DataFrame({'Name': ['A', 'B', 'C'], 'Dept': ['IT', 'HR', 'IT'], 'Salary': [60000, 70000, 45000]})\n# Filter Dept == 'IT' and Salary > 50000\n",
             [("", "['A']", False)]),

            (1, "Q22. Label (.loc) vs Position (.iloc) Indexing", "medium", 20,
             "Given `df = pd.DataFrame({'Name': ['A', 'B', 'C', 'D'], 'Marks': [70, 80, 90, 95]})`, print `df.loc[1:2, 'Name'].tolist()` and `df.iloc[0:2, 1].tolist()` on separate lines.\n\nExpected Output:\n['B', 'C']\n[70, 80]",
             "import pandas as pd\ndf = pd.DataFrame({'Name': ['A', 'B', 'C', 'D'], 'Marks': [70, 80, 90, 95]})\n# Use .loc and .iloc and print lists\n",
             [("", "['B', 'C']\n[70, 80]", False)]),

            (1, "Q23. Sort DataFrame Descending (Top 3)", "easy", 15,
             "Given `df = pd.DataFrame({'Item': ['A', 'B', 'C', 'D'], 'Price': [200, 500, 100, 400]})`, sort by `'Price'` descending and print the top 3 item names as a list.\n\nExpected Output:\n['B', 'D', 'A']",
             "import pandas as pd\ndf = pd.DataFrame({'Item': ['A', 'B', 'C', 'D'], 'Price': [200, 500, 100, 400]})\n# Sort descending and print top 3 Item names\n",
             [("", "['B', 'D', 'A']", False)]),

            (1, "Q24. Frequency Count (value_counts)", "medium", 20,
             "Given `df = pd.DataFrame({'City': ['Delhi', 'Pune', 'Delhi', 'Jaipur', 'Delhi']})`, use `.value_counts()` and print `df['City'].value_counts()['Delhi']`.\n\nExpected Output:\n3",
             "import pandas as pd\ndf = pd.DataFrame({'City': ['Delhi', 'Pune', 'Delhi', 'Jaipur', 'Delhi']})\n# Print frequency of Delhi using value_counts()\n",
             [("", "3", False)]),

            # 5. Aggregation & Grouping (25-27)
            (7, "Q25. Basic GroupBy Total Sales", "medium", 20,
             "Given `df = pd.DataFrame({'Region': ['North', 'South', 'North'], 'Sales': [100, 200, 150]})`, use `groupby('Region')['Sales'].sum()` and print the result as a dictionary (`to_dict()`).\n\nExpected Output:\n{'North': 250, 'South': 200}",
             "import pandas as pd\ndf = pd.DataFrame({'Region': ['North', 'South', 'North'], 'Sales': [100, 200, 150]})\n# Group by Region, sum Sales, print .to_dict()\n",
             [("", "{'North': 250, 'South': 200}", False)]),

            (7, "Q26. Multiple Aggregations with .agg()", "medium", 25,
             "Given `df = pd.DataFrame({'Dept': ['CS', 'CS', 'IT'], 'Marks': [80, 90, 85]})`, group by `'Dept'` and compute `['count', 'mean', 'max', 'min']` on `'Marks'`. Print the `'CS'` row's `max` and `min` on separate lines.\n\nExpected Output:\n90\n80",
             "import pandas as pd\ndf = pd.DataFrame({'Dept': ['CS', 'CS', 'IT'], 'Marks': [80, 90, 85]})\n# Group by Dept using .agg(['count', 'mean', 'max', 'min']) and print CS max & min\n",
             [("", "90\n80", False)]),

            (7, "Q27. Multi-Column GroupBy", "medium", 25,
             "Given `df = pd.DataFrame({'Dept': ['CS', 'CS', 'IT'], 'Gender': ['M', 'F', 'F'], 'Salary': [50000, 60000, 70000]})`, group by `['Dept', 'Gender']` to compute mean salary and print the mean for `('CS', 'F')`.\n\nExpected Output:\n60000.0",
             "import pandas as pd\ndf = pd.DataFrame({'Dept': ['CS', 'CS', 'IT'], 'Gender': ['M', 'F', 'F'], 'Salary': [50000, 60000, 70000]})\n# Group by ['Dept', 'Gender'] and print mean salary for ('CS', 'F')\n",
             [("", "60000.0", False)]),

            # 6. Advanced Pandas Challenges (28-30)
            (7, "Q28. Merge Two DataFrames (Inner vs Left Join)", "hard", 30,
             "Given `employees = pd.DataFrame({'Emp_ID': [1, 2], 'Dept_ID': [10, 99]})` and `departments = pd.DataFrame({'Dept_ID': [10, 20], 'Dept_Name': ['IT', 'HR']})`, perform an `inner` merge and a `left` merge on `'Dept_ID'`. Print `len(inner_df)` and `len(left_df)` on separate lines.\n\nExpected Output:\n1\n2",
             "import pandas as pd\nemployees = pd.DataFrame({'Emp_ID': [1, 2], 'Dept_ID': [10, 99]})\ndepartments = pd.DataFrame({'Dept_ID': [10, 20], 'Dept_Name': ['IT', 'HR']})\n# Perform inner and left merge and print their row counts\n",
             [("", "1\n2", False)]),

            (7, "Q29. Pivot Table Summary", "hard", 30,
             "Given `df = pd.DataFrame({'Region': ['North', 'North', 'South'], 'Category': ['A', 'B', 'A'], 'Revenue': [100, 200, 300]})`, create a Pivot Table with `index='Region'`, `columns='Category'`, `values='Revenue'`, `aggfunc='sum'`, `fill_value=0`. Print the value at `South, B`.\n\nExpected Output:\n0",
             "import pandas as pd\ndf = pd.DataFrame({'Region': ['North', 'North', 'South'], 'Category': ['A', 'B', 'A'], 'Revenue': [100, 200, 300]})\n# Create pivot_table and print pt.loc['South', 'B']\n",
             [("", "0", False)]),

            (7, "Q30. Custom .apply() & Group Transform", "hard", 30,
             "Given `df = pd.DataFrame({'Dept': ['CS', 'CS', 'IT'], 'Salary': [60000, 40000, 80000]})`:\n(a) Add `'Tax'` using `.apply()`: 10% of Salary if `> 50000`, else 5%.\n(b) Add `'Dept_Avg_Salary'` using `groupby('Dept')['Salary'].transform('mean')`.\nPrint `df['Tax'].tolist()` and `df['Dept_Avg_Salary'].tolist()`.\n\nExpected Output:\n[6000.0, 2000.0, 8000.0]\n[50000.0, 50000.0, 80000.0]",
             "import pandas as pd\ndf = pd.DataFrame({'Dept': ['CS', 'CS', 'IT'], 'Salary': [60000, 40000, 80000]})\n# Add Tax and Dept_Avg_Salary, print both as lists\n",
             [("", "[6000.0, 2000.0, 8000.0]\n[50000.0, 50000.0, 80000.0]", False)]),
        ]

        for t_order, title, diff, marks, stmt, starter, cases in coding_data:
            cq = CodingQuestion.objects.create(
                unit=unit4,
                topic=topics[t_order],
                title=title,
                problem_statement=stmt,
                starter_code=starter,
                difficulty=diff,
                max_marks=marks,
            )
            for inp, exp, is_hid in cases:
                TestCase.objects.create(
                    coding_question=cq,
                    input_data=inp,
                    expected_output=exp,
                    is_hidden=is_hid,
                )

        self.stdout.write(self.style.SUCCESS(
            f'Imported Unit 4: {Notes.objects.filter(topic__unit=unit4).count()} notes, '
            f'{Question.objects.filter(unit=unit4).count()} questions, '
            f'{CodingQuestion.objects.filter(unit=unit4).count()} coding challenges!'
        ))
