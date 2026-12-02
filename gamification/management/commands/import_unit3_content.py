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
    tokens = re.findall(r'[A-Za-z0-9_+#=<>!\.\@]+', text.lower())
    seen = []
    for tok in tokens:
        clean = tok.strip('.,:;()[]"\'')
        if len(clean) >= 3 and clean not in STOPWORDS and clean not in seen:
            seen.append(clean)
        if len(seen) >= limit:
            break
    return seen


def _extract_concepts(answer: str) -> list[str]:
    sentences = [s.strip() for s in re.split(r'[.;]+', answer) if len(s.strip()) > 12]
    return sentences[:3] if sentences else [answer[:120]]


class Command(BaseCommand):
    help = 'Import Unit 3 Notes, 50 Theory Questions, and 30 Descriptive NumPy Coding Questions.'

    @transaction.atomic
    def handle(self, *args, **options):
        unit3 = Unit.objects.get(number=3)
        topics = {t.order: t for t in Topic.objects.filter(unit=unit3).order_by('order')}

        Notes.objects.filter(topic__unit=unit3).delete()
        Question.objects.filter(unit=unit3).exclude(question_type='mcq').delete()
        CodingQuestion.objects.filter(unit=unit3).delete()

        # =========================================================================
        # 1. UNIT 3 NOTES (Mapped to Topics 1..5)
        # =========================================================================
        notes_data = [
            (1, '1. NumPy Arrays & Array Operations', """1.1 What is NumPy & Why Use It?
NumPy (Numerical Python) is an open-source library for scientific computing, numerical analysis, and working with large multi-dimensional arrays.
• Python lists store pointers to scattered objects and require type-checking at every step.
• NumPy arrays (`ndarray`) store homogeneous elements (same data type) in contiguous memory, making them up to 50x faster!

import numpy as np
print(np.__version__)

1.2 Creating ndarrays & Attributes
arr1 = np.array([10, 20, 30, 40])          # 1D Array
arr2 = np.array([[1, 2, 3], [4, 5, 6]])    # 2D Array (Matrix)

print(arr2.ndim)   # 2 (dimensions)
print(arr2.shape)  # (2, 3) -> 2 rows, 3 columns
print(arr2.size)   # 6 (total elements)
print(arr2.dtype)  # int64

Quick Creation Helpers:
np.zeros((2, 3))       # 2x3 matrix of 0.0
np.ones((3, 2))        # 3x2 matrix of 1.0
np.arange(1, 10, 2)    # [1, 3, 5, 7, 9]
np.linspace(0, 1, 5)   # [0.0, 0.25, 0.5, 0.75, 1.0]

1.3 Element-wise Operations & Broadcasting
a = np.array([10, 20, 30])
b = np.array([1, 2, 3])
print(a + b)   # [11 22 33]
print(a * b)   # [10 40 90]
print(b ** 2)  # [1 4 9]

Broadcasting: NumPy stretches smaller arrays or scalars automatically without copying memory:
print(a + 5)   # [15 25 35]"""),

            (2, '2. Indexing, Slicing & Boolean Filtering', """2.1 1D Indexing & Slicing
Use `[start : stop : step]` (stop is excluded):
arr = np.array([10, 20, 30, 40, 50])
print(arr[0])      # 10
print(arr[-1])     # 50
print(arr[1:4])    # [20 30 40]

2.2 2D Array Indexing & Slicing
Format: `arr[row_index, column_index]`
mat = np.array([[1, 2, 3], [4, 5, 6], [7, 8, 9]])
print(mat[0, 2])      # 3
print(mat[1, :])      # [4 5 6] (Entire row 1)
print(mat[:, 1])      # [2 5 8] (Entire col 1)
print(mat[0:2, 1:3])  # [[2, 3], [5, 6]]

Important: Slicing a NumPy array returns a **view** (shares memory with original), NOT a copy! Use `.copy()` if you need an independent copy.

2.3 Boolean Indexing (Filtering)
nums = np.array([10, 25, 5, 40, 15])
print(nums[nums > 20])  # [25 40]
Use `&` (AND), `|` (OR), `~` (NOT) with parentheses for multiple conditions."""),

            (3, '3. Array Manipulation', """You can reshape, flatten, transpose, combine, or split NumPy arrays:

arr = np.arange(1, 7)          # [1, 2, 3, 4, 5, 6]

# 1. Reshaping (Total elements must match!)
reshaped = arr.reshape(2, 3)   # 2x3 2D array

# 2. Flattening (2D back to 1D)
flat = reshaped.flatten()      # Always returns a copy (ravel() returns a view)

# 3. Transpose (Swaps rows and columns)
transposed = reshaped.T        # 3x2 array

# 4. Joining Arrays
a = np.array([1, 2, 3])
b = np.array([4, 5, 6])
print(np.concatenate((a, b)))  # [1 2 3 4 5 6]
print(np.vstack((a, b)))       # 2x3 matrix
print(np.hstack((a, b)))       # [1 2 3 4 5 6]

# 5. Splitting Arrays
print(np.split(arr, 3))        # 3 equal sub-arrays"""),

            (4, '4. Mathematical Operations & Linear Algebra', """NumPy provides fast C-level Universal Functions (ufuncs) for element-wise math:

data = np.array([1, 4, 9, 16])
print(np.sqrt(data))    # [1. 2. 3. 4.]
print(np.exp(data))     # e^x
print(np.log(data))     # natural log

Matrix Multiplication vs Element-wise:
• `*` performs element-wise multiplication.
• `@` or `np.dot()` performs linear algebra matrix multiplication.

Linear Algebra (`np.linalg`):
• `np.linalg.det(M)` -> Determinant
• `np.linalg.inv(M)` -> Matrix Inverse
• `np.linalg.eig(M)` -> Eigenvalues & Eigenvectors"""),

            (5, '5. Statistical Operations & Axis Parameter', """NumPy includes built-in statistical reductions:

data = np.array([10, 20, 30, 40, 50])
print(np.sum(data))     # 150
print(np.mean(data))    # 30.0
print(np.median(data))  # 30.0
print(np.std(data))     # 14.14...
print(np.var(data))     # Variance
print(np.min(data))     # 10 (np.argmin() gives index)
print(np.max(data))     # 50 (np.argmax() gives index)

Understanding `axis` in 2D Arrays:
• `axis=0`: Operates DOWN the columns (vertical).
• `axis=1`: Operates ACROSS the rows (horizontal).

mat = np.array([[1, 2, 3], [4, 5, 6]])
print(np.sum(mat, axis=0))  # [5 7 9]
print(np.sum(mat, axis=1))  # [6 15]

NaN-safe stats: `np.nanmean()`, `np.nansum()`, `np.nanstd()`."""),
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
        # 2. UNIT 3 — 50 THEORY QUESTIONS
        # =========================================================================
        theory_items = [
            # 1. Core Concepts -> Topic 1
            (1, "easy", "definition", "What is NumPy, and what does the name stand for?", "NumPy stands for 'Numerical Python'. It is an open-source Python library used for scientific computing, numerical analysis, and working with large multi-dimensional arrays and matrices. It also provides a vast collection of high-level mathematical functions to operate on these arrays efficiently."),
            (1, "easy", "short_answer", "How do you install and import NumPy in a Python environment?", "NumPy can be installed via pip using the command 'pip install numpy'. Once installed, it is imported into a Python script using the standard alias 'np': 'import numpy as np'. Using 'np' is a universal convention that keeps code concise."),
            (1, "easy", "explain_concept", "Why are NumPy arrays faster than standard Python lists?", "NumPy arrays are faster because they are homogeneous (all elements have the same data type) and are stored in contiguous blocks of memory. This allows the CPU to access data sequentially and execute operations in compiled C code under the hood, whereas Python lists store pointers to scattered objects in memory and require type-checking at every step."),
            (1, "easy", "definition", "What is meant by 'homogeneous' data in NumPy?", "Homogeneous means that every element inside a NumPy array must be of the exact same data type (e.g., all 64-bit integers or all 64-bit floats). If you pass mixed types like integers and strings into np.array(), NumPy automatically upcasts them to a common type (such as strings)."),
            (1, "medium", "explain_concept", "What is vectorization in NumPy, and why is it important?", "Vectorization is the process of applying operations to entire arrays at once instead of using explicit Python 'for' loops to process one element at a time. It is important because it delegates looping to optimized, pre-compiled C routines, resulting in dramatically faster execution and cleaner, more readable code."),
            (1, "medium", "difference_between", "How does NumPy's memory consumption compare to Python lists?", "NumPy arrays consume significantly less memory than Python lists. A Python list stores an array of pointers, where each pointer references a separate Python object containing metadata (type, reference count, value). A NumPy array stores only the raw data values in a single contiguous memory buffer with a single header for the entire array."),
            (1, "hard", "descriptive", "Explain the internal memory layout of a NumPy ndarray (data buffer, strides, and dtype).", "Internally, a NumPy ndarray consists of: (1) a pointer to a contiguous 1D block of raw memory (the data buffer), (2) a 'dtype' object describing how to interpret each element's bytes, (3) a 'shape' tuple defining the dimensions, and (4) 'strides'—a tuple of integers indicating how many bytes to step in memory to move to the next element along each axis."),
            # 2. Arrays & Attributes -> Topic 1
            (1, "easy", "definition", "What is an ndarray in NumPy?", "ndarray stands for 'N-dimensional array'. It is the core data structure of NumPy, representing a grid of values of the same type, indexed by a tuple of non-negative integers. It can be 1D (vector), 2D (matrix), or N-dimensional (tensor)."),
            (1, "easy", "difference_between", "What is the difference between a 1D, 2D, and 3D NumPy array?", "A 1D array is like a single row or list of numbers (e.g., [1, 2, 3]). A 2D array is like a table or matrix with rows and columns. A 3D array is like a stack of 2D matrices, often used to represent RGB images or time-series batches."),
            (1, "easy", "explain_concept", "Explain the purpose of the .shape, .ndim, and .size attributes.", ".ndim returns the number of dimensions (axes) of the array. .shape returns a tuple representing the size of the array along each dimension (e.g., (3, 4) for 3 rows and 4 columns). .size returns the total number of elements in the array (the product of the shape dimensions)."),
            (1, "easy", "short_answer", "What do np.zeros() and np.ones() do?", "np.zeros(shape) creates a new array of the specified shape filled entirely with 0.0 (float by default). np.ones(shape) creates an array of the specified shape filled entirely with 1.0. Both are commonly used to initialize placeholder arrays or matrices."),
            (1, "medium", "difference_between", "What is the difference between np.arange() and np.linspace()?", "np.arange(start, stop, step) generates values based on a fixed step size, excluding the 'stop' value (similar to Python's range()). np.linspace(start, stop, num) generates a specified number ('num') of evenly spaced values between 'start' and 'stop', and by default, 'stop' is included."),
            (1, "medium", "explain_concept", "What is the .dtype attribute, and how can you change an array's data type?", "The .dtype attribute describes the data type of the elements stored in the array (e.g., int64, float32, bool). You can convert an existing array to a different data type using the .astype() method, such as arr.astype(float), which returns a new array with the converted type."),
            (1, "medium", "difference_between", "What is the difference between np.eye() and np.identity()?", "Both create a 2D array with 1s on the diagonal and 0s elsewhere. However, np.identity(n) only creates a square n×n identity matrix, whereas np.eye(N, M, k) is more flexible—it can create rectangular N×M matrices and shift the diagonal using the offset parameter 'k'."),
            (1, "medium", "difference_between", "How do np.empty() and np.zeros() differ?", "np.zeros() allocates memory and initializes every element to zero, which takes a small amount of time. np.empty() allocates memory without initializing the entries, so the array contains whatever arbitrary 'garbage' values were already in that memory location. np.empty() is slightly faster when you plan to overwrite all values immediately."),
            (1, "hard", "difference_between", "What is the difference between C-order (row-major) and F-order (column-major) in NumPy?", "In C-order (row-major, NumPy's default), elements of the same row are stored contiguously in memory, so iterating across columns is fastest. In F-order (Fortran-style, column-major), elements of the same column are stored contiguously in memory, making column-wise operations faster."),
            # 3. Operations & Broadcasting -> Topic 1 & 4
            (1, "easy", "explain_concept", "How do arithmetic operators (+, -, *, /) behave on NumPy arrays?", "Arithmetic operators perform element-by-element (element-wise) operations on NumPy arrays. For example, adding two arrays of the same shape adds their corresponding elements together, unlike Python lists where '+' concatenates the lists."),
            (1, "easy", "short_answer", "What happens when you multiply a NumPy array by a scalar (single number)?", "When you multiply an array by a scalar (e.g., arr * 3), NumPy multiplies every single element in the array by that scalar value and returns a new array of the same shape."),
            (1, "medium", "definition", "What is Broadcasting in NumPy?", "Broadcasting is a mechanism that allows NumPy to perform arithmetic operations on arrays of different shapes. NumPy automatically 'stretches' or replicates the smaller array along the mismatched dimension(s) without actually copying data in memory, so that their shapes become compatible."),
            (1, "medium", "short_answer", "State the two rules of Broadcasting compatibility.", "When comparing two array shapes from right to left (trailing dimensions): (1) The dimensions are compatible if they are equal, OR (2) one of the dimensions is 1. If neither condition is met, NumPy raises a ValueError ('operands could not be broadcast together')."),
            (4, "medium", "difference_between", "What is the difference between element-wise multiplication (*) and matrix multiplication (@ or np.dot)?", "The * operator multiplies corresponding elements at the same position (Hadamard product) and requires compatible shapes for broadcasting. The @ operator (or np.dot()) performs true linear algebra matrix multiplication (dot product), where the number of columns in the first matrix must equal the number of rows in the second."),
            (4, "medium", "explain_concept", "How do comparison operators (>, <, ==) work on NumPy arrays?", "Comparison operators work element-wise and return a Boolean array of the same shape containing True or False for each element depending on whether the condition is satisfied."),
            (4, "medium", "definition", "What are Universal Functions (ufuncs) in NumPy?", "Universal functions (ufuncs) are functions that operate element-wise on ndarrays, supporting array broadcasting, type casting, and fast C-level execution. Examples include np.add(), np.sqrt(), np.sin(), and np.exp()."),
            (1, "hard", "descriptive", "Why does adding a (3, 1) array to a (1, 4) array succeed in NumPy, and what is the resulting shape?", "By broadcasting rules, comparing (3, 1) and (1, 4) from right to left: the last dimensions (1 and 4) are compatible because one is 1 (stretched to 4); the first dimensions (3 and 1) are compatible because one is 1 (stretched to 3). The resulting array has shape (3, 4)."),
            # 4. Indexing, Slicing & Boolean Filtering -> Topic 2
            (2, "easy", "explain_concept", "How does basic slicing work in 1D NumPy arrays?", "1D slicing uses the syntax arr[start : stop : step]. It extracts elements starting from 'start' up to (but not including) 'stop', moving by 'step' increments. Negative indices can be used to count from the end."),
            (2, "easy", "short_answer", "How do you access a specific element, row, or column in a 2D NumPy array?", "In a 2D array, you use comma-separated indices: arr[row, col]. To get an entire row, use arr[row, :]. To get an entire column, use arr[:, col]."),
            (2, "medium", "definition", "What is Boolean indexing (or masking) in NumPy?", "Boolean indexing allows you to filter elements of an array using a Boolean condition. For example, arr[arr > 10] creates a Boolean mask (True/False) and returns a 1D array containing only the elements where the condition is True."),
            (2, "medium", "short_answer", "How do you combine multiple conditions in Boolean indexing?", "You use bitwise logical operators: '&' for AND, '|' for OR, and '~' for NOT, with each condition wrapped in parentheses—for example, arr[(arr > 5) & (arr < 20)]. Standard Python keywords ('and', 'or', 'not') raise a ValueError."),
            (2, "medium", "difference_between", "What is the critical difference between slicing a Python list vs slicing a NumPy array?", "Slicing a Python list creates a brand-new copy of the data. Slicing a NumPy array returns a 'view' of the original array—meaning it shares the same memory. Modifying elements in a NumPy slice will also modify the original array!"),
            (2, "medium", "difference_between", "What is the difference between a 'view' and a 'copy' in NumPy?", "A view is a new array object that looks at the same underlying data buffer as the original array; changes to one affect the other. A copy (created using arr.copy()) allocates a completely new memory buffer, so changes to the copy do not affect the original."),
            (2, "medium", "definition", "What is Fancy Indexing in NumPy?", "Fancy indexing means passing a list or array of integer indices to access multiple non-contiguous elements at once, e.g., arr[[0, 2, 4]]. Unlike basic slicing, fancy indexing always returns a copy, not a view."),
            (2, "hard", "explain_concept", "How does np.where() work, and when is it preferred over Boolean indexing?", "np.where(condition, x, y) acts like a vectorized ternary operator: it returns elements from 'x' where 'condition' is True, and from 'y' where it is False, preserving the array shape. It is preferred when you need to conditionally replace values rather than just filtering them out."),
            # 5. Array Manipulation -> Topic 3
            (3, "easy", "explain_concept", "What does the .reshape() method do, and what is its main rule?", ".reshape(new_shape) changes the dimensions of an array without changing its data. The main rule is that the total number of elements before and after reshaping must remain exactly the same (e.g., a 1D array of 12 elements can be reshaped to (3, 4) or (2, 6), but not (3, 5))."),
            (3, "easy", "short_answer", "What does -1 mean when passed to .reshape(), such as arr.reshape(3, -1)?", "Passing -1 as one of the dimensions tells NumPy to automatically calculate that dimension's size based on the total number of elements and the other specified dimension(s)."),
            (3, "easy", "definition", "What is the Transpose of a matrix, and how is it computed in NumPy?", "The transpose swaps the rows and columns of a matrix (an m×n matrix becomes n×m). In NumPy, it is computed using the .T attribute (e.g., mat.T) or np.transpose(mat)."),
            (3, "medium", "difference_between", "What is the difference between .flatten() and .ravel()?", "Both convert a multi-dimensional array into a 1D array. However, .flatten() always returns a new copy of the data, whereas .ravel() returns a view whenever possible (making it faster and more memory-efficient, though modifying it can affect the original array)."),
            (3, "medium", "difference_between", "How do np.vstack() and np.hstack() differ from np.concatenate()?", "np.concatenate((a, b), axis=...) is a general function that joins arrays along an existing axis. np.vstack() (vertical stack) is a convenient shortcut for stacking arrays row-wise (along axis=0), while np.hstack() (horizontal stack) stacks them column-wise (along axis=1)."),
            (3, "medium", "difference_between", "How do np.split() and np.array_split() differ?", "np.split(arr, n) divides an array into 'n' equal parts and raises a ValueError if the array cannot be divided evenly. np.array_split(arr, n) allows unequal splits without raising an error."),
            (3, "medium", "short_answer", "How do you add a new dimension (axis) to an existing 1D array?", "You can use np.newaxis (or None) inside indexing, e.g., arr[:, np.newaxis] converts a 1D array of shape (5,) into a 2D column vector of shape (5, 1), or use np.expand_dims(arr, axis=...)."),
            (3, "hard", "difference_between", "What is the difference between resize() and reshape() in NumPy?", "reshape() returns a new view/array with the specified shape without modifying the original array's data or total size. np.resize() (or arr.resize()) can change the total number of elements—if the new shape is larger, it repeats or pads with zeros; arr.resize() modifies the array in-place."),
            # 6. Mathematical, Statistical & Linear Algebra Operations -> Topics 4 & 5
            (5, "easy", "short_answer", "Name five common statistical functions built into NumPy.", "Five common statistical functions are: np.sum() (total), np.mean() (average), np.median() (middle value), np.std() (standard deviation), and np.var() (variance)."),
            (5, "easy", "difference_between", "What is the difference between np.min()/np.max() and np.argmin()/np.argmax()?", "np.min() and np.max() return the actual minimum and maximum values in the array. np.argmin() and np.argmax() return the index positions (locations) of those minimum and maximum values."),
            (5, "medium", "explain_concept", "Explain the 'axis' parameter (axis=0 vs axis=1) in 2D NumPy reductions.", "In a 2D array, axis=0 collapses the rows—meaning the operation is performed vertically down each column. axis=1 collapses the columns—meaning the operation is performed horizontally across each row."),
            (5, "medium", "difference_between", "What is the difference between np.mean() and np.median()?", "np.mean() calculates the arithmetic average (sum of all elements divided by count), which is sensitive to extreme outliers. np.median() finds the middle value when the data is sorted, making it robust against outliers."),
            (4, "medium", "short_answer", "What do np.cumsum() and np.cumprod() do?", "np.cumsum() computes the cumulative sum of elements (each element is the sum of all preceding elements up to that point). np.cumprod() computes the cumulative product."),
            (4, "medium", "explain_concept", "How does NumPy handle division by zero or invalid math operations?", "Instead of crashing with a ZeroDivisionError like standard Python, NumPy issues a RuntimeWarning and places special IEEE floating-point values in the result: 'inf' (infinity) for non-zero divided by zero, and 'nan' (Not a Number) for 0/0 or sqrt of a negative number."),
            (4, "medium", "short_answer", "What is the np.random module used for? Give two examples.", "The np.random module generates arrays of random numbers for simulations, testing, and machine learning. Examples: np.random.rand(2, 3) generates uniform floats between 0 and 1; np.random.randint(1, 10, size=5) generates 5 random integers between 1 and 9."),
            (5, "hard", "explain_concept", "How do you handle missing values (NaN) when computing statistics in NumPy?", "Standard functions like np.mean() or np.sum() return 'nan' if any element in the array is NaN. To ignore NaN values, NumPy provides NaN-safe equivalents such as np.nanmean(), np.nansum(), np.nanstd(), and np.nanmax()."),
            (4, "hard", "short_answer", "What is the np.linalg module, and name three operations it supports?", "np.linalg is NumPy's linear algebra submodule. Three key operations it supports are: (1) np.linalg.det() to compute the determinant of a matrix, (2) np.linalg.inv() to find the inverse of a square matrix, and (3) np.linalg.eig() to compute eigenvalues and eigenvectors."),
            (4, "hard", "explain_concept", "What is the purpose of np.random.seed() (or np.random.default_rng(seed))?", "Setting a random seed initializes the pseudo-random number generator to a fixed starting state. This ensures reproducibility—meaning every time you run the code, it generates the exact same sequence of 'random' numbers, which is essential for debugging and scientific experiments."),
        ]

        marks_by_diff = {'easy': 5, 'medium': 8, 'hard': 10}
        for t_order, diff, q_type, q_text, ideal_ans in theory_items:
            q = Question.objects.create(
                unit=unit3,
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
        # 3. UNIT 3 — 30 DESCRIPTIVE CODING QUESTIONS WITH TEST CASES
        # =========================================================================
        coding_data = [
            # 1. Array Creation & Attributes (1-6)
            (1, "Q1. Create a 1D Array & Inspect Attributes", "easy", 15,
             "Create a 1D NumPy array containing integers from 10 to 50 (inclusive) with a step of 10 using `np.arange()`.\n"
             "Print the array, its `dtype`, and its `size` on three separate lines.\n\n"
             "Expected Output:\n[10 20 30 40 50]\nint64\n5",
             "import numpy as np\n# Create array and print arr, arr.dtype, arr.size\n",
             [("", "[10 20 30 40 50]\nint64\n5", False)]),

            (1, "Q2. Zeros and Ones Matrices", "easy", 15,
             "Create a 3x4 matrix filled entirely with zeros (`np.zeros`) and a 2x5 matrix filled entirely with ones (`np.ones`).\n"
             "Print their shapes on two lines.\n\n"
             "Expected Output:\n(3, 4)\n(2, 5)",
             "import numpy as np\n# Create z (3x4 zeros) and o (2x5 ones), print z.shape and o.shape\n",
             [("", "(3, 4)\n(2, 5)", False)]),

            (1, "Q3. Evenly Spaced Values (linspace)", "easy", 15,
             "Use `np.linspace()` to generate an array of 5 evenly spaced numbers between 0 and 1 (inclusive) and print it.\n\n"
             "Expected Output:\n[0.   0.25 0.5  0.75 1.  ]",
             "import numpy as np\n# Print np.linspace(0, 1, 5)\n",
             [("", "[0.   0.25 0.5  0.75 1.  ]", False)]),

            (1, "Q4. 2D Array Attributes", "easy", 15,
             "Given `arr = np.array([[1, 2, 3], [4, 5, 6]])`, print its `ndim`, `shape`, `size`, and `itemsize` on separate lines.\n\n"
             "Expected Output:\n2\n(2, 3)\n6\n8",
             "import numpy as np\narr = np.array([[1, 2, 3], [4, 5, 6]])\n# Print ndim, shape, size, itemsize\n",
             [("", "2\n(2, 3)\n6\n8", False)]),

            (1, "Q5. 4x4 Identity Matrix", "easy", 15,
             "Create a 4x4 identity matrix using `np.eye(4)` or `np.identity(4)` and print it.\n\n"
             "Expected Output:\n[[1. 0. 0. 0.]\n [0. 1. 0. 0.]\n [0. 0. 1. 0.]\n [0. 0. 0. 1.]]",
             "import numpy as np\n# Create and print 4x4 identity matrix\n",
             [("", "[[1. 0. 0. 0.]\n [0. 1. 0. 0.]\n [0. 0. 1. 0.]\n [0. 0. 0. 1.]]", False)]),

            (1, "Q6. Float to Integer Type Conversion", "medium", 20,
             "Create the float array `arr = np.array([1.5, 2.7, 3.9, 4.1])` and convert it into an integer array (`int`) using `.astype(int)`. Print the converted array.\n\n"
             "Expected Output:\n[1 2 3 4]",
             "import numpy as np\narr = np.array([1.5, 2.7, 3.9, 4.1])\n# Convert with .astype(int) and print\n",
             [("", "[1 2 3 4]", False)]),

            # 2. Operations & Broadcasting (7-12)
            (1, "Q7. Element-wise Arithmetic", "easy", 15,
             "Given `a = np.array([10, 20, 30])` and `b = np.array([2, 4, 5])`, print their element-wise addition, subtraction, multiplication, and division on 4 separate lines.\n\n"
             "Expected Output:\n[12 24 35]\n[ 8 16 25]\n[ 20  80 150]\n[5. 5. 6.]",
             "import numpy as np\na = np.array([10, 20, 30])\nb = np.array([2, 4, 5])\n# Print a+b, a-b, a*b, a/b\n",
             [("", "[12 24 35]\n[ 8 16 25]\n[ 20  80 150]\n[5. 5. 6.]", False)]),

            (1, "Q8. Scalar Broadcasting", "easy", 15,
             "Given `arr = np.array([5, 10, 15, 20])`, add 10 to every element and print it, then multiply every element of the original `arr` by 2 and print it (without loops).\n\n"
             "Expected Output:\n[15 20 25 30]\n[10 20 30 40]",
             "import numpy as np\narr = np.array([5, 10, 15, 20])\n# Print arr + 10 and arr * 2\n",
             [("", "[15 20 25 30]\n[10 20 30 40]", False)]),

            (4, "Q9. Vectorized Celsius to Fahrenheit", "medium", 20,
             "Given `c = np.array([0, 20, 37, 100])`, convert all values to Fahrenheit using `F = (C * 9/5) + 32` and print the resulting NumPy array.\n\n"
             "Expected Output:\n[ 32.   68.   98.6 212. ]",
             "import numpy as np\nc = np.array([0, 20, 37, 100])\n# Convert to Fahrenheit and print\n",
             [("", "[ 32.   68.   98.6 212. ]", False)]),

            (1, "Q10. Row-wise Broadcasting", "medium", 20,
             "Create a 3x3 matrix of ones (`np.ones((3, 3), dtype=int)`) and add the 1D array `np.array([1, 2, 3])` to each row using broadcasting. Print the result.\n\n"
             "Expected Output:\n[[2 3 4]\n [2 3 4]\n [2 3 4]]",
             "import numpy as np\n# Create 3x3 int ones and add [1, 2, 3]\n",
             [("", "[[2 3 4]\n [2 3 4]\n [2 3 4]]", False)]),

            (4, "Q11. Vectorized Squares and Cubes", "easy", 15,
             "Create an array `arr = np.arange(1, 6)` and print `arr ** 2` and `arr ** 3` on separate lines.\n\n"
             "Expected Output:\n[ 1  4  9 16 25]\n[  1   8  27  64 125]",
             "import numpy as np\narr = np.arange(1, 6)\n# Print squares and cubes\n",
             [("", "[ 1  4  9 16 25]\n[  1   8  27  64 125]", False)]),

            (2, "Q12. Element-wise Comparison", "medium", 20,
             "Given `a = np.array([1, 5, 8])` and `b = np.array([2, 5, 6])`, print `a > b` and `a == b` on separate lines.\n\n"
             "Expected Output:\n[False False  True]\n[False  True False]",
             "import numpy as np\na = np.array([1, 5, 8])\nb = np.array([2, 5, 6])\n# Print a > b and a == b\n",
             [("", "[False False  True]\n[False  True False]", False)]),

            # 3. Indexing, Slicing & Boolean Filtering (13-18)
            (2, "Q13. 1D Array Slicing", "easy", 15,
             "Given `arr = np.array([10, 20, 30, 40, 50, 60])`, print:\n(a) First 3 elements\n(b) Last 2 elements\n(c) Array in reverse order\n\n"
             "Expected Output:\n[10 20 30]\n[50 60]\n[60 50 40 30 20 10]",
             "import numpy as np\narr = np.array([10, 20, 30, 40, 50, 60])\n# Print slices on 3 lines\n",
             [("", "[10 20 30]\n[50 60]\n[60 50 40 30 20 10]", False)]),

            (2, "Q14. 2D Element, Row & Column Access", "easy", 15,
             "Given `mat = np.arange(1, 10).reshape(3, 3)`, print:\n(a) Element at row 1, col 2\n(b) Entire second row (index 1)\n(c) Entire third column (index 2)\n\n"
             "Expected Output:\n6\n[4 5 6]\n[3 6 9]",
             "import numpy as np\nmat = np.arange(1, 10).reshape(3, 3)\n# Print (a), (b), (c)\n",
             [("", "6\n[4 5 6]\n[3 6 9]", False)]),

            (2, "Q15. Center 2x2 Sub-matrix Extraction", "medium", 20,
             "From `mat = np.arange(1, 17).reshape(4, 4)`, slice and print the center 2x2 sub-matrix containing elements `6, 7, 10, 11`.\n\n"
             "Expected Output:\n[[ 6  7]\n [10 11]]",
             "import numpy as np\nmat = np.arange(1, 17).reshape(4, 4)\n# Slice and print center 2x2 sub-matrix\n",
             [("", "[[ 6  7]\n [10 11]]", False)]),

            (2, "Q16. Boolean Filtering (> 25)", "easy", 15,
             "Given `nums = np.array([12, 45, 7, 23, 56, 89, 10])`, use Boolean indexing to extract and print only numbers greater than 25.\n\n"
             "Expected Output:\n[45 56 89]",
             "import numpy as np\nnums = np.array([12, 45, 7, 23, 56, 89, 10])\n# Print nums > 25\n",
             [("", "[45 56 89]", False)]),

            (2, "Q17. Replace Odd Numbers with -1", "medium", 20,
             "Given `arr = np.arange(1, 11)`, replace all odd numbers with `-1` without using a loop, and print the modified array.\n\n"
             "Expected Output:\n[-1  2 -1  4 -1  6 -1  8 -1 10]",
             "import numpy as np\narr = np.arange(1, 11)\n# Replace odd numbers with -1 and print\n",
             [("", "[-1  2 -1  4 -1  6 -1  8 -1 10]", False)]),

            (2, "Q18. Count Passing Scores (>= 60)", "medium", 20,
             "Given `scores = np.array([45, 78, 90, 32, 65, 88, 50])`, count and print how many students scored 60 or above using Boolean indexing.\n\n"
             "Expected Output:\n4",
             "import numpy as np\nscores = np.array([45, 78, 90, 32, 65, 88, 50])\n# Count and print elements >= 60\n",
             [("", "4", False)]),

            # 4. Array Manipulation (19-23)
            (3, "Q19. Reshaping a 1D Array", "easy", 15,
             "Create `arr = np.arange(1, 13)`, reshape it into a 3x4 array and print its shape, then reshape it into a 2x6 array and print its shape.\n\n"
             "Expected Output:\n(3, 4)\n(2, 6)",
             "import numpy as np\narr = np.arange(1, 13)\n# Reshape to (3, 4) and (2, 6), print shapes\n",
             [("", "(3, 4)\n(2, 6)", False)]),

            (3, "Q20. Transpose and Flatten", "easy", 15,
             "Given `mat = np.array([[1, 2, 3], [4, 5, 6]])`, compute its transpose `t = mat.T`, print `t`, and then print `t.flatten()`.\n\n"
             "Expected Output:\n[[1 4]\n [2 5]\n [3 6]]\n[1 4 2 5 3 6]",
             "import numpy as np\nmat = np.array([[1, 2, 3], [4, 5, 6]])\n# Print mat.T and mat.T.flatten()\n",
             [("", "[[1 4]\n [2 5]\n [3 6]]\n[1 4 2 5 3 6]", False)]),

            (3, "Q21. Vertical & Horizontal Stacking", "medium", 20,
             "Given `a = np.array([1, 2, 3])` and `b = np.array([4, 5, 6])`, print `np.vstack((a, b))` and `np.hstack((a, b))`.\n\n"
             "Expected Output:\n[[1 2 3]\n [4 5 6]]\n[1 2 3 4 5 6]",
             "import numpy as np\na = np.array([1, 2, 3])\nb = np.array([4, 5, 6])\n# Print vstack and hstack\n",
             [("", "[[1 2 3]\n [4 5 6]]\n[1 2 3 4 5 6]", False)]),

            (3, "Q22. Concatenation Along Axis 0 and 1", "medium", 20,
             "Given `m1 = np.array([[1, 2], [3, 4]])` and `m2 = np.array([[5, 6], [7, 8]])`, concatenate them along `axis=0` and `axis=1` and print both.\n\n"
             "Expected Output:\n[[1 2]\n [3 4]\n [5 6]\n [7 8]]\n[[1 2 5 6]\n [3 4 7 8]]",
             "import numpy as np\nm1 = np.array([[1, 2], [3, 4]])\nm2 = np.array([[5, 6], [7, 8]])\n# Concatenate along axis=0 and axis=1\n",
             [("", "[[1 2]\n [3 4]\n [5 6]\n [7 8]]\n[[1 2 5 6]\n [3 4 7 8]]", False)]),

            (3, "Q23. Splitting an Array into 3 Parts", "medium", 20,
             "Create `arr = np.arange(1, 10)`, split it into 3 equal sub-arrays using `np.split(arr, 3)`, and print each sub-array on a new line.\n\n"
             "Expected Output:\n[1 2 3]\n[4 5 6]\n[7 8 9]",
             "import numpy as np\narr = np.arange(1, 10)\n# Split into 3 parts and print each\n",
             [("", "[1 2 3]\n[4 5 6]\n[7 8 9]", False)]),

            # 5. Mathematical & Statistical Operations (24-27)
            (5, "Q24. Basic Statistics (Sum, Mean, Median, Min, Max)", "easy", 15,
             "Given `data = np.array([15, 22, 35, 40, 58, 60])`, calculate and print `sum`, `mean` (rounded to 2 decimals), `median`, `min`, and `max` on separate lines.\n\n"
             "Expected Output:\n230\n38.33\n37.5\n15\n60",
             "import numpy as np\ndata = np.array([15, 22, 35, 40, 58, 60])\n# Print sum, round(mean, 2), median, min, max\n",
             [("", "230\n38.33\n37.5\n15\n60", False)]),

            (5, "Q25. Axis-based Sum & Mean", "medium", 20,
             "Given `mat = np.arange(1, 10).reshape(3, 3)`, print the sum of each column (`axis=0`) and the mean of each row (`axis=1`).\n\n"
             "Expected Output:\n[12 15 18]\n[2. 5. 8.]",
             "import numpy as np\nmat = np.arange(1, 10).reshape(3, 3)\n# Print column sums (axis=0) and row means (axis=1)\n",
             [("", "[12 15 18]\n[2. 5. 8.]", False)]),

            (5, "Q26. Index of Min and Max (argmin / argmax)", "medium", 20,
             "Given `arr = np.array([25, 10, 85, 40, 5, 60])`, print the index of the minimum value (`np.argmin`) and maximum value (`np.argmax`).\n\n"
             "Expected Output:\n4\n2",
             "import numpy as np\narr = np.array([25, 10, 85, 40, 5, 60])\n# Print argmin and argmax\n",
             [("", "4\n2", False)]),

            (4, "Q27. Square Root & Natural Log", "easy", 15,
             "Given `arr = np.array([1, 4, 9, 16, 25])`, print `np.sqrt(arr)` and `np.round(np.log(arr), 2)` on separate lines.\n\n"
             "Expected Output:\n[1. 2. 3. 4. 5.]\n[0.   1.39 2.2  2.77 3.22]",
             "import numpy as np\narr = np.array([1, 4, 9, 16, 25])\n# Print np.sqrt(arr) and np.round(np.log(arr), 2)\n",
             [("", "[1. 2. 3. 4. 5.]\n[0.   1.39 2.2  2.77 3.22]", False)]),

            # 6. Advanced NumPy Challenges (28-30)
            (5, "Q28. Z-Score Normalization", "hard", 30,
             "Given `scores = np.array([55, 60, 72, 85, 90, 48, 76])`, normalize it using Z-score normalization: `Z = (scores - np.mean(scores)) / np.std(scores)`.\n"
             "Print `round(np.mean(Z), 2)` and `round(np.std(Z), 2)` on separate lines to verify mean ≈ 0.0 and std ≈ 1.0.\n\n"
             "Expected Output:\n0.0\n1.0",
             "import numpy as np\nscores = np.array([55, 60, 72, 85, 90, 48, 76])\n# Compute Z and print rounded mean and std\n",
             [("", "0.0\n1.0", False)]),

            (4, "Q29. Matrix Multiplication & Determinant", "hard", 30,
             "Set `np.random.seed(42)`, create two 3x3 integer matrices `A` and `B` using `np.random.randint(1, 10, (3, 3))`, compute `C = A @ B`, and print `round(np.linalg.det(C), 2)`.\n\n"
             "Expected Output:\n-176.0",
             "import numpy as np\nnp.random.seed(42)\nA = np.random.randint(1, 10, (3, 3))\nB = np.random.randint(1, 10, (3, 3))\n# Compute C = A @ B and print round(np.linalg.det(C), 2)\n",
             [("", "-176.0", False)]),

            (4, "Q30. Vectorized Euclidean Distance", "hard", 30,
             "Given `p1 = np.array([2, 3, 5])` and `p2 = np.array([6, 1, 8])`, write a vectorized NumPy expression (without loops) to compute the Euclidean distance `sqrt(sum((p1 - p2)^2))` rounded to 2 decimal places.\n\n"
             "Expected Output:\n5.39",
             "import numpy as np\np1 = np.array([2, 3, 5])\np2 = np.array([6, 1, 8])\n# Compute and print rounded Euclidean distance\n",
             [("", "5.39", False)]),
        ]

        for t_order, title, diff, marks, stmt, starter, cases in coding_data:
            cq = CodingQuestion.objects.create(
                unit=unit3,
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
            f'Imported Unit 3: {Notes.objects.filter(topic__unit=unit3).count()} notes, '
            f'{Question.objects.filter(unit=unit3).count()} questions, '
            f'{CodingQuestion.objects.filter(unit=unit3).count()} coding challenges!'
        ))
