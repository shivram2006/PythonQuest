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
    tokens = re.findall(r'[A-Za-z0-9_+#=<>!\^\|\-]+', text.lower())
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
    help = 'Import Unit 2 Notes, 50 Theory Questions, and 30 Descriptive Coding Questions.'

    @transaction.atomic
    def handle(self, *args, **options):
        unit2 = Unit.objects.get(number=2)
        topics = {t.order: t for t in Topic.objects.filter(unit=unit2).order_by('order')}

        # Replace existing Unit 2 notes, non-MCQ questions, and coding questions
        Notes.objects.filter(topic__unit=unit2).delete()
        Question.objects.filter(unit=unit2).exclude(question_type='mcq').delete()
        CodingQuestion.objects.filter(unit=unit2).delete()

        # =========================================================================
        # 1. UNIT 2 NOTES (Mapped to Topics 1..7)
        # =========================================================================
        notes_data = [
            (1, '1.1 Lists [ ]', """A data structure organizes and stores data so we can use it efficiently. Python has four built-in collection data structures: Lists, Tuples, Dictionaries, and Sets.

Think of a List like a shopping list on your phone: you can add new items, remove items, or change an item anytime.
• Ordered, mutable (changeable), and allows duplicate values.
• Created using square brackets `[ ]`.
• Indexing starts at `0` (last item is `-1`).

# Creating & accessing a list
fruits = ["apple", "banana", "mango", "apple"]
print(fruits[0])      # apple
print(fruits[-1])     # apple (last item)

# Modifying items
fruits[1] = "orange"

# Common List Methods
fruits.append("grapes")    # Adds to the end
fruits.insert(1, "kiwi")   # Adds at index 1
fruits.remove("mango")     # Removes 'mango'
fruits.pop()               # Removes the last item
print(len(fruits))         # Total number of items"""),

            (2, '1.2 Tuples ( )', """Think of a Tuple like your Aadhaar number or Date of Birth—once created, you cannot change it.
• Ordered, immutable (unchangeable), and allows duplicate values.
• Faster than lists because Python allocates a fixed block of memory.
• Created using round brackets `( )`.
• Single-item tuple MUST have a trailing comma: `t = (5,)`.

# Creating & accessing a tuple
coordinates = (10, 20, 30)
print(coordinates[0])        # 10

# coordinates[0] = 50        # TypeError: tuple does not support item assignment

# Built-in tuple methods
print(coordinates.count(20)) # 1
print(coordinates.index(30)) # 2"""),

            (3, '1.3 Dictionaries { key: value }', """Think of a Dictionary like a phonebook: you look up a Name (key) to get a Phone Number (value).
• Stores data as `key: value` pairs inside curly braces `{ }`.
• Ordered (Python 3.7+), mutable, and keys must be unique & immutable (strings, numbers, tuples).

student = {
    "name": "Aarav",
    "age": 20,
    "course": "Python"
}

# Accessing values
print(student["name"])          # Aarav
print(student.get("age"))       # 20 (safer, returns None if key is missing)

# Adding / updating / removing
student["age"] = 21
student["city"] = "Pune"
student.pop("course")

# Looping through a dictionary
for key, value in student.items():
    print(key, ":", value)"""),

            (4, '1.4 Sets { } & Comparison Table', """Think of a Set like a bag of unique marbles—no duplicates and no fixed order.
• Unordered, unindexed, mutable, and automatically removes duplicates.
• Empty set must be created with `set()` (`{}` creates an empty dictionary).

numbers = {1, 2, 3, 3, 4, 4}
print(numbers)  # {1, 2, 3, 4}

numbers.add(5)
numbers.remove(2)

# Set Operations
A = {1, 2, 3}
B = {3, 4, 5}
print(A | B)  # Union: {1, 2, 3, 4, 5}
print(A & B)  # Intersection: {3}
print(A - B)  # Difference: {1, 2}

Quick Comparison:
• List `[ ]`: Ordered, Mutable, Allows Duplicates -> General collections
• Tuple `( )`: Ordered, Immutable, Allows Duplicates -> Fixed data / dict keys
• Dictionary `{k:v}`: Ordered (3.7+), Mutable, Unique Keys -> Key-value mapping
• Set `{ }`: Unordered, Mutable, No Duplicates -> Unique items & math ops"""),

            (5, '2. List Comprehensions', """List comprehension is a concise, single-line shortcut to create a new list from an existing iterable.

Formula:
`[expression for item in iterable if condition]`

# Traditional loop
squares = []
for x in range(1, 6):
    squares.append(x * x)

# List Comprehension (1 line!)
squares = [x * x for x in range(1, 6)]
print(squares)  # [1, 4, 9, 16, 25]

# With 'if' condition
evens = [x for x in range(1, 11) if x % 2 == 0]
print(evens)    # [2, 4, 6, 8, 10]"""),

            (6, '3. String Manipulation', """A String is a sequence of characters enclosed in quotes (`'hello'` or `"hello"`). Strings are immutable—methods return a new modified string.

3.1 String Slicing: `[start : stop : step]` (stop is excluded)
text = "PythonProgramming"
print(text[0:6])    # Python
print(text[6:])     # Programming
print(text[::-1])   # gnimmargorPnohtyP (reverses string)

3.2 Common String Methods & f-strings
msg = "  Hello, Python World!  "
print(msg.strip())                    # Removes leading/trailing spaces
print(msg.lower())                    # lowercase
print(msg.upper())                    # UPPERCASE
print(msg.replace("World", "India"))  # Replaces substring

words = "apple,banana,mango".split(",")
joined = " - ".join(words)

name = "Riya"
marks = 95
print(f"Student {name} scored {marks}% in Python.")"""),

            (7, '4. Basic File Handling (Text & CSV)', """File handling lets programs save data permanently on disk and read it back later.

4.1 File Modes
• `'r'` (Read): Opens for reading (error if missing).
• `'w'` (Write): Creates new file or overwrites existing content.
• `'a'` (Append): Adds data at the end without deleting existing content.

Best Practice: Always use `with open(...)` so Python automatically closes the file.

4.2 Text Files (.txt)
with open("notes.txt", "w") as f:
    f.write("Hello, this is Unit 2.\\n")
    f.write("Python file handling is easy!")

with open("notes.txt", "r") as f:
    content = f.read()
    print(content)

4.3 CSV Files (.csv)
import csv
with open("students.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["Name", "Marks"])
    writer.writerow(["Aarav", 92])

with open("students.csv", "r") as f:
    reader = csv.reader(f)
    for row in reader:
        print(row)"""),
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
        # 2. UNIT 2 — 50 THEORY QUESTIONS
        # =========================================================================
        theory_items = [
            # 1. Lists (1-10)
            (1, "easy", "definition", "What is a List in Python?", "A list is an ordered, mutable (changeable) collection of items enclosed in square brackets [ ]. It can store elements of different data types and allows duplicate values."),
            (1, "easy", "definition", "What does 'mutable' mean in the context of Python lists?", "Mutable means you can modify, add, or remove elements from a list after it has been created without creating a new list object in memory."),
            (1, "easy", "explain_concept", "How does negative indexing work in Python lists?", "Negative indexing accesses elements from the end of the list. Index -1 refers to the last item, -2 refers to the second-last item, and so on."),
            (1, "medium", "difference_between", "What is the difference between append() and insert() in a list?", "append(item) adds a single element to the very end of the list, whereas insert(index, item) adds an element at a specific index position."),
            (1, "medium", "difference_between", "What is the difference between remove() and pop()?", "remove(value) deletes the first occurrence of a specified value, while pop(index) removes and returns the element at the given index (or the last element if no index is specified)."),
            (1, "easy", "short_answer", "What does the extend() method do?", "extend() adds all elements of another iterable (like another list or tuple) to the end of the current list, rather than adding the iterable as a single nested element."),
            (1, "easy", "definition", "What is list slicing?", "List slicing extracts a portion of a list using the syntax list[start : stop : step]. The start index is included, and the stop index is excluded."),
            (1, "easy", "short_answer", "How do you find the number of elements in a list?", "You use the built-in len(list_name) function, which returns the total count of items in the list."),
            (1, "medium", "difference_between", "What is the difference between sort() and sorted()?", "list.sort() modifies the original list in-place and returns None, whereas sorted(list) returns a new sorted list and leaves the original list unchanged."),
            (1, "easy", "short_answer", "Can a Python list contain another list? What is it called?", "Yes, a list can contain other lists as elements. This is called a nested list (or a 2D list when representing matrices/tables)."),
            # 2. Tuples (11-18)
            (2, "easy", "definition", "What is a Tuple in Python?", "A tuple is an ordered, immutable (unchangeable) collection of elements enclosed in round brackets ( ). Like lists, tuples allow duplicate values."),
            (2, "easy", "short_answer", "How do you create a tuple with only a single element?", "You must include a trailing comma after the element, e.g., t = (5,). Without the comma, Python treats (5) as a regular integer."),
            (2, "medium", "explain_concept", "Why are tuples faster than lists?", "Because tuples are immutable, Python allocates a fixed block of memory for them and does not need extra overhead for dynamic resizing."),
            (2, "medium", "explain_concept", "When should you use a tuple instead of a list?", "Use a tuple when you want to store fixed data that should not change during program execution (e.g., coordinates, days of the week, or database records), or when you need a dictionary key."),
            (2, "easy", "definition", "What is tuple unpacking?", "Tuple unpacking is assigning the elements of a tuple directly to multiple variables in a single statement, e.g., a, b, c = (1, 2, 3)."),
            (2, "easy", "short_answer", "Which built-in methods are available for tuples?", "Since tuples are immutable, they only have two built-in methods: count(value) to count occurrences and index(value) to find the first index of a value."),
            (2, "medium", "explain_concept", "Can you modify a mutable object (like a list) inside a tuple?", "Yes. While the tuple itself cannot be changed (you cannot replace the list with another object), the contents of the mutable list inside it can still be modified."),
            (2, "medium", "short_answer", "How can you add or remove elements from a tuple if it is immutable?", "You convert the tuple into a list using list(), perform the additions or deletions, and then convert it back to a tuple using tuple()."),
            # 3. Dictionaries (19-26)
            (3, "easy", "definition", "What is a Dictionary in Python?", "A dictionary is an unordered (ordered by insertion in Python 3.7+), mutable collection of data stored as key-value pairs inside curly braces {key: value}."),
            (3, "easy", "short_answer", "What are the rules for dictionary keys?", "Dictionary keys must be unique and immutable (e.g., strings, numbers, or tuples). Lists cannot be used as dictionary keys."),
            (3, "medium", "difference_between", "What is the difference between accessing a value using d[key] vs d.get(key)?", "d[key] raises a KeyError if the key does not exist, whereas d.get(key) safely returns None (or a specified default value) without crashing the program."),
            (3, "easy", "short_answer", "What do the keys(), values(), and items() methods return?", "keys() returns a view of all keys, values() returns a view of all values, and items() returns a view of all (key, value) pairs as tuples."),
            (3, "easy", "short_answer", "How do you update or add a new key-value pair to a dictionary?", "You can assign a value directly using d[key] = value. If the key exists, its value is updated; if it does not exist, a new pair is added."),
            (3, "easy", "short_answer", "What does the update() method do in a dictionary?", "d1.update(d2) merges the key-value pairs from dictionary d2 into d1, overwriting any existing keys in d1 with the values from d2."),
            (3, "easy", "short_answer", "How do you remove a specific key from a dictionary?", "You can use d.pop(key), which removes the key and returns its value, or use the del d[key] statement."),
            (3, "easy", "definition", "What is a nested dictionary?", "A nested dictionary is a dictionary that contains another dictionary as a value, useful for representing structured data like JSON or student records."),
            # 4. Sets (27-32)
            (4, "easy", "definition", "What is a Set in Python?", "A set is an unordered, unindexed, and mutable collection of unique elements enclosed in curly braces { }. It automatically removes duplicate values."),
            (4, "easy", "short_answer", "How do you create an empty set in Python?", "You must use the set() function. Writing {} creates an empty dictionary, not an empty set."),
            (4, "easy", "explain_concept", "Why can't you access set elements using an index like s[0]?", "Because sets are unordered, their elements do not have a fixed position or index."),
            (4, "medium", "difference_between", "What is the difference between remove() and discard() in a set?", "Both delete an element from a set, but remove() raises a KeyError if the element is not found, whereas discard() does nothing and raises no error."),
            (4, "easy", "explain_concept", "Explain Union and Intersection in Python sets.", "Union (A | B) combines all unique elements from both sets. Intersection (A & B) returns only the elements that are common to both sets."),
            (4, "medium", "difference_between", "What is the Difference (A - B) and Symmetric Difference (A ^ B) of two sets?", "A - B returns elements present in A but not in B. A ^ B returns elements present in either A or B, but not in both."),
            # 5. List Comprehensions (33-36)
            (5, "easy", "definition", "What is a List Comprehension?", "List comprehension is a concise, single-line syntax for creating a new list by applying an expression to each item in an existing iterable."),
            (5, "easy", "short_answer", "Write the general syntax of a list comprehension.", "The general syntax is: [expression for item in iterable if condition]. The 'if condition' part is optional."),
            (5, "medium", "explain_concept", "What are the advantages of using list comprehensions over traditional for loops?", "They are shorter, cleaner, easier to read for simple transformations, and generally execute faster than standard for loops with append()."),
            (5, "medium", "explain_concept", "When should you avoid using a list comprehension?", "Avoid list comprehensions when the logic is very complex or involves multiple nested conditions, as it can make the code hard to read and debug."),
            # 6. String Manipulation (37-43)
            (6, "easy", "definition", "What is a String in Python? Are strings mutable or immutable?", "A string is a sequence of characters enclosed in single, double, or triple quotes. Strings are immutable—once created, individual characters cannot be changed in place."),
            (6, "easy", "short_answer", "How do you reverse a string using slicing?", "You can reverse a string using a step of -1: s[::-1]."),
            (6, "easy", "short_answer", "What does the strip() method do?", "strip() removes any leading (beginning) and trailing (ending) whitespace characters from a string."),
            (6, "medium", "difference_between", "Explain the difference between split() and join().", "split(delimiter) breaks a string into a list of substrings based on a separator, while join(iterable) combines elements of a list into a single string using a separator."),
            (6, "easy", "short_answer", "What is the use of the replace() method?", "s.replace(old, new) returns a new string where all occurrences of the 'old' substring are replaced with the 'new' substring."),
            (6, "easy", "definition", "What are f-strings in Python?", "f-strings (formatted string literals) allow you to embed variables and expressions directly inside a string using curly braces {}, prefixed with 'f', e.g., f'Hello {name}'."),
            (6, "medium", "difference_between", "What is the difference between find() and index() in strings?", "Both search for a substring and return its first index. However, find() returns -1 if the substring is not found, whereas index() raises a ValueError."),
            # 7. File Handling (44-50)
            (7, "easy", "definition", "What is File Handling in Python?", "File handling allows Python programs to create, read, update, and delete files stored on disk so that data is saved permanently."),
            (7, "easy", "explain_concept", "What are the three basic file modes: 'r', 'w', and 'a'?", "'r' opens a file for reading (error if missing); 'w' opens for writing (creates new or overwrites existing content); 'a' opens for appending (adds data to the end without deleting existing content)."),
            (7, "medium", "explain_concept", "Why is the 'with open(...)' statement recommended over 'open()'?", "The 'with' statement acts as a context manager and automatically closes the file once the block finishes, even if an error occurs, preventing memory leaks or file corruption."),
            (7, "medium", "difference_between", "What is the difference between read(), readline(), and readlines()?", "read() reads the entire file as a single string; readline() reads one line at a time; readlines() reads all lines and returns them as a list of strings."),
            (7, "easy", "definition", "What is a CSV file?", "CSV stands for Comma-Separated Values. It is a plain-text file format used to store tabular data (like spreadsheets), where each line is a row and values are separated by commas."),
            (7, "easy", "short_answer", "Which built-in Python module is used to work with CSV files?", "Python's built-in 'csv' module is used, providing csv.reader() to read rows and csv.writer() to write rows."),
            (7, "medium", "explain_concept", "Why do we pass newline='' when opening a CSV file for writing in Python?", "Passing newline='' prevents Python from adding extra blank lines between rows when writing CSV files on Windows systems."),
        ]

        for t_order, diff, q_type, q_text, ideal_ans in theory_items:
            q = Question.objects.create(
                unit=unit2,
                topic=topics[t_order],
                question_type=q_type,
                question_text=q_text,
                difficulty=diff,
                max_marks=8 if diff == 'medium' else 5,
                explanation=ideal_ans,
                is_published=True,
            )
            IdealAnswer.objects.create(question=q, ideal_text=ideal_ans, show_model_answer=True)
            for kw in _extract_keywords(ideal_ans):
                QuestionKeyword.objects.create(question=q, keyword=kw)
            for c in _extract_concepts(ideal_ans):
                QuestionConcept.objects.create(question=q, concept_text=c)

        # =========================================================================
        # 3. UNIT 2 — 30 DESCRIPTIVE CODING QUESTIONS WITH TEST CASES
        # =========================================================================
        coding_data = [
            # 1. Lists (1-6)
            (1, "Q1. Largest and Smallest in a List", "easy", 15,
             "Write a Python program to find the largest and smallest numbers in a list of integers WITHOUT using the built-in `max()` or `min()` functions.\n\n"
             "Input Format:\nSpace-separated integers on a single line (e.g., `10 25 3 45 12`).\n\n"
             "Output Format:\nPrint `Largest: <max>` and `Smallest: <min>` on two lines.\n\n"
             "Example Input:\n10 25 3 45 12\n\nExample Output:\nLargest: 45\nSmallest: 3",
             "nums = list(map(int, input().split()))\n# Find largest and smallest without max() or min()\n",
             [("10 25 3 45 12", "Largest: 45\nSmallest: 3", False), ("-5 0 99 12", "Largest: 99\nSmallest: -5", True)]),

            (1, "Q2. List Sum and Average", "easy", 15,
             "Write a Python program that reads 5 integers from the user, stores them in a list, and prints the sum and average of all elements.\n\n"
             "Input Format:\nFive space-separated integers.\n\n"
             "Example Input:\n10 20 30 40 50\n\nExample Output:\nSum: 150\nAverage: 30.0",
             "nums = list(map(int, input().split()))\n# Print Sum and Average\n",
             [("10 20 30 40 50", "Sum: 150\nAverage: 30.0", False), ("2 4 6 8 10", "Sum: 30\nAverage: 6.0", True)]),

            (1, "Q3. Remove Duplicates Without set()", "medium", 20,
             "Write a Python program to remove duplicate elements from a list while preserving the original order, WITHOUT using `set()`.\n\n"
             "Input Format:\nSpace-separated integers.\n\n"
             "Example Input:\n1 2 2 3 4 4 5\n\nExample Output:\n[1, 2, 3, 4, 5]",
             "nums = list(map(int, input().split()))\n# Build a unique list without using set()\n",
             [("1 2 2 3 4 4 5", "[1, 2, 3, 4, 5]", False), ("5 5 1 2 1", "[5, 1, 2]", True)]),

            (1, "Q4. Reverse a List Using a Loop", "easy", 15,
             "Write a Python program to reverse a list using a loop, WITHOUT using `.reverse()` or `[::-1]` slicing.\n\n"
             "Input Format:\nSpace-separated integers.\n\n"
             "Example Input:\n10 20 30 40\n\nExample Output:\n[40, 30, 20, 10]",
             "nums = list(map(int, input().split()))\n# Reverse using a loop\n",
             [("10 20 30 40", "[40, 30, 20, 10]", False), ("1 2 3", "[3, 2, 1]", True)]),

            (1, "Q5. Second Largest Number in a List", "medium", 20,
             "Write a Python program to find and print the second largest unique number in a given list of integers.\n\n"
             "Input Format:\nSpace-separated integers (at least 2 distinct values).\n\n"
             "Example Input:\n10 45 25 45 12\n\nExample Output:\n25",
             "nums = list(map(int, input().split()))\n# Find and print the second largest unique number\n",
             [("10 45 25 45 12", "25", False), ("5 1 9 3 7", "7", True)]),

            (1, "Q6. Merge and Sort Two Lists", "easy", 15,
             "Write a Python program that reads two lists of integers and merges them into a single sorted list.\n\n"
             "Input Format:\nTwo lines of space-separated integers.\n\n"
             "Example Input:\n1 5 3\n4 2 6\n\nExample Output:\n[1, 2, 3, 4, 5, 6]",
             "a = list(map(int, input().split()))\nb = list(map(int, input().split()))\n# Merge and print sorted list\n",
             [("1 5 3\n4 2 6", "[1, 2, 3, 4, 5, 6]", False), ("10 20\n5 15", "[5, 10, 15, 20]", True)]),

            # 2. Tuples (7-10)
            (2, "Q7. Check Element in Tuple", "easy", 15,
             "Given a tuple of integers on the first line and a target integer on the second line, check whether the target exists in the tuple.\n\n"
             "Output Format:\nPrint `Found` or `Not Found`.\n\n"
             "Example Input:\n10 20 30 40\n30\n\nExample Output:\nFound",
             "t = tuple(map(int, input().split()))\ntarget = int(input())\n# Check if target is in t\n",
             [("10 20 30 40\n30", "Found", False), ("10 20 30\n99", "Not Found", True)]),

            (2, "Q8. Tuple Unpacking", "easy", 15,
             "Read 5 integers into a tuple, unpack them into five separate variables `a, b, c, d, e`, and print them separated by commas.\n\n"
             "Example Input:\n10 20 30 40 50\n\nExample Output:\n10, 20, 30, 40, 50",
             "t = tuple(map(int, input().split()))\n# Unpack t into 5 variables and print\n",
             [("10 20 30 40 50", "10, 20, 30, 40, 50", False), ("1 2 3 4 5", "1, 2, 3, 4, 5", True)]),

            (2, "Q9. Count Element Frequency in Tuple", "easy", 15,
             "Read a tuple of integers on line 1 and a target integer on line 2. Count how many times the target appears in the tuple WITHOUT using `.count()`.\n\n"
             "Example Input:\n1 2 2 3 2 4\n2\n\nExample Output:\n3",
             "t = tuple(map(int, input().split()))\ntarget = int(input())\n# Count occurrences without .count()\n",
             [("1 2 2 3 2 4\n2", "3", False), ("5 5 5 1\n5", "3", True)]),

            (2, "Q10. Add Element to an Existing Tuple", "easy", 15,
             "Read a tuple of integers on line 1 and a new integer on line 2. Add the new integer to the tuple (by converting to a list, appending, and converting back to a tuple) and print the updated tuple.\n\n"
             "Example Input:\n10 20 30\n40\n\nExample Output:\n(10, 20, 30, 40)",
             "t = tuple(map(int, input().split()))\nitem = int(input())\n# Convert to list, append, convert back to tuple and print\n",
             [("10 20 30\n40", "(10, 20, 30, 40)", False), ("1 2\n3", "(1, 2, 3)", True)]),

            # 3. Dictionaries (11-16)
            (3, "Q11. Top Scoring Student from Dictionary", "medium", 20,
             "Read 3 student entries (`Name Marks` on each of 3 lines) into a dictionary, and print the name of the student with the highest marks.\n\n"
             "Example Input:\nAarav 85\nPriya 94\nRohan 78\n\nExample Output:\nPriya",
             "students = {}\nfor _ in range(3):\n    name, marks = input().split()\n    students[name] = int(marks)\n# Print the name of the student with highest marks\n",
             [("Aarav 85\nPriya 94\nRohan 78", "Priya", False), ("Neha 99\nAman 90\nRavi 88", "Neha", True)]),

            (3, "Q12. Character Frequency Dictionary", "medium", 20,
             "Read a string from input, count the frequency of each character using a dictionary, and print the dictionary.\n\n"
             "Example Input:\nhello\n\nExample Output:\n{'h': 1, 'e': 1, 'l': 2, 'o': 1}",
             "s = input().strip()\n# Count character frequencies in a dictionary and print it\n",
             [("hello", "{'h': 1, 'e': 1, 'l': 2, 'o': 1}", False), ("aab", "{'a': 2, 'b': 1}", True)]),

            (3, "Q13. Merge Two Dictionaries", "easy", 15,
             "Merge `d1 = {'a': 10, 'b': 20}` and `d2 = {'c': 30, 'd': 40}` into a single new dictionary and print it.\n\n"
             "Output Format:\n`{'a': 10, 'b': 20, 'c': 30, 'd': 40}`",
             "d1 = {'a': 10, 'b': 20}\nd2 = {'c': 30, 'd': 40}\n# Merge d1 and d2 into a new dictionary and print it\n",
             [("", "{'a': 10, 'b': 20, 'c': 30, 'd': 40}", False)]),

            (3, "Q14. Search Key in Dictionary", "easy", 15,
             "Given the dictionary `scores = {'Aman': 88, 'Riya': 95, 'Kabir': 76}`, take a student name as input. If found, print their score; otherwise, print `Not Found`.\n\n"
             "Example Input:\nRiya\n\nExample Output:\n95",
             "scores = {'Aman': 88, 'Riya': 95, 'Kabir': 76}\nkey = input().strip()\n# Check and print value or 'Not Found'\n",
             [("Riya", "95", False), ("Zoya", "Not Found", True)]),

            (3, "Q15. Sum of Dictionary Values", "easy", 15,
             "Read 3 `key value` pairs into a dictionary (where values are integers) and print the sum of all values.\n\n"
             "Example Input:\na 10\nb 20\nc 30\n\nExample Output:\n60",
             "d = {}\nfor _ in range(3):\n    k, v = input().split()\n    d[k] = int(v)\n# Print sum of all dictionary values\n",
             [("a 10\nb 20\nc 30", "60", False), ("x 5\ny 15\nz 25", "45", True)]),

            (3, "Q16. Combine Two Lists into a Dictionary", "easy", 15,
             "Combine `keys = ['name', 'age', 'city']` and `values = ['Aman', 21, 'Delhi']` into a single dictionary using `zip()` or a loop and print it.\n\n"
             "Expected Output:\n`{'name': 'Aman', 'age': 21, 'city': 'Delhi'}`",
             "keys = ['name', 'age', 'city']\nvalues = ['Aman', 21, 'Delhi']\n# Combine into a dictionary and print\n",
             [("", "{'name': 'Aman', 'age': 21, 'city': 'Delhi'}", False)]),

            # 4. Sets (17-20)
            (4, "Q17. Set Union, Intersection & Difference", "easy", 15,
             "For two sets `A = {1, 2, 3, 4}` and `B = {3, 4, 5, 6}`, print their sorted Union, Intersection, and Difference `(A - B)` as lists on separate lines.\n\n"
             "Expected Output:\nUnion: [1, 2, 3, 4, 5, 6]\nIntersection: [3, 4]\nDifference: [1, 2]",
             "A = {1, 2, 3, 4}\nB = {3, 4, 5, 6}\n# Print sorted Union, Intersection, and Difference\n",
             [("", "Union: [1, 2, 3, 4, 5, 6]\nIntersection: [3, 4]\nDifference: [1, 2]", False)]),

            (4, "Q18. Unique Elements from List Using Set", "easy", 15,
             "Read space-separated integers into a list, use a `set` to remove duplicates, convert back to a sorted list, and print it.\n\n"
             "Example Input:\n4 2 4 1 2 3\n\nExample Output:\n[1, 2, 3, 4]",
             "nums = list(map(int, input().split()))\n# Use set() and sorted() to print unique elements\n",
             [("4 2 4 1 2 3", "[1, 2, 3, 4]", False), ("9 9 5 1", "[1, 5, 9]", True)]),

            (4, "Q19. Check Subset", "easy", 15,
             "Check whether `s1 = {1, 2}` is a subset of `s2 = {1, 2, 3, 4}` and print `True` or `False`.\n\n"
             "Expected Output:\nTrue",
             "s1 = {1, 2}\ns2 = {1, 2, 3, 4}\n# Print whether s1 is a subset of s2\n",
             [("", "True", False)]),

            (4, "Q20. Common Characters Between Two Strings", "medium", 20,
             "Read two strings on separate lines, use sets to find their common characters, and print them as a sorted list.\n\n"
             "Example Input:\npython\npytorch\n\nExample Output:\n['h', 'o', 'p', 't', 'y']",
             "s1 = input().strip()\ns2 = input().strip()\n# Find common characters using sets and print sorted list\n",
             [("python\npytorch", "['h', 'o', 'p', 't', 'y']", False), ("apple\npear", "['a', 'e', 'p']", True)]),

            # 5. List Comprehensions (21-24)
            (5, "Q21. Even Numbers 1 to 20 (List Comprehension)", "easy", 15,
             "Use a single-line list comprehension to create and print a list of all even numbers from 1 to 20 (inclusive).\n\n"
             "Expected Output:\n[2, 4, 6, 8, 10, 12, 14, 16, 18, 20]",
             "# Use list comprehension to generate even numbers from 1 to 20\n",
             [("", "[2, 4, 6, 8, 10, 12, 14, 16, 18, 20]", False)]),

            (5, "Q22. Cubes of Numbers 1 to 10 (List Comprehension)", "easy", 15,
             "Use list comprehension to generate and print a list of cubes of numbers from 1 to 10.\n\n"
             "Expected Output:\n[1, 8, 27, 64, 125, 216, 343, 512, 729, 1000]",
             "# Use list comprehension for cubes from 1 to 10\n",
             [("", "[1, 8, 27, 64, 125, 216, 343, 512, 729, 1000]", False)]),

            (5, "Q23. Filter Words Longer Than 4 Characters", "easy", 15,
             "From `words = ['apple', 'bat', 'mango', 'cat', 'grapes']`, use list comprehension to create and print a new list containing only words with length greater than 4.\n\n"
             "Expected Output:\n['apple', 'mango', 'grapes']",
             "words = ['apple', 'bat', 'mango', 'cat', 'grapes']\n# Filter words with len > 4 using list comprehension\n",
             [("", "['apple', 'mango', 'grapes']", False)]),

            (5, "Q24. Filter Positive Numbers (List Comprehension)", "easy", 15,
             "From `nums = [-5, 3, -1, 8, 0, -2, 7]`, use list comprehension to create and print a new list containing only positive numbers (`> 0`).\n\n"
             "Expected Output:\n[3, 8, 7]",
             "nums = [-5, 3, -1, 8, 0, -2, 7]\n# Filter positive numbers using list comprehension\n",
             [("", "[3, 8, 7]", False)]),

            # 6. String Manipulation (25-27)
            (6, "Q25. Palindrome String Checker", "easy", 15,
             "Take a string as input from the user and check whether it is a Palindrome (reads the same forwards and backwards, ignoring case).\n\n"
             "Output Format:\nPrint `Palindrome` or `Not Palindrome`.\n\n"
             "Example Input:\nmadam\n\nExample Output:\nPalindrome",
             "s = input().strip()\n# Check palindrome\n",
             [("madam", "Palindrome", False), ("python", "Not Palindrome", True)]),

            (6, "Q26. Count Vowels and Consonants", "medium", 20,
             "Write a Python program that reads a sentence and counts the total number of vowels (`a, e, i, o, u`) and consonants (alphabetic characters that are not vowels).\n\n"
             "Output Format:\n`Vowels: <v>`\n`Consonants: <c>`\n\n"
             "Example Input:\nHello World\n\nExample Output:\nVowels: 3\nConsonants: 7",
             "s = input()\n# Count vowels and consonants (ignore spaces/punctuation)\n",
             [("Hello World", "Vowels: 3\nConsonants: 7", False), ("Python", "Vowels: 1\nConsonants: 5", True)]),

            (6, "Q27. Clean, Title-Case & Hyphenate String", "easy", 15,
             "Given the string `'  hello python world  '`, remove leading/trailing spaces, convert all words to Title Case, and replace spaces with hyphens (`-`) to produce `Hello-Python-World`.\n\n"
             "Expected Output:\nHello-Python-World",
             "s = '  hello python world  '\n# Clean, title-case, and replace spaces with hyphens\n",
             [("", "Hello-Python-World", False)]),

            # 7. File Handling (28-30)
            (7, "Q28. Write and Verify a Text File (intro.txt)", "easy", 20,
             "Write a Python program that creates a text file named `intro.txt`, writes 3 lines (Name, Course, City) read from input, and then reads the file back and prints its contents.\n\n"
             "Example Input:\nAarav\nPython\nJaipur\n\nExample Output:\nAarav\nPython\nJaipur",
             "name = input()\ncourse = input()\ncity = input()\n# Write to intro.txt using 'with open', then read and print\n",
             [("Aarav\nPython\nJaipur", "Aarav\nPython\nJaipur", False)]),

            (7, "Q29. Count Lines and Words in a Text File", "medium", 25,
             "Read 2 lines from input, write them to `intro.txt`, then open `intro.txt` in read mode and count and print the total number of lines and words.\n\n"
             "Example Input:\nHello Python\nData Structures\n\nExample Output:\nLines: 2\nWords: 4",
             "line1 = input()\nline2 = input()\nwith open('intro.txt', 'w') as f:\n    f.write(line1 + '\\n' + line2 + '\\n')\n# Read intro.txt and print Lines and Words count\n",
             [("Hello Python\nData Structures", "Lines: 2\nWords: 4", False)]),

            (7, "Q30. Write and Read a CSV File (students.csv)", "medium", 25,
             "Using Python's `csv` module, create `students.csv` with header `['Name', 'Roll_No', 'Marks']` and 3 student rows: `['Aarav', 101, 92]`, `['Priya', 102, 88]`, `['Rohan', 103, 95]`. Then read `students.csv` and print each row.\n\n"
             "Expected Output:\n['Name', 'Roll_No', 'Marks']\n['Aarav', '101', '92']\n['Priya', '102', '88']\n['Rohan', '103', '95']",
             "import csv\n# Write students.csv with newline='' and then read and print each row\n",
             [("", "['Name', 'Roll_No', 'Marks']\n['Aarav', '101', '92']\n['Priya', '102', '88']\n['Rohan', '103', '95']", False)]),
        ]

        for t_order, title, diff, marks, stmt, starter, cases in coding_data:
            cq = CodingQuestion.objects.create(
                unit=unit2,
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

        from django.core.management import call_command
        call_command('expand_coding_test_cases')

        self.stdout.write(self.style.SUCCESS(
            f'Imported Unit 2: {Notes.objects.filter(topic__unit=unit2).count()} notes, '
            f'{Question.objects.filter(unit=unit2).count()} questions, '
            f'{CodingQuestion.objects.filter(unit=unit2).count()} coding challenges!'
        ))
