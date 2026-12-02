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
    help = 'Import Unit 5 Notes, 50 Theory Questions, and 30 Descriptive Matplotlib/Seaborn Coding Questions.'

    @transaction.atomic
    def handle(self, *args, **options):
        unit5 = Unit.objects.get(number=5)
        topics = {t.order: t for t in Topic.objects.filter(unit=unit5).order_by('order')}

        Notes.objects.filter(topic__unit=unit5).delete()
        Question.objects.filter(unit=unit5).exclude(question_type='mcq').delete()
        CodingQuestion.objects.filter(unit=unit5).delete()

        # =========================================================================
        # 1. UNIT 5 NOTES (Mapped to Topics 1..8)
        # =========================================================================
        notes_data = [
            (1, '1. Intro to Visualization & Line Plots', """1.1 Introduction to Matplotlib & Seaborn
Data Visualization turns numbers and tables into charts and graphs so trends, patterns, and outliers are spotted in seconds.
• Matplotlib (`import matplotlib.pyplot as plt`): Python's foundational 2D plotting library with fine-grained control.
• Seaborn (`import seaborn as sns`): High-level statistical visualization library built on Matplotlib with modern themes and tight Pandas integration.

1.2 Line Plots
Best for showing continuous data or trends over time (daily temperature, monthly sales).

days = [1, 2, 3, 4, 5]
sales = [100, 150, 130, 180, 220]
plt.plot(days, sales, marker='o', color='blue', linestyle='--')
plt.title("Daily Sales Trend")
plt.xlabel("Day")
plt.ylabel("Sales (in INR)")
plt.show()"""),

            (2, '2. Bar Plots (Vertical, Horizontal & Grouped)', """Bar plots use rectangular bars to compare quantities across distinct categories.

subjects = ["Math", "Science", "English", "CS"]
marks = [88, 92, 75, 95]

# Vertical Bar Chart
plt.bar(subjects, marks, color='teal')
plt.title("Marks by Subject")
plt.xlabel("Subjects")
plt.ylabel("Marks")
plt.show()

# Horizontal Bar Chart (great for long category labels)
plt.barh(subjects, marks, color='teal')"""),

            (3, '3. Pie Charts', """Pie charts show parts of a whole (percentages summing to 100%) for a small number of categories (2–6).

expenses = [40, 25, 20, 15]
categories = ["Rent", "Food", "Travel", "Savings"]
plt.pie(expenses, labels=categories, autopct='%1.1f%%', explode=(0.1, 0, 0, 0), startangle=90)
plt.title("Monthly Budget")
plt.show()"""),

            (4, '4. Histograms & KDE', """Histograms show the frequency distribution of a single continuous numerical variable by grouping values into contiguous intervals called `bins`.

scores = [45, 55, 60, 62, 70, 75, 78, 82, 85, 90, 95]
plt.hist(scores, bins=5, color='purple', edgecolor='black')
plt.title("Score Distribution")
plt.xlabel("Score Range")
plt.ylabel("Number of Students")
plt.show()

• Bar Chart vs Histogram: Bar charts compare discrete categories (gaps between bars). Histograms show continuous numerical ranges (bars touch each other).
• Seaborn KDE: `sns.histplot(data, kde=True)` overlays a smooth Kernel Density Estimate curve."""),

            (5, '5. Boxplots & Outliers', """A Boxplot (Box-and-Whisker Plot) summarizes data distribution using a 5-number summary:
1. Minimum
2. First Quartile (Q1, 25%)
3. Median (Q2, 50%)
4. Third Quartile (Q3, 75%)
5. Maximum

• IQR (Interquartile Range) = Q3 - Q1.
• Points beyond 1.5 × IQR from Q1 or Q3 are plotted individually as outliers.

data = [12, 15, 18, 20, 22, 25, 28, 30, 65]  # 65 is an outlier
sns.boxplot(y=data, color='skyblue')
plt.title("Data Distribution & Outliers")
plt.show()"""),

            (6, '6. Scatter Plots', """Scatter plots display two numerical variables as dots to reveal correlation (positive, negative, or zero), clusters, and outliers.

hours = [1, 2, 3, 4, 5, 6]
marks = [40, 50, 65, 70, 85, 95]
sns.scatterplot(x=hours, y=marks, color='red')
plt.title("Hours Studied vs Marks")
plt.xlabel("Hours")
plt.ylabel("Marks")
plt.show()

• `hue='Gender'` adds a 3rd categorical dimension using color."""),

            (7, '7. Heatmaps', """A Heatmap is a 2D color-coded grid commonly used to visualize correlation matrices (`df.corr()`).

import pandas as pd
df = pd.DataFrame({"Math": [90, 80, 70], "Physics": [88, 78, 68], "Sports": [40, 50, 80]})
corr = df.corr()
sns.heatmap(corr, annot=True, cmap="coolwarm")
plt.title("Subject Correlation Heatmap")
plt.show()"""),

            (8, '8. Plot Customization, Subplots & Saving', """8.1 Titles, Labels, Legends & Gridlines
plt.figure(figsize=(8, 4))
plt.plot(x, y1, label="2025 Sales", color="blue", marker="o")
plt.plot(x, y2, label="2026 Sales", color="green", marker="s")
plt.title("Yearly Sales Comparison", fontsize=14)
plt.xlabel("Quarter")
plt.ylabel("Revenue (Lakhs)")
plt.legend()
plt.grid(True)
plt.xticks(rotation=45)

8.2 Subplots & Saving
fig, axes = plt.subplots(1, 2, figsize=(10, 4))
fig.suptitle("Dashboard")
plt.tight_layout()
plt.savefig("chart.png", dpi=300, bbox_inches="tight")  # Call BEFORE plt.show()"""),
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
        # 2. UNIT 5 — 50 THEORY QUESTIONS
        # =========================================================================
        theory_items = [
            # 1. Intro -> Topic 1 & 8
            (1, "easy", "definition", "What is Data Visualization, and why is it important in Data Science?", "Data Visualization is the graphical representation of data using charts, plots, and graphs. It is important because human brains process visual information much faster than raw tables of numbers, allowing analysts to quickly identify trends, patterns, correlations, and outliers."),
            (1, "easy", "definition", "What is Matplotlib?", "Matplotlib is Python's foundational 2D plotting library. It provides low-level, fine-grained control over every element of a figure (lines, axes, ticks, labels, and colors) and serves as the base upon which many higher-level libraries like Seaborn and Pandas plotting are built."),
            (1, "easy", "definition", "What is Seaborn, and how does it relate to Matplotlib?", "Seaborn is a high-level statistical data visualization library built on top of Matplotlib. It integrates tightly with Pandas DataFrames and provides attractive default themes, color palettes, and concise functions for complex statistical plots (like boxplots, violin plots, and heatmaps)."),
            (1, "easy", "short_answer", "How are Matplotlib's pyplot and Seaborn conventionally imported in Python?", "By universal convention, Matplotlib's pyplot interface is imported as 'import matplotlib.pyplot as plt', and Seaborn is imported as 'import seaborn as sns'."),
            (8, "easy", "short_answer", "What is the purpose of plt.show()?", "plt.show() renders and displays all open figures on the screen. In standard Python scripts, charts will not appear in a window unless plt.show() is called at the end of the plotting commands."),
            (8, "medium", "difference_between", "What is the difference between Matplotlib's Pyplot (state-based) interface and the Object-Oriented (OO) interface?", "The Pyplot interface (e.g., plt.plot(), plt.title()) automatically manages the current figure and axes behind the scenes, making it quick for simple plots. The Object-Oriented interface (e.g., fig, ax = plt.subplots(); ax.plot(); ax.set_title()) explicitly creates Figure and Axes objects, offering much better control for complex multi-plot layouts."),
            (8, "medium", "difference_between", "In Matplotlib, what is the difference between a Figure and an Axes?", "A Figure is the overall window or canvas that holds everything (including one or more plots, titles, and legends). An Axes is the actual individual plot area (with an x-axis and y-axis) where data is drawn. A single Figure can contain multiple Axes (subplots)."),
            (8, "hard", "explain_concept", "When would you choose Matplotlib over Seaborn, and vice versa?", "Choose Seaborn when you want quick, publication-ready statistical visualizations (distributions, categorical comparisons, correlation heatmaps) directly from Pandas DataFrames with minimal code. Choose Matplotlib when you need deep, custom control over every visual detail, non-standard layouts, or specialized annotations."),
            # 2. Line, Bar, Pie, Histogram -> Topics 1, 2, 3, 4
            (1, "easy", "explain_concept", "When should you use a Line Plot?", "A Line Plot is best used to visualize continuous data or trends over time (e.g., daily stock prices, monthly temperature changes, or yearly revenue growth), where connecting data points shows progression."),
            (2, "easy", "definition", "What is a Bar Plot, and when is it used?", "A Bar Plot uses rectangular bars to represent categorical data, where the length or height of each bar is proportional to the value it represents. It is used to compare quantities across distinct categories (e.g., sales by region or marks by subject)."),
            (2, "easy", "short_answer", "How do you create a horizontal bar chart in Matplotlib?", "You use plt.barh(categories, values) instead of plt.bar(). Horizontal bar charts are especially useful when category names are long and would overlap on the x-axis."),
            (3, "easy", "definition", "What is a Pie Chart, and what kind of data is it best suited for?", "A Pie Chart is a circular statistical graphic divided into slices to illustrate numerical proportions. It is best suited for showing parts of a whole (percentages summing to 100%) when there are only a few categories (typically 2 to 6)."),
            (3, "easy", "short_answer", "What does the autopct parameter do in plt.pie()?", "autopct formats and displays the percentage value inside each slice of the pie chart—for example, autopct='%1.1f%%' displays percentages rounded to one decimal place."),
            (4, "easy", "definition", "What is a Histogram?", "A Histogram is a graphical representation of the frequency distribution of a single continuous numerical variable. It groups data into contiguous intervals called 'bins' and displays the count (or density) of observations falling into each bin."),
            (4, "medium", "difference_between", "What is the key difference between a Bar Chart and a Histogram?", "A Bar Chart compares discrete categories and has gaps between the bars, meaning the order of bars can often be rearranged. A Histogram represents continuous numerical ranges (bins) where the bars touch each other, and the order of bins cannot be changed."),
            (4, "medium", "explain_concept", "What are 'bins' in a Histogram, and how does changing the number of bins affect the plot?", "Bins are the consecutive, non-overlapping intervals into which the data range is divided. Too few bins can oversmooth the data and hide important patterns; too many bins can create a noisy, spiky plot that obscures the overall distribution."),
            (3, "medium", "short_answer", "What does the 'explode' parameter do in plt.pie()?", "The 'explode' parameter takes a tuple/list of fractions (e.g., explode=(0.1, 0, 0, 0)) to offset or pull specific slices outward from the center of the pie chart for emphasis."),
            (2, "medium", "difference_between", "What is a Stacked Bar Chart vs a Grouped Bar Chart?", "A Grouped Bar Chart places bars for sub-categories side-by-side for easy direct comparison. A Stacked Bar Chart places sub-category bars on top of one another, showing both the total value and the part-to-whole breakdown within each category."),
            (4, "medium", "definition", "What is KDE (Kernel Density Estimate) in Seaborn's sns.histplot(..., kde=True)?", "KDE is a smooth, continuous curve overlaid on a histogram that estimates the probability density function of the variable, making it easier to see the overall shape (e.g., normal, skewed, or bimodal) of the distribution."),
            (3, "hard", "explain_concept", "Why are Pie Charts often discouraged by data visualization experts for comparing many categories?", "Human eyes are poor at accurately judging angles and areas compared to lengths. When there are many categories or slices with similar values, a Bar Chart is much easier to read and compare accurately than a Pie Chart."),
            # 3. Scatter, Boxplot, Heatmap -> Topics 5, 6, 7
            (6, "easy", "definition", "What is a Scatter Plot, and what does it show?", "A Scatter Plot uses Cartesian coordinates (dots) to display values for two numerical variables. It reveals the relationship or correlation (positive, negative, or none) between the two variables, as well as clusters and outliers."),
            (5, "easy", "definition", "What is a Boxplot (Box-and-Whisker Plot)?", "A Boxplot is a standardized way of displaying the distribution of numerical data based on a five-number summary: Minimum, First Quartile (Q1), Median (Q2), Third Quartile (Q3), and Maximum."),
            (5, "easy", "explain_concept", "How does a Boxplot represent outliers?", "In a Boxplot, points that fall outside the whiskers (typically beyond 1.5 times the Interquartile Range from Q1 or Q3) are plotted individually as distinct dots or diamonds, making outliers immediately visible."),
            (7, "easy", "definition", "What is a Heatmap?", "A Heatmap is a 2D data visualization technique that represents the magnitude of individual values within a matrix using a color-coded grid. Darker or warmer colors typically represent higher values, while lighter or cooler colors represent lower values."),
            (5, "medium", "definition", "What is the Interquartile Range (IQR) in a Boxplot?", "The IQR is the distance between the Third Quartile (Q3, 75th percentile) and the First Quartile (Q1, 25th percentile): IQR = Q3 - Q1. It represents the middle 50% of the data and is shown as the height/width of the box."),
            (6, "medium", "short_answer", "What is the purpose of the 'hue' parameter in Seaborn plots (e.g., sns.scatterplot)?", "The 'hue' parameter maps a categorical (or numerical) variable to different colors, allowing you to add a third dimension of information to a 2D plot (e.g., coloring Height vs Weight points by Gender)."),
            (7, "medium", "explain_concept", "Why are Heatmaps commonly used with df.corr()?", "df.corr() computes the pairwise correlation matrix between all numerical columns (values from -1 to +1). Visualizing this matrix with a Heatmap (sns.heatmap(df.corr(), annot=True)) lets you instantly spot strong positive or negative relationships."),
            (7, "medium", "short_answer", "What do annot=True and cmap do in sns.heatmap()?", "annot=True writes the exact numerical value inside each cell of the heatmap. 'cmap' specifies the color palette (colormap), such as 'coolwarm', 'viridis', or 'Blues', used to map values to colors."),
            (5, "medium", "difference_between", "What is a Violin Plot (sns.violinplot), and how does it improve on a Boxplot?", "A Violin Plot combines a Boxplot with a Kernel Density Estimate (KDE) on each side. While a Boxplot only shows summary statistics, a Violin Plot also reveals the full probability density/shape of the data (such as bimodal peaks)."),
            (6, "medium", "definition", "What is a Pairplot (sns.pairplot) in Seaborn?", "sns.pairplot() creates a grid of Axes showing pairwise scatter plots for every combination of numerical columns in a DataFrame, along with histograms/KDEs on the diagonal for each individual variable."),
            (6, "hard", "explain_concept", "Explain the difference between positive correlation, negative correlation, and zero correlation in a Scatter Plot.", "Positive correlation means as X increases, Y also increases (dots slope upward). Negative correlation means as X increases, Y decreases (dots slope downward). Zero correlation means there is no discernible linear pattern between X and Y."),
            (6, "hard", "explain_concept", "When using a Scatter Plot with large datasets (e.g., 100,000 points), what is 'overplotting' and how can you fix it?", "Overplotting occurs when so many points overlap that they form a solid blob, hiding the true density. You can fix it by reducing point transparency (alpha=0.1), reducing marker size (s=5), using a 2D histogram/hexbin plot, or sampling the data."),
            # 4. Customization -> Topic 8
            (8, "easy", "short_answer", "How do you add a title and axis labels to a Matplotlib plot?", "You use plt.title('Your Title') for the main title, plt.xlabel('X Label') for the horizontal axis, and plt.ylabel('Y Label') for the vertical axis."),
            (8, "easy", "explain_concept", "What is a Legend, and how do you display it in Matplotlib?", "A Legend is a key that explains what different colors, markers, or line styles represent. To display it, pass label='Name' inside your plot function (e.g., plt.plot(x, y, label='Sales')) and then call plt.legend()."),
            (8, "easy", "short_answer", "How do you add gridlines to a plot?", "You call plt.grid(True) to display background gridlines, which makes it easier to read exact values from the axes."),
            (8, "easy", "short_answer", "How do you change the size of a figure in Matplotlib?", "You call plt.figure(figsize=(width, height)) before plotting, where width and height are specified in inches (e.g., plt.figure(figsize=(10, 5)))."),
            (8, "medium", "short_answer", "How do you customize line color, line style, and markers in plt.plot()?", "You use keyword arguments: color='red' (or hex codes like '#FF5733'), linestyle='--' (dashed) or ':' (dotted), and marker='o' (circle) or 's' (square). Shorthand format strings like 'ro--' also work."),
            (8, "medium", "short_answer", "What do plt.xlim() and plt.ylim() do?", "plt.xlim(min, max) and plt.ylim(min, max) manually set the visible range of values on the x-axis and y-axis, useful for zooming into a specific region or ensuring consistent scales across multiple charts."),
            (8, "medium", "explain_concept", "How do you save a Matplotlib or Seaborn plot to an image file?", "You use plt.savefig('filename.png', dpi=300, bbox_inches='tight') BEFORE calling plt.show(). Calling savefig() after plt.show() often saves a blank image because plt.show() clears the figure."),
            (8, "medium", "short_answer", "What is the purpose of sns.set_style() and sns.set_palette() in Seaborn?", "sns.set_style() controls the overall aesthetic theme of plots (e.g., 'whitegrid', 'darkgrid', 'ticks'). sns.set_palette() sets the default color scheme (e.g., 'pastel', 'deep', 'muted') for all subsequent plots."),
            (8, "medium", "short_answer", "How do you rotate x-axis tick labels when they overlap?", "You use plt.xticks(rotation=45) (or rotation=90) to tilt the labels at an angle so long category names do not collide."),
            (8, "hard", "difference_between", "What is the difference between plt.text() and plt.annotate()?", "plt.text(x, y, 'str') simply places text at a specific (x, y) coordinate. plt.annotate('str', xy=(x, y), xytext=(x2, y2), arrowprops=...) places text at one location while drawing an arrow pointing to a specific data point of interest."),
            # 5. Subplots & Advanced -> Topic 8 & 2
            (8, "easy", "definition", "What are Subplots in Matplotlib?", "Subplots allow you to display multiple individual plots (Axes) arranged in a grid (rows and columns) inside a single Figure window, making it easy to compare related charts side-by-side."),
            (8, "medium", "explain_concept", "Explain the syntax of plt.subplots(nrows, ncols).", "fig, axes = plt.subplots(2, 2) creates a Figure containing a 2x2 grid of 4 Axes objects. You can then plot on each individual subplot using array indexing, such as axes[0, 0].plot(...) and axes[1, 1].bar(...)."),
            (8, "medium", "short_answer", "Why is plt.tight_layout() used?", "plt.tight_layout() automatically adjusts the spacing between subplots, titles, and axis labels so that text and plots do not overlap or get cut off at the edges."),
            (8, "medium", "short_answer", "How do you add a single overall title to a figure that contains multiple subplots?", "You use fig.suptitle('Overall Dashboard Title', fontsize=16) instead of plt.title(), because plt.title() only sets the title for the currently active individual subplot."),
            (2, "medium", "difference_between", "What does sns.countplot() do, and how is it different from sns.barplot()?", "sns.countplot(x='col', data=df) automatically counts the number of occurrences (frequency) of each category in a single column. sns.barplot(x='cat', y='num', data=df) computes an aggregate (by default, the mean) of a numerical column for each category."),
            (8, "hard", "explain_concept", "What is a Dual-Axis plot (twinx), and when should it be used?", "A Dual-Axis plot is created using ax2 = ax1.twinx(), which shares the same x-axis but adds a second independent y-axis on the right side. It is used to plot two variables with completely different units or scales on the same chart (e.g., Revenue in Lakhs vs Profit Margin in %)."),
            (8, "hard", "difference_between", "What is the difference between Figure-level functions (e.g., sns.relplot, sns.catplot) and Axes-level functions (e.g., sns.scatterplot, sns.boxplot) in Seaborn?", "Axes-level functions draw onto a single Matplotlib Axes object and can be placed inside custom plt.subplots() grids. Figure-level functions manage their own entire Figure (using FacetGrid) and cannot be placed inside an existing subplot, but they easily support multi-panel faceting via 'col' and 'row' parameters."),
            (8, "hard", "explain_concept", "What is DPI in plt.savefig(..., dpi=300), and why does it matter?", "DPI stands for 'Dots Per Inch'. It controls the resolution of rasterized output images (like PNG or JPG). A higher DPI (such as 300) produces crisp, print-quality graphics suitable for reports and publications, whereas the default (100 DPI) is meant for quick screen viewing."),
        ]

        marks_by_diff = {'easy': 5, 'medium': 8, 'hard': 10}
        for t_order, diff, q_type, q_text, ideal_ans in theory_items:
            q = Question.objects.create(
                unit=unit5,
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
        # 3. UNIT 5 — 30 DESCRIPTIVE CODING QUESTIONS WITH VERIFICATION TESTS
        # =========================================================================
        coding_data = [
            # 1. Line & Bar Plots (1-6)
            (1, "Q1. Simple Line Plot (Temperature Trend)", "easy", 15,
             "Plot a line graph for `days = [1, 2, 3, 4, 5]` and `temp = [28, 30, 32, 29, 31]`.\n"
             "Set the title to `'Daily Temperature'`, xlabel to `'Day'`, and ylabel to `'Temp'`. Print `ax.get_title()` and `len(ax.lines)` on separate lines.\n\nExpected Output:\nDaily Temperature\n1",
             "import matplotlib.pyplot as plt\ndays = [1, 2, 3, 4, 5]\ntemp = [28, 30, 32, 29, 31]\nfig, ax = plt.subplots()\n# Plot line, set title/labels, then print ax.get_title() and len(ax.lines)\n",
             [("", "Daily Temperature\n1", False)]),

            (1, "Q2. Styled Line Plot (Color, Dashed, Marker)", "easy", 15,
             "Using `days = [1, 2, 3, 4, 5]` and `temp = [28, 30, 32, 29, 31]`, plot a line with `color='green'`, `linestyle='--'`, and `marker='o'`. Print `line.get_color()`, `line.get_linestyle()`, and `line.get_marker()`.\n\nExpected Output:\ngreen\n--\no",
             "import matplotlib.pyplot as plt\ndays = [1, 2, 3, 4, 5]\ntemp = [28, 30, 32, 29, 31]\nline, = plt.plot(days, temp, color='green', linestyle='--', marker='o')\n# Print color, linestyle, marker\n",
             [("", "green\n--\no", False)]),

            (1, "Q3. Multiple Lines with Legend", "medium", 20,
             "Plot two lines on `ax` for `months = ['Jan', 'Feb', 'Mar', 'Apr']`: `s2025 = [10, 15, 13, 18]` (label `'2025'`) and `s2026 = [12, 18, 16, 22]` (label `'2026'`). Call `ax.legend()` and print `len(ax.lines)` and `len(ax.get_legend().get_texts())`.\n\nExpected Output:\n2\n2",
             "import matplotlib.pyplot as plt\nmonths = ['Jan', 'Feb', 'Mar', 'Apr']\ns2025 = [10, 15, 13, 18]\ns2026 = [12, 18, 16, 22]\nfig, ax = plt.subplots()\n# Plot both lines with labels, call ax.legend(), print counts\n",
             [("", "2\n2", False)]),

            (2, "Q4. Vertical Bar Chart", "easy", 15,
             "Create a vertical bar chart on `ax` for `subjects = ['Math', 'Science', 'English', 'CS']` and `marks = [88, 92, 75, 95]`. Print `len(ax.patches)`.\n\nExpected Output:\n4",
             "import matplotlib.pyplot as plt\nsubjects = ['Math', 'Science', 'English', 'CS']\nmarks = [88, 92, 75, 95]\nfig, ax = plt.subplots()\n# Create bar chart and print len(ax.patches)\n",
             [("", "4", False)]),

            (2, "Q5. Horizontal Bar Chart", "easy", 15,
             "Create a horizontal bar chart using `ax.barh(subjects, marks, color='teal')` for `subjects = ['Math', 'Science', 'English', 'CS']` and `marks = [88, 92, 75, 95]`. Print `len(ax.patches)` and `int(ax.patches[0].get_width())`.\n\nExpected Output:\n4\n88",
             "import matplotlib.pyplot as plt\nsubjects = ['Math', 'Science', 'English', 'CS']\nmarks = [88, 92, 75, 95]\nfig, ax = plt.subplots()\n# Create barh chart and print count and first bar width\n",
             [("", "4\n88", False)]),

            (2, "Q6. Grouped Bar Chart", "medium", 25,
             "Create a grouped bar chart comparing `boys = [80, 85, 90]` and `girls = [88, 82, 94]` across `x = np.arange(3)` with `width = 0.35`. Print total number of bars (`len(ax.patches)`).\n\nExpected Output:\n6",
             "import matplotlib.pyplot as plt\nimport numpy as np\nx = np.arange(3)\nboys = [80, 85, 90]\ngirls = [88, 82, 94]\nfig, ax = plt.subplots()\n# Plot grouped bars at x - 0.175 and x + 0.175, print len(ax.patches)\n",
             [("", "6", False)]),

            # 2. Pie Charts & Histograms (7-11)
            (3, "Q7. Basic Pie Chart", "easy", 15,
             "Create a pie chart on `ax` for `expenses = [40, 25, 20, 15]` and `labels = ['Rent', 'Food', 'Travel', 'Savings']`. Print the number of pie wedges (`len(ax.patches)`).\n\nExpected Output:\n4",
             "import matplotlib.pyplot as plt\nexpenses = [40, 25, 20, 15]\nlabels = ['Rent', 'Food', 'Travel', 'Savings']\nfig, ax = plt.subplots()\n# Create pie chart and print len(ax.patches)\n",
             [("", "4", False)]),

            (3, "Q8. Pie Chart with Percentages & Explode", "medium", 20,
             "Create a pie chart for `expenses = [40, 25, 20, 15]` with `labels = ['Rent', 'Food', 'Travel', 'Savings']`, `autopct='%1.1f%%'`, and `explode=(0.1, 0, 0, 0)`. Print `len(wedges)` and `autotexts[0].get_text()`.\n\nExpected Output:\n4\n40.0%",
             "import matplotlib.pyplot as plt\nexpenses = [40, 25, 20, 15]\nlabels = ['Rent', 'Food', 'Travel', 'Savings']\nfig, ax = plt.subplots()\nwedges, texts, autotexts = ax.pie(expenses, labels=labels, autopct='%1.1f%%', explode=(0.1, 0, 0, 0))\nprint(len(wedges))\nprint(autotexts[0].get_text())\n",
             [("", "4\n40.0%", False)]),

            (4, "Q9. Basic Histogram (5 Bins)", "easy", 15,
             "Plot a histogram on `ax` for `scores = [45, 55, 60, 62, 70, 75, 78, 82, 85, 90, 95]` with `bins=5`, `color='purple'`, `edgecolor='black'`. Print `len(ax.patches)`.\n\nExpected Output:\n5",
             "import matplotlib.pyplot as plt\nscores = [45, 55, 60, 62, 70, 75, 78, 82, 85, 90, 95]\nfig, ax = plt.subplots()\n# Plot histogram and print len(ax.patches)\n",
             [("", "5", False)]),

            (4, "Q10. Seaborn Histplot with KDE", "medium", 20,
             "Using `np.random.seed(42)` and `data = np.random.randn(100)`, plot `sns.histplot(data, kde=True, ax=ax)`. Print `len(ax.lines)` (the KDE curve) to verify the curve was drawn.\n\nExpected Output:\n1",
             "import numpy as np\nimport seaborn as sns\nimport matplotlib.pyplot as plt\nnp.random.seed(42)\ndata = np.random.randn(100)\nfig, ax = plt.subplots()\n# Plot sns.histplot with kde=True and print len(ax.lines)\n",
             [("", "1", False)]),

            (4, "Q11. Overlapping Histograms (alpha=0.5)", "medium", 20,
             "Plot two overlapping histograms on `ax` with `bins=4` and `alpha=0.5` for `a = [10, 20, 30, 40, 50]` and `b = [15, 25, 35, 45, 55]`. Print `len(ax.patches)`.\n\nExpected Output:\n8",
             "import matplotlib.pyplot as plt\na = [10, 20, 30, 40, 50]\nb = [15, 25, 35, 45, 55]\nfig, ax = plt.subplots()\n# Plot two histograms with bins=4, alpha=0.5 and print len(ax.patches)\n",
             [("", "8", False)]),

            # 3. Scatter Plots & Boxplots (12-16)
            (6, "Q12. Basic Scatter Plot", "easy", 15,
             "Create a scatter plot on `ax` for `hours = [1, 2, 3, 4, 5, 6]` and `marks = [40, 50, 65, 70, 85, 95]`. Print `len(ax.collections)`.\n\nExpected Output:\n1",
             "import matplotlib.pyplot as plt\nhours = [1, 2, 3, 4, 5, 6]\nmarks = [40, 50, 65, 70, 85, 95]\nfig, ax = plt.subplots()\n# Plot scatter and print len(ax.collections)\n",
             [("", "1", False)]),

            (6, "Q13. Seaborn Scatter Plot with Hue", "medium", 20,
             "Given `df = pd.DataFrame({'Height': [160, 170, 165, 180], 'Weight': [55, 70, 60, 80], 'Gender': ['F', 'M', 'F', 'M']})`, create `sns.scatterplot(data=df, x='Height', y='Weight', hue='Gender', ax=ax)`. Print `len(ax.get_legend().get_texts())`.\n\nExpected Output:\n2",
             "import pandas as pd\nimport seaborn as sns\nimport matplotlib.pyplot as plt\ndf = pd.DataFrame({'Height': [160, 170, 165, 180], 'Weight': [55, 70, 60, 80], 'Gender': ['F', 'M', 'F', 'M']})\nfig, ax = plt.subplots()\n# Plot sns.scatterplot with hue='Gender' and print legend item count\n",
             [("", "2", False)]),

            (6, "Q14. Bubble Scatter Plot (Varying Sizes)", "medium", 20,
             "Create a scatter plot on `ax` with `x = [1, 2, 3]`, `y = [10, 20, 30]`, and `s = [100, 300, 500]`. Print `ax.collections[0].get_sizes().tolist()`.\n\nExpected Output:\n[100, 300, 500]",
             "import matplotlib.pyplot as plt\nx = [1, 2, 3]\ny = [10, 20, 30]\nfig, ax = plt.subplots()\n# Plot scatter with s=[100, 300, 500] and print sizes\n",
             [("", "[100, 300, 500]", False)]),

            (5, "Q15. Basic Boxplot with Outlier", "easy", 15,
             "Given `data = [12, 15, 18, 20, 22, 25, 28, 30, 65]`, create `sns.boxplot(y=data, ax=ax)`. Print `bool(ax.patches or ax.artists)` to confirm the box was drawn.\n\nExpected Output:\nTrue",
             "import seaborn as sns\nimport matplotlib.pyplot as plt\ndata = [12, 15, 18, 20, 22, 25, 28, 30, 65]\nfig, ax = plt.subplots()\n# Draw sns.boxplot and print bool(ax.patches or ax.artists)\n",
             [("", "True", False)]),

            (5, "Q16. Grouped Boxplot by Department", "medium", 20,
             "Given `df = pd.DataFrame({'Department': ['CS', 'CS', 'IT', 'IT', 'ECE', 'ECE'], 'Salary': [60, 70, 55, 65, 50, 58]})`, create `sns.boxplot(x='Department', y='Salary', data=df, ax=ax)`. Print `[t.get_text() for t in ax.get_xticklabels()]`.\n\nExpected Output:\n['CS', 'IT', 'ECE']",
             "import pandas as pd\nimport seaborn as sns\nimport matplotlib.pyplot as plt\ndf = pd.DataFrame({'Department': ['CS', 'CS', 'IT', 'IT', 'ECE', 'ECE'], 'Salary': [60, 70, 55, 65, 50, 58]})\nfig, ax = plt.subplots()\n# Draw grouped boxplot and print x tick labels\n",
             [("", "['CS', 'IT', 'ECE']", False)]),

            # 4. Heatmaps & Seaborn Styling (17-21)
            (7, "Q17. Correlation Matrix Heatmap", "medium", 20,
             "Given `df = pd.DataFrame({'A': [1, 2, 3], 'B': [2, 4, 6], 'C': [3, 1, 2]})`, compute `corr = df.corr()` and plot `sns.heatmap(corr, ax=ax)`. Print `corr.shape`.\n\nExpected Output:\n(3, 3)",
             "import pandas as pd\nimport seaborn as sns\nimport matplotlib.pyplot as plt\ndf = pd.DataFrame({'A': [1, 2, 3], 'B': [2, 4, 6], 'C': [3, 1, 2]})\nfig, ax = plt.subplots()\n# Compute corr, plot sns.heatmap, print corr.shape\n",
             [("", "(3, 3)", False)]),

            (7, "Q18. Annotated Heatmap (annot=True, cmap='coolwarm')", "medium", 20,
             "Using `df = pd.DataFrame({'A': [1, 2, 3], 'B': [2, 4, 6]})`, plot `sns.heatmap(df.corr(), annot=True, cmap='coolwarm', ax=ax)`. Print `len(ax.texts)` (4 annotated cells).\n\nExpected Output:\n4",
             "import pandas as pd\nimport seaborn as sns\nimport matplotlib.pyplot as plt\ndf = pd.DataFrame({'A': [1, 2, 3], 'B': [2, 4, 6]})\nfig, ax = plt.subplots()\n# Plot annotated heatmap and print len(ax.texts)\n",
             [("", "4", False)]),

            (2, "Q19. Seaborn Barplot (Average Bill by Day)", "easy", 15,
             "Using the sample DataFrame `tips = pd.DataFrame({'day': ['Thur', 'Thur', 'Fri', 'Sun'], 'total_bill': [16.0, 20.0, 15.0, 25.0]})`, plot `sns.barplot(x='day', y='total_bill', data=tips, ax=ax)`. Print `len(ax.patches)`.\n\nExpected Output:\n3",
             "import pandas as pd\nimport seaborn as sns\nimport matplotlib.pyplot as plt\ntips = pd.DataFrame({'day': ['Thur', 'Thur', 'Fri', 'Sun'], 'total_bill': [16.0, 20.0, 15.0, 25.0]})\nfig, ax = plt.subplots()\n# Plot sns.barplot and print len(ax.patches)\n",
             [("", "3", False)]),

            (8, "Q20. Seaborn Theme (whitegrid) & Countplot", "medium", 20,
             "Call `sns.set_style('whitegrid')` and plot `sns.countplot(x='day', data=tips, palette='pastel', hue='day', legend=False, ax=ax)` using `tips = pd.DataFrame({'day': ['Fri', 'Sun', 'Sun', 'Sat']})`. Print `len(ax.patches)`.\n\nExpected Output:\n3",
             "import pandas as pd\nimport seaborn as sns\nimport matplotlib.pyplot as plt\nsns.set_style('whitegrid')\ntips = pd.DataFrame({'day': ['Fri', 'Sun', 'Sun', 'Sat']})\nfig, ax = plt.subplots()\n# Plot countplot and print len(ax.patches)\n",
             [("", "3", False)]),

            (5, "Q21. Violin Plot", "medium", 20,
             "Using `tips = pd.DataFrame({'day': ['Fri', 'Fri', 'Sun', 'Sun'], 'total_bill': [12.0, 18.0, 22.0, 28.0]})`, create `sns.violinplot(x='day', y='total_bill', data=tips, ax=ax)`. Print `len(ax.collections) >= 2`.\n\nExpected Output:\nTrue",
             "import pandas as pd\nimport seaborn as sns\nimport matplotlib.pyplot as plt\ntips = pd.DataFrame({'day': ['Fri', 'Fri', 'Sun', 'Sun'], 'total_bill': [12.0, 18.0, 22.0, 28.0]})\nfig, ax = plt.subplots()\n# Plot sns.violinplot and print len(ax.collections) >= 2\n",
             [("", "True", False)]),

            # 5. Customization & Subplots (22-27)
            (8, "Q22. Figure Size (10x5) & Gridlines", "easy", 15,
             "Create `fig = plt.figure(figsize=(10, 5))`, plot `[1, 2, 3]` vs `[10, 20, 30]`, enable `plt.grid(True)`, and print `tuple(fig.get_size_inches())`.\n\nExpected Output:\n(10.0, 5.0)",
             "import matplotlib.pyplot as plt\n# Create figure (10, 5), plot, enable grid, print size\n",
             [("", "(10.0, 5.0)", False)]),

            (8, "Q23. Custom Axis Limits (xlim & ylim)", "medium", 20,
             "Create `fig, ax = plt.subplots()`, plot `[1, 2, 3]` vs `[10, 20, 30]`, set `ax.set_xlim(0, 10)` and `ax.set_ylim(0, 100)`. Print `ax.get_xlim()` and `ax.get_ylim()`.\n\nExpected Output:\n(0.0, 10.0)\n(0.0, 100.0)",
             "import matplotlib.pyplot as plt\nfig, ax = plt.subplots()\nax.plot([1, 2, 3], [10, 20, 30])\n# Set xlim(0, 10) and ylim(0, 100), print both\n",
             [("", "(0.0, 10.0)\n(0.0, 100.0)", False)]),

            (8, "Q24. Adding Text Annotation on Peak", "medium", 20,
             "Plot `x = [1, 2, 3]` and `y = [20, 50, 30]` on `ax`, and call `ax.annotate('Peak', xy=(2, 50), xytext=(2.2, 52))`. Print `len(ax.texts)` and `ax.texts[0].get_text()`.\n\nExpected Output:\n1\nPeak",
             "import matplotlib.pyplot as plt\nfig, ax = plt.subplots()\nax.plot([1, 2, 3], [20, 50, 30])\n# Annotate Peak and print count & text\n",
             [("", "1\nPeak", False)]),

            (8, "Q25. Side-by-Side Subplots (1x2)", "medium", 20,
             "Use `fig, axes = plt.subplots(1, 2, figsize=(10, 4))` to draw a line plot on `axes[0]` and a bar chart on `axes[1]`. Print `len(fig.axes)`.\n\nExpected Output:\n2",
             "import matplotlib.pyplot as plt\nfig, axes = plt.subplots(1, 2, figsize=(10, 4))\n# Plot line on axes[0], bar on axes[1], print len(fig.axes)\n",
             [("", "2", False)]),

            (8, "Q26. 2x2 Grid of Subplots with tight_layout()", "medium", 25,
             "Create `fig, axes = plt.subplots(2, 2)`, plot a line, bar, scatter, and histogram on the 4 axes, call `plt.tight_layout()`, and print `len(fig.axes)`.\n\nExpected Output:\n4",
             "import matplotlib.pyplot as plt\nfig, axes = plt.subplots(2, 2)\n# Draw 4 plots, call plt.tight_layout(), print len(fig.axes)\n",
             [("", "4", False)]),

            (8, "Q27. Save High-Resolution Chart (dpi=300)", "easy", 15,
             "Create a bar chart and save it to `'my_chart.png'` with `dpi=300` using `plt.savefig()`. Print `os.path.exists('my_chart.png')`.\n\nExpected Output:\nTrue",
             "import os\nimport matplotlib.pyplot as plt\nplt.bar(['A', 'B'], [10, 20])\n# Save to my_chart.png with dpi=300 and print os.path.exists('my_chart.png')\n",
             [("", "True", False)]),

            # 6. Advanced Visualization Challenges (28-30)
            (6, "Q28. Seaborn Pairplot for Multivariate Analysis", "hard", 30,
             "Using `df = pd.DataFrame({'sepal_len': [5.1, 4.9, 6.2, 6.5], 'sepal_wid': [3.5, 3.0, 2.9, 3.0], 'species': ['setosa', 'setosa', 'versicolor', 'versicolor']})`, create `g = sns.pairplot(df, hue='species')`. Print `g.axes.shape`.\n\nExpected Output:\n(2, 2)",
             "import pandas as pd\nimport seaborn as sns\ndf = pd.DataFrame({'sepal_len': [5.1, 4.9, 6.2, 6.5], 'sepal_wid': [3.5, 3.0, 2.9, 3.0], 'species': ['setosa', 'setosa', 'versicolor', 'versicolor']})\n# Create pairplot and print g.axes.shape\n",
             [("", "(2, 2)", False)]),

            (8, "Q29. Dual-Axis Plot (twinx)", "hard", 30,
             "Create `fig, ax1 = plt.subplots()`, plot a bar chart of `revenue = [10, 15, 20]` on `ax1`, create `ax2 = ax1.twinx()`, and plot a red line of `margin = [12, 18, 16]` on `ax2`. Print `len(fig.axes)`.\n\nExpected Output:\n2",
             "import matplotlib.pyplot as plt\nmonths = ['Jan', 'Feb', 'Mar']\nrevenue = [10, 15, 20]\nmargin = [12, 18, 16]\nfig, ax1 = plt.subplots()\n# Bar on ax1, twinx to ax2, red line on ax2, print len(fig.axes)\n",
             [("", "2", False)]),

            (8, "Q30. 2x2 Analytical Dashboard with suptitle", "hard", 35,
             "Using `tips = pd.DataFrame({'total_bill': [16, 20, 15, 25], 'tip': [2.5, 3.0, 2.0, 4.0], 'day': ['Thur', 'Fri', 'Sat', 'Sun'], 'smoker': ['No', 'Yes', 'No', 'Yes']})`, create a 2x2 dashboard (`fig, axes = plt.subplots(2, 2)`), set `fig.suptitle('Tips Dashboard')`, plot: (1) scatter on `axes[0,0]`, (2) boxplot on `axes[0,1]`, (3) histplot on `axes[1,0]`, (4) heatmap of `tips[['total_bill', 'tip']].corr()` on `axes[1,1]`. Print `len(fig.axes) >= 4`.\n\nExpected Output:\nTrue",
             "import pandas as pd\nimport seaborn as sns\nimport matplotlib.pyplot as plt\ntips = pd.DataFrame({'total_bill': [16, 20, 15, 25], 'tip': [2.5, 3.0, 2.0, 4.0], 'day': ['Thur', 'Fri', 'Sat', 'Sun'], 'smoker': ['No', 'Yes', 'No', 'Yes']})\nfig, axes = plt.subplots(2, 2)\n# Build 2x2 dashboard, set suptitle, print len(fig.axes) >= 4\n",
             [("", "True", False)]),
        ]

        for t_order, title, diff, marks, stmt, starter, cases in coding_data:
            cq = CodingQuestion.objects.create(
                unit=unit5,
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
            f'Imported Unit 5: {Notes.objects.filter(topic__unit=unit5).count()} notes, '
            f'{Question.objects.filter(unit=unit5).count()} questions, '
            f'{CodingQuestion.objects.filter(unit=unit5).count()} coding challenges!'
        ))
