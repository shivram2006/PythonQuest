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
    tokens = re.findall(r'[A-Za-z0-9_+#=<>!]+', text.lower())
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


def _guess_topic_index(text: str) -> int:
    t = text.lower()
    if any(k in t for k in ('function', 'scope', 'global', 'local', 'return', 'parameter', 'argument', 'def ')):
        return 7
    if any(k in t for k in ('loop', 'for ', 'while ', 'range(', 'break', 'continue', 'pass', 'infinite')):
        return 6
    if any(k in t for k in ('if ', 'if-', 'elif', 'else', 'control flow', 'nested if', 'operator', '==')):
        return 5
    if any(k in t for k in ('input(', 'print(', 'input/output', 'output')):
        return 4
    if any(k in t for k in ('data type', 'typecast', 'int', 'float', 'string', 'str', 'boolean', 'bool', 'type(', 'conversion')):
        return 3
    if any(k in t for k in ('variable', 'naming', 'case-sensitive', 'identifier', '=')):
        return 2
    return 1


class Command(BaseCommand):
    help = 'Import Unit 1 Notes, 50 Theory Questions, and 30 Descriptive Coding Questions.'

    @transaction.atomic
    def handle(self, *args, **options):
        unit1 = Unit.objects.get(number=1)
        topics = {t.order: t for t in Topic.objects.filter(unit=unit1).order_by('order')}

        # Replace existing Unit 1 notes, theory questions (keep non-Unit-1 intact), and Unit 1 coding questions
        Notes.objects.filter(topic__unit=unit1).delete()
        Question.objects.filter(unit=unit1).exclude(question_type='mcq').delete()
        CodingQuestion.objects.filter(unit=unit1).delete()

        # =========================================================================
        # 1. UNIT 1 NOTES
        # =========================================================================
        notes_data = [
            (1, '1. Introduction to Python, Syntax & Indentation', """1.1 What is Python?
Python is a high-level, general-purpose programming language designed to be readable and comparatively easy to learn. We write instructions in Python, and the Python interpreter executes those instructions.

Why is Python popular?
• Simple and readable syntax.
• Large collection of built-in features and external libraries.
• Used in web development (Django, Flask), data analysis (Pandas, NumPy), visualisation (Matplotlib, Seaborn), AI/ML (scikit-learn, PyTorch), automation, and scientific computing.
• Cross-platform: works on Windows, macOS, and Linux.

1.2 Python Syntax & First Program
Syntax means the rules for writing valid instructions in Python (keywords, variable names, brackets, colons, and indentation).

Example:
print("Welcome to Python")
print("I am learning programming.")

Output:
Welcome to Python
I am learning programming.

1.3 Case Sensitivity & Comments
• Python is case-sensitive: `name`, `Name`, and `NAME` are different identifiers.
• A comment is a note for humans that Python ignores during execution. Single-line comments start with `#`.

# This program displays a message
print("Good morning")

1.4 Indentation & Colon (:)
Indentation means the spaces at the beginning of a line (commonly 4 spaces). Python uses indentation to define a block of code inside `if`, `elif`, `else`, `for`, `while`, and `def`. A colon (`:`) ends the header line before an indented block.

age = 20
if age >= 18:
    print("You are an adult")
    print("You can apply")
print("Program finished")

Important: Incorrect indentation causes an IndentationError or changes the program's meaning.

1.5 Common Beginner Errors
• SyntaxError: Missing colon, bracket, or quote.
• IndentationError: Inconsistent or missing spaces in a code block.
• NameError: Using an undefined variable or wrong case.
• TypeError: Incompatible types (e.g., adding a string and an integer without conversion).
• ValueError: Valid type but invalid value (e.g., `int("hello")`).
• ZeroDivisionError: Dividing a number by zero."""),

            (2, '2. Variables & Operators', """2.1 What is a Variable?
A variable is a name that refers to a value stored by a program. The `=` operator assigns a value to a variable.

name = "Riya"
age = 19
marks = 85.5

Updating variables:
score = 10
score = 25  # Replaces the value referred to by score

2.2 Rules for Naming Variables
• May contain letters, digits, and underscore (`_`).
• Must NOT begin with a digit (e.g., `2marks` is invalid).
• Spaces and hyphens (`-`) are NOT allowed.
• Python keywords (`if`, `for`, `while`, `class`) cannot be used as variable names.
• Variable names are case-sensitive (`age` != `Age`).

2.3 Multiple Assignment & `=` vs `==`
a, b, c = 10, 20, 30
x = y = z = 100

Remember: `=` is assignment, whereas `==` is equality comparison (`True`/`False`).

2.4 Operators (Arithmetic, Comparison, Logical, Assignment)
Arithmetic Operators:
• `+` (Addition), `-` (Subtraction), `*` (Multiplication), `/` (Division)
• `//` (Floor division: `10 // 3` -> `3`)
• `%` (Modulus / Remainder: `10 % 3` -> `1`)
• `**` (Power: `2 ** 3` -> `8`)

Comparison Operators: `==`, `!=`, `>`, `<`, `>=`, `<=` (return `True` or `False`).
Logical Operators: `and` (both True), `or` (at least one True), `not` (reverses Boolean).
Assignment Shorthands: `x += 5`, `x -= 2`, `x *= 2`."""),

            (3, '3. Data Types & Typecasting', """3.1 Built-in Data Types
• `int`: Whole numbers without decimals (e.g., `25`, `-8`, `0`).
• `float`: Numbers with a decimal point (e.g., `125.75`, `-2.5`).
• `str`: Sequence of characters inside quotes (`"Shivam"`, `'Jaipur'`). Indexing starts at 0 (`word[0]`, `word[-1]`).
• `bool`: Logical values `True` or `False`.
• `None`: Represents absence of a value (`NoneType`).
• Collections preview: `list` (mutable), `tuple` (immutable), `dict` (key-value), `set` (unique items).

Check any type using `type(value)`.

3.2 Mutable vs Immutable
• Mutable (changeable in place): `list`, `dict`, `set`.
• Immutable (cannot be changed in place): `int`, `float`, `bool`, `str`, `tuple`.

3.3 Typecasting (Type Conversion)
Converting a value from one data type to another:
• `int("25")` -> `25`
• `float("12.5")` -> `12.5`
• `str(100)` -> `"100"`
• `bool(1)` -> `True` (`bool(0)`, `bool("")`, `bool(None)` are `False`)

Implicit vs Explicit Conversion:
• Implicit: Python automatically promotes `5 + 2.0` to `7.0` (`float`).
• Explicit: Programmer converts using `int()`, `float()`, `str()`.

Important Note: `int("45.6")` raises a `ValueError`. Use `int(float("45.6"))` -> `45` (truncates decimal part)."""),

            (4, '4. Input and Output Operations', """4.1 Output using print()
Displays text, variables, and expressions on the screen.
• `sep` parameter controls the separator: `print("2026", "12", "02", sep="-")` -> `2026-12-02`
• `end` parameter controls line ending: `print("Hello", end=" ")`
• Formatted f-strings: `print(f"{name} scored {marks} marks.")`

4.2 Input using input()
`input()` pauses the program and returns user input as a `str` (string) by default.

name = input("Enter your name: ")
print("Welcome", name)

4.3 Numeric & Multiple Inputs
Always typecast `input()` before arithmetic:
age = int(input("Enter your age: "))
price = float(input("Enter price: "))

Multiple space-separated inputs:
a, b = map(int, input("Enter two numbers: ").split())
print("Sum =", a + b)"""),

            (5, '5. Control Flow: if, elif and else', """5.1 Decision Making
Control flow determines the order in which statements execute.

• `if` statement: executes its indented block when the condition is True.
• `if-else`: chooses between two paths.

number = int(input("Enter a number: "))
if number % 2 == 0:
    print("Even number")
else:
    print("Odd number")

5.2 The if-elif-else Ladder
Checks conditions from top to bottom and runs the first matching branch:

marks = int(input("Enter marks: "))
if marks >= 90:
    print("Grade A")
elif marks >= 75:
    print("Grade B")
elif marks >= 60:
    print("Grade C")
elif marks >= 40:
    print("Grade D")
else:
    print("Fail")

5.3 Nested if & Combined Conditions
• Nested if: an `if` placed inside another `if` or `else` block.
• Combined conditions: `if age >= 18 and has_license:`.

Practical Tip (Slab Calculation): For electricity bills, calculate each slab separately rather than multiplying all units by the highest slab rate."""),

            (6, '6. Loops: for and while', """6.1 for Loop & range()
Used to iterate over a sequence or a range of numbers.

• `range(5)` -> `0, 1, 2, 3, 4`
• `range(1, 6)` -> `1, 2, 3, 4, 5`
• `range(2, 11, 2)` -> `2, 4, 6, 8, 10`
• `range(5, 0, -1)` -> `5, 4, 3, 2, 1`

Example (Sum 1 to 5):
total = 0
for i in range(1, 6):
    total = total + i
print("Sum =", total)

6.2 while Loop
Repeats as long as the condition remains True. Always update the loop variable to avoid an infinite loop.

i = 1
while i <= 5:
    print(i)
    i = i + 1

6.3 Loop Control Statements
• `break`: immediately exits the nearest loop.
• `continue`: skips the remaining code in the current iteration and moves to the next iteration.
• `pass`: placeholder that does nothing.

6.4 Nested Loops
A loop inside another loop (useful for star patterns and 2D grids):
for i in range(1, 5):
    for j in range(i):
        print("*", end=" ")
    print()"""),

            (7, '7. Functions and Scope', """7.1 Defining & Calling Functions
A function is a reusable block of code defined using `def`.

def greet(name):
    print("Hello", name)

greet("Ravi")

• Parameters: variable names in the function definition (`name`).
• Arguments: actual values passed when calling (`"Ravi"`).

7.2 return vs print()
• `print()` displays output on the screen.
• `return` sends a result back to the caller so it can be stored or reused.

def add(a, b):
    return a + b

result = add(10, 20)

7.3 Default & Keyword Arguments
• Default parameter: `def welcome(name="Student"):`
• Keyword arguments: `student(age=20, name="Riya")`

7.4 Variable Scope (Local vs Global)
• Local variable: created inside a function; accessible only inside that function.
• Global variable: defined outside functions; can be read inside functions.
• `global` keyword: needed inside a function only if you must reassign a global variable (`global count`)."""),
        ]

        for topic_order, title, content in notes_data:
            Notes.objects.create(
                topic=topics[topic_order],
                title=title,
                note_type='text',
                content_text=content,
                allow_download=True,
                is_published=True,
                order=1,
            )

        # =========================================================================
        # 2. UNIT 1 — 50 THEORY QUESTIONS
        # =========================================================================
        theory_raw = [
            # Level 1 (1-20)
            ("easy", "definition", "What is Python?", "Python is a high-level, general-purpose programming language. It has a readable syntax and is used to develop software, websites, automation scripts and data-related applications."),
            ("easy", "explain_concept", "Why is Python called a high-level language?", "Python is called a high-level language because its syntax is closer to human-readable language than machine code. Programmers do not need to write low-level machine instructions for ordinary tasks."),
            ("easy", "short_answer", "Write any four features of Python.", "Four features are: (1) simple and readable syntax, (2) interpreted execution model, (3) support for multiple programming styles, and (4) a large collection of built-in modules and external libraries."),
            ("easy", "short_answer", "Mention any five applications of Python.", "Python is used in web development, automation, data analysis, artificial intelligence and scientific computing."),
            ("easy", "definition", "What is a Python interpreter?", "A Python interpreter is software that runs Python code. It reads the program and carries out the instructions so that the program produces the required result."),
            ("easy", "definition", "What is a Python statement?", "A statement is an instruction written in Python. For example, x = 10 assigns a value to a variable, and print(x) displays that value."),
            ("easy", "definition", "What is Python syntax?", "Syntax means the rules for writing valid Python code. These rules include correct use of keywords, variable names, brackets, colons and indentation."),
            ("easy", "definition", "What is indentation in Python?", "Indentation means spaces at the beginning of a line. Python uses indentation to identify a block of code, such as the statements inside an if condition, loop or function."),
            ("easy", "explain_concept", "Why is indentation important in Python?", "Indentation tells Python which statements belong to a particular block. Incorrect indentation can cause an IndentationError or change the logical structure of a program."),
            ("easy", "short_answer", "What is a comment? How is a single-line comment written?", "A comment is a note for the programmer that is not executed as a normal program statement. A single-line comment begins with the # symbol. Example: # This is a comment."),
            ("easy", "definition", "What is a variable?", "A variable is a name that refers to a value used by a program. Example: age = 20 creates the variable name age and assigns the value 20 to it."),
            ("easy", "short_answer", "Write any four rules for naming Python variables.", "A variable name must not start with a digit; it must not contain spaces; it may contain letters, digits and underscores; and it must not be a reserved Python keyword."),
            ("easy", "definition", "What does case-sensitive mean in Python?", "Case-sensitive means uppercase and lowercase letters are treated differently. For example, name, Name and NAME are three different identifiers."),
            ("easy", "definition", "What is a data type?", "A data type identifies the kind of value stored or used in a program. Examples include integer, float, string and Boolean."),
            ("easy", "difference_between", "What is the difference between int and float?", "The int type represents whole numbers such as 12 and -5. The float type represents numbers with a decimal part, such as 12.5 and -3.75."),
            ("easy", "definition", "What is a string in Python?", "A string (str) is a sequence of characters used to represent text. It is written inside single quotes, double quotes or triple quotes. Example: city = 'Jaipur'."),
            ("easy", "definition", "What is a Boolean data type?", "The Boolean (bool) data type represents one of two logical values: True or False. It is commonly used in conditions and decision-making."),
            ("easy", "short_answer", "What is the use of the type() function?", "The type() function tells us the data type of a value or variable. For example, type(25) returns the integer type."),
            ("easy", "definition", "What is typecasting?", "Typecasting is the process of converting a value from one data type to another. For example, int('25') converts the string '25' into the integer 25."),
            ("easy", "short_answer", "What is the use of input() and print()?", "input() takes information entered by the user, while print() displays information on the screen. By default, input() returns the entered value as a string."),
            # Level 2 (21-40)
            ("medium", "difference_between", "Explain the difference between syntax and indentation.", "Syntax refers to all the rules used to write valid Python instructions. Indentation is one specific part of Python syntax that uses leading spaces to define code blocks."),
            ("medium", "difference_between", "Differentiate between = and == in Python.", "= is the assignment operator; it assigns a value to a variable. == is the equality comparison operator; it checks whether two values are equal and returns True or False."),
            ("medium", "explain_concept", "Explain implicit and explicit type conversion.", "Implicit conversion is performed automatically by Python in certain expressions, such as combining an integer and a float. Explicit conversion is requested by the programmer using functions such as int(), float() or str()."),
            ("medium", "explain_concept", "Why does input() usually need typecasting for mathematical calculations?", "Because input() returns the entered data as a string. If a user enters 10, Python receives the text '10'. Convert it using int() or float() before performing numeric calculations."),
            ("medium", "output_based", "What happens when we use int('12.5')?", "It raises a ValueError because the text '12.5' is not a valid integer representation. One way to convert it is int(float('12.5')), which produces 12 by removing the decimal part."),
            ("medium", "difference_between", "Explain the difference between print() and return.", "print() displays information on the screen. return sends a result from a function back to the code that called it. A returned value can be stored or used in another calculation."),
            ("medium", "short_answer", "What are arithmetic operators? Give examples.", "Arithmetic operators perform mathematical calculations. Examples are + for addition, - for subtraction, * for multiplication, / for division, % for remainder, // for floor division and ** for power."),
            ("medium", "short_answer", "What are comparison operators? Name the common comparison operators.", "Comparison operators compare two values and produce a Boolean result. Common operators are ==, !=, >, <, >= and <=."),
            ("medium", "explain_concept", "Explain the logical operators and, or and not.", "and returns True when both conditions are True. or returns True when at least one condition is True. not reverses a Boolean result: True becomes False and False becomes True."),
            ("medium", "definition", "What is control flow in Python?", "Control flow is the order in which program statements are executed. Decision statements and loops allow a program to choose different paths or repeat a block of code."),
            ("medium", "explain_concept", "Explain the working of an if statement.", "An if statement checks a condition. If the condition is True, Python executes the indented block under it. If it is False, that block is skipped."),
            ("medium", "difference_between", "Differentiate between if-else and if-elif-else.", "if-else selects between two possible paths. if-elif-else checks multiple conditions in order and executes the first block whose condition is True; the else block runs if none is True."),
            ("medium", "definition", "What is a nested if statement?", "A nested if is an if statement placed inside another if or else block. It is used when a second decision must be made after the first condition is satisfied."),
            ("medium", "explain_concept", "What is a loop? Why is it used?", "A loop repeats a block of statements. It reduces repeated code and is useful for tasks such as displaying a sequence of numbers, calculating totals and processing items."),
            ("medium", "difference_between", "Differentiate between for and while loops.", "A for loop is commonly used to iterate over a sequence or a range of values. A while loop repeats as long as its condition remains True; the programmer must ensure that the condition can eventually become False."),
            ("medium", "short_answer", "What is the use of range() in a for loop?", "range() generates a sequence of integers. Its stop value is excluded. For example, range(1, 5) generates 1, 2, 3 and 4."),
            ("medium", "explain_concept", "Explain break and continue statements.", "break immediately terminates the nearest loop. continue skips the remaining statements in the current iteration and moves to the next iteration."),
            ("medium", "explain_concept", "What is an infinite loop? How can it be avoided in a while loop?", "An infinite loop is a loop that does not stop because its condition never becomes False. It can be avoided by updating the variable used in the condition and checking that the condition will eventually become False."),
            ("medium", "short_answer", "What is a function? State two advantages of using functions.", "A function is a reusable block of code designed to perform a task. Functions improve code reuse and organisation, and they make programs easier to test, debug and maintain."),
            ("medium", "difference_between", "What are parameters and arguments in a function?", "Parameters are the variable names written in a function definition. Arguments are the actual values supplied when the function is called. In def greet(name):, name is a parameter; in greet('Aman'), 'Aman' is an argument."),
            # Level 3 (41-50)
            ("hard", "descriptive", "Explain local and global variables with examples.", "A local variable is created inside a function and is normally accessible only within that function. A global variable is defined outside functions and can generally be read inside them. Example: x = 10 is global; a variable y created inside def show(): is local to that function."),
            ("hard", "explain_concept", "What is the purpose of the global keyword?", "The global keyword tells Python that a name used inside a function refers to a global variable. It is needed when the function must reassign that global variable. Example: global count inside a function."),
            ("hard", "explain_concept", "What is variable scope, and why is it important?", "Scope is the region of a program where a variable name can be accessed. Understanding scope helps prevent naming conflicts and explains why a variable created inside a function may not be available outside it."),
            ("hard", "difference_between", "Explain the difference between a function parameter with a default value and a required parameter.", "A required parameter must normally receive an argument when the function is called. A parameter with a default value can use that value when the caller does not supply an argument. Example: def greet(name='Student'):."),
            ("hard", "explain_concept", "Why is return useful when designing reusable functions?", "return allows a function to provide a result to the calling code. The caller can store that result, display it, or use it in another expression. This separates calculation from display and makes the function more reusable."),
            ("hard", "explain_concept", "How does Python decide which block to execute in an if-elif-else ladder?", "Python checks the conditions from top to bottom. It executes the first block whose condition evaluates to True and skips the remaining branches. If no condition is True, the else block executes, if present."),
            ("hard", "difference_between", "Explain the difference between break, continue and pass.", "break exits the nearest loop. continue skips the rest of the current iteration and proceeds to the next one. pass performs no action and is used as a placeholder where a statement is syntactically required."),
            ("hard", "descriptive", "Why can a while loop become an infinite loop? Explain with an example.", "A while loop can become infinite if the condition always remains True. For example, i = 1; while i <= 5: print(i) never changes i, so the condition remains True. Updating i inside the loop prevents this in the intended counting example."),
            ("hard", "descriptive", "How can input validation improve a Python program?", "Input validation checks whether user-entered data is suitable before the program uses it. For example, a program can check that a number of units is not negative and handle invalid text instead of allowing the program to fail unexpectedly."),
            ("hard", "descriptive", "Describe how functions, conditions and loops can work together in a real-world program.", "A function can organise a task, a condition can select what should happen, and a loop can repeat the task. For example, a billing function can use if-elif-else to apply the correct price slab and a loop can process multiple customers."),
        ]

        marks_by_diff = {'easy': 5, 'medium': 8, 'hard': 10}
        for diff, q_type, q_text, ideal_ans in theory_raw:
            t_idx = _guess_topic_index(q_text + ' ' + ideal_ans)
            q = Question.objects.create(
                unit=unit1,
                topic=topics[t_idx],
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
        # 3. UNIT 1 — 30 DESCRIPTIVE CODING QUESTIONS WITH TEST CASES
        # =========================================================================
        coding_data = [
            # LEVEL 1 (1-10)
            (1, "Q1. Display a Welcome Message", "easy", 10,
             "Write a Python program that displays the exact two-line welcome message below.\n\n"
             "Task:\nPrint the following two lines using print() statements:\n"
             "Line 1: Welcome to Python Programming\n"
             "Line 2: I am learning Python.\n\n"
             "Input Format:\nNo input is required.\n\n"
             "Output Format:\nTwo lines of text matching the exact spelling, capitalization, and punctuation.",
             "# Print the two-line welcome message\n",
             [("", "Welcome to Python Programming\nI am learning Python.", False)]),

            (1, "Q2. Print Personal Details", "easy", 10,
             "Write a Python program that stores your name, age, city, and college name in four separate variables and displays each detail on a new line.\n\n"
             "Task:\n1. Read name, age, city, and college from input (or assign variables if testing).\n"
             "2. Print them in the exact format shown in the example.\n\n"
             "Input Format:\nFour lines: Name (str), Age (int), City (str), College Name (str).\n\n"
             "Example Input:\nAarav\n19\nJaipur\nABC College\n\n"
             "Example Output:\nName: Aarav\nAge: 19\nCity: Jaipur\nCollege: ABC College",
             "name = input()\nage = input()\ncity = input()\ncollege = input()\n# Display the details below\n",
             [("Aarav\n19\nJaipur\nABC College", "Name: Aarav\nAge: 19\nCity: Jaipur\nCollege: ABC College", False),
              ("Riya\n20\nDelhi\nXYZ University", "Name: Riya\nAge: 20\nCity: Delhi\nCollege: XYZ University", True)]),

            (4, "Q3. Add Two Numbers", "easy", 10,
             "Write a Python program that takes two integer numbers from the user, adds them together, and displays their sum.\n\n"
             "Input Format:\nTwo integers on separate lines.\n\n"
             "Output Format:\nA single integer representing the sum of the two numbers.\n\n"
             "Example Input:\n12\n8\n\n"
             "Example Output:\n20",
             "a = int(input())\nb = int(input())\n# Print their sum\n",
             [("12\n8", "20", False), ("-5\n15", "10", True)]),

            (4, "Q4. Basic Arithmetic Operations", "easy", 15,
             "Write a Python program that takes two numbers (integers or floats) from the user and displays their addition, subtraction, multiplication, and division.\n"
             "Before performing division, check if the second number is zero; if it is zero, print 'Cannot divide by zero' instead of dividing.\n\n"
             "Input Format:\nTwo numbers on separate lines.\n\n"
             "Output Format:\nFour lines showing Sum, Difference, Product, and Division (rounded to 2 decimal places or 'Cannot divide by zero').\n\n"
             "Example Input:\n10\n2\n\n"
             "Example Output:\nSum: 12\nDifference: 8\nProduct: 20\nDivision: 5.0",
             "a = int(input())\nb = int(input())\n# Perform arithmetic operations and check for division by zero\n",
             [("10\n2", "Sum: 12\nDifference: 8\nProduct: 20\nDivision: 5.0", False),
              ("10\n0", "Sum: 10\nDifference: 10\nProduct: 0\nCannot divide by zero", True)]),

            (2, "Q5. Area and Perimeter of a Rectangle", "easy", 15,
             "Write a Python program that takes the length and breadth of a rectangle as input, then calculates and displays its area and perimeter.\n\n"
             "Formulas:\n• Area = length × breadth\n• Perimeter = 2 × (length + breadth)\n\n"
             "Input Format:\nTwo integers (length and breadth) on separate lines.\n\n"
             "Example Input:\n5\n3\n\n"
             "Example Output:\nArea: 15\nPerimeter: 16",
             "length = int(input())\nbreadth = int(input())\n# Calculate and print Area and Perimeter\n",
             [("5\n3", "Area: 15\nPerimeter: 16", False), ("10\n4", "Area: 40\nPerimeter: 28", True)]),

            (3, "Q6. Convert Celsius to Fahrenheit", "easy", 15,
             "Write a Python program that reads a temperature in Celsius from the user and converts it into Fahrenheit.\n\n"
             "Formula: F = (C × 9/5) + 32\n\n"
             "Input Format:\nA single number representing temperature in Celsius.\n\n"
             "Output Format:\nTemperature in Fahrenheit.\n\n"
             "Example Input:\n0\n\n"
             "Example Output:\n32.0",
             "c = float(input())\n# Convert Celsius to Fahrenheit and print result\n",
             [("0", "32.0", False), ("100", "212.0", True)]),

            (2, "Q7. Swap Two Variables", "easy", 15,
             "Write a Python program that reads two values from the user, swaps their values using a third temporary variable, and displays the values before and after swapping.\n\n"
             "Input Format:\nTwo values on separate lines.\n\n"
             "Example Input:\n10\n20\n\n"
             "Example Output:\nBefore: 10 20\nAfter: 20 10",
             "a = input()\nb = input()\n# Print Before, swap using a third variable, and print After\n",
             [("10\n20", "Before: 10 20\nAfter: 20 10", False), ("hello\nworld", "Before: hello world\nAfter: world hello", True)]),

            (2, "Q8. Calculate Simple Interest", "easy", 15,
             "Write a Python program that takes Principal (P), Rate of Interest (R), and Time in years (T) from the user and calculates Simple Interest.\n\n"
             "Formula: SI = (Principal × Rate × Time) / 100\n\n"
             "Input Format:\nThree numbers (P, R, T) on separate lines.\n\n"
             "Example Input:\n1000\n5\n2\n\n"
             "Example Output:\n100.0",
             "p = float(input())\nr = float(input())\nt = float(input())\n# Calculate and print Simple Interest\n",
             [("1000\n5\n2", "100.0", False), ("2000\n10\n3", "600.0", True)]),

            (3, "Q9. Find the Average of Three Numbers", "easy", 15,
             "Write a Python program that takes three numbers as input and calculates and displays their arithmetic average.\n\n"
             "Input Format:\nThree numbers on separate lines.\n\n"
             "Example Input:\n10\n20\n30\n\n"
             "Example Output:\n20.0",
             "a = float(input())\nb = float(input())\nc = float(input())\n# Print average\n",
             [("10\n20\n30", "20.0", False), ("5\n10\n15", "10.0", True)]),

            (3, "Q10. Convert Minutes into Hours and Minutes", "easy", 15,
             "Write a Python program that takes a total number of minutes as an integer and converts it into hours and remaining minutes.\n\n"
             "Hint: Use floor division (`//`) for hours and modulus (`%`) for remaining minutes.\n\n"
             "Example Input:\n135\n\n"
             "Example Output:\n2 hours and 15 minutes",
             "total_minutes = int(input())\n# Convert and print in '<H> hours and <M> minutes' format\n",
             [("135", "2 hours and 15 minutes", False), ("75", "1 hours and 15 minutes", True)]),

            # LEVEL 2 (11-20)
            (5, "Q11. Even or Odd", "easy", 15,
             "Write a Python program that takes an integer from the user and checks whether it is even or odd using the modulus operator (`%`).\n\n"
             "Output Format:\nPrint 'Even' if divisible by 2, otherwise print 'Odd'.\n\n"
             "Example Input:\n14\n\n"
             "Example Output:\nEven",
             "n = int(input())\n# Check if n is Even or Odd\n",
             [("14", "Even", False), ("9", "Odd", True)]),

            (5, "Q12. Positive, Negative or Zero", "easy", 15,
             "Write a Python program that takes a number as input and determines whether it is Positive, Negative, or Zero using `if-elif-else`.\n\n"
             "Output Format:\nPrint 'Positive', 'Negative', or 'Zero'.\n\n"
             "Example Input:\n-7\n\n"
             "Example Output:\nNegative",
             "n = float(input())\n# Check Positive, Negative, or Zero\n",
             [("-7", "Negative", False), ("0", "Zero", True), ("12", "Positive", True)]),

            (5, "Q13. Greatest of Two Numbers", "easy", 15,
             "Write a Python program that takes two integers from the user and displays the greater number. If both numbers are equal, display 'Both are equal'.\n\n"
             "Example Input:\n15\n25\n\n"
             "Example Output:\n25",
             "a = int(input())\nb = int(input())\n# Compare a and b\n",
             [("15\n25", "25", False), ("10\n10", "Both are equal", True)]),

            (5, "Q14. Greatest of Three Numbers", "easy", 20,
             "Write a Python program that takes three integers as input and displays the greatest among them using `if-elif-else`.\n\n"
             "Example Input:\n12\n45\n23\n\n"
             "Example Output:\n45",
             "a = int(input())\nb = int(input())\nc = int(input())\n# Find and print the greatest number\n",
             [("12\n45\n23", "45", False), ("99\n10\n5", "99", True)]),

            (5, "Q15. Check Voting Eligibility", "easy", 15,
             "Write a Python program that takes the age of a person as input. If the age is 18 or above, print 'Eligible to vote'; otherwise, print 'Not eligible to vote'.\n\n"
             "Example Input:\n19\n\n"
             "Example Output:\nEligible to vote",
             "age = int(input())\n# Check voting eligibility\n",
             [("19", "Eligible to vote", False), ("16", "Not eligible to vote", True)]),

            (5, "Q16. Check Divisibility by 5 and 11", "easy", 15,
             "Write a Python program that takes an integer and checks whether it is divisible by BOTH 5 and 11.\n\n"
             "Output Format:\nPrint 'Divisible by 5 and 11' if true, otherwise 'Not divisible by 5 and 11'.\n\n"
             "Example Input:\n55\n\n"
             "Example Output:\nDivisible by 5 and 11",
             "n = int(input())\n# Check divisibility by both 5 and 11\n",
             [("55", "Divisible by 5 and 11", False), ("25", "Not divisible by 5 and 11", True)]),

            (5, "Q17. Calculate Student Grade", "medium", 20,
             "Write a Python program that takes marks out of 100 as input and prints the grade according to these rules:\n"
             "• Below 0 or above 100: Invalid marks\n"
             "• 90–100: A\n• 75–89: B\n• 60–74: C\n• 40–59: D\n• Below 40: Fail\n\n"
             "Example Input:\n82\n\n"
             "Example Output:\nB",
             "marks = int(input())\n# Validate marks and print grade\n",
             [("82", "B", False), ("105", "Invalid marks", True), ("35", "Fail", True)]),

            (6, "Q18. Print Numbers from 1 to N", "easy", 15,
             "Write a Python program that takes a positive integer N and prints all numbers from 1 to N (each on a new line) using a `for` loop.\n\n"
             "Example Input:\n4\n\n"
             "Example Output:\n1\n2\n3\n4",
             "n = int(input())\n# Use a for loop with range(1, n + 1)\n",
             [("4", "1\n2\n3\n4", False), ("3", "1\n2\n3", True)]),

            (6, "Q19. Multiplication Table", "easy", 20,
             "Write a Python program that takes an integer N from the user and prints its multiplication table from 1 to 10 in the format `N x i = result`.\n\n"
             "Example Input:\n5\n\n"
             "Example Output (first 2 lines):\n5 x 1 = 5\n5 x 2 = 10\n...",
             "n = int(input())\n# Print multiplication table from 1 to 10\n",
             [("5", "\n".join(f"5 x {i} = {5*i}" for i in range(1, 11)), False),
              ("3", "\n".join(f"3 x {i} = {3*i}" for i in range(1, 11)), True)]),

            (6, "Q20. Sum of Natural Numbers", "easy", 20,
             "Write a Python program that takes a positive integer N and calculates the sum of all natural numbers from 1 to N using a loop.\n\n"
             "Example Input:\n5\n\n"
             "Example Output:\n15",
             "n = int(input())\n# Calculate sum from 1 to n using a loop\n",
             [("5", "15", False), ("10", "55", True)]),

            # LEVEL 3 (21-30)
            (6, "Q21. Count the Digits of a Number", "medium", 25,
             "Write a Python program that takes a positive integer and counts how many digits it contains using a `while` loop.\n\n"
             "Hint: Repeatedly divide the number by 10 (`n = n // 10`) and increment a counter until `n == 0`.\n\n"
             "Example Input:\n58321\n\n"
             "Example Output:\n5",
             "n = int(input())\n# Count digits using a while loop\n",
             [("58321", "5", False), ("100", "3", True)]),

            (6, "Q22. Reverse a Number", "medium", 25,
             "Write a Python program that takes a positive integer and reverses its digits using a `while` loop.\n\n"
             "Example Input:\n1234\n\n"
             "Example Output:\n4321",
             "n = int(input())\n# Reverse the digits using a while loop\n",
             [("1234", "4321", False), ("905", "509", True)]),

            (6, "Q23. Palindrome Number", "medium", 25,
             "Write a Python program that takes a positive integer and checks whether it is a palindrome number.\n"
             "A number is a palindrome if it remains the same when its digits are reversed (e.g., 121 -> 121).\n\n"
             "Output Format:\nPrint 'Palindrome' or 'Not Palindrome'.\n\n"
             "Example Input:\n121\n\n"
             "Example Output:\nPalindrome",
             "n = int(input())\n# Check if n is a palindrome\n",
             [("121", "Palindrome", False), ("123", "Not Palindrome", True)]),

            (6, "Q24. Check Prime Number", "medium", 25,
             "Write a Python program that takes an integer greater than 1 and checks whether it is a prime number.\n"
             "A prime number has exactly two factors: 1 and itself.\n\n"
             "Output Format:\nPrint 'Prime' or 'Not Prime'.\n\n"
             "Example Input:\n17\n\n"
             "Example Output:\nPrime",
             "n = int(input())\n# Check if n is Prime\n",
             [("17", "Prime", False), ("12", "Not Prime", True)]),

            (6, "Q25. Find Factorial", "medium", 25,
             "Write a Python program that takes an integer N and calculates its factorial (N!) using a loop.\n"
             "If N is negative, print 'Invalid input'. Note: 0! = 1.\n\n"
             "Example Input:\n5\n\n"
             "Example Output:\n120",
             "n = int(input())\n# Calculate factorial and handle negative input\n",
             [("5", "120", False), ("0", "1", True), ("-3", "Invalid input", True)]),

            (6, "Q26. Print a Star Pattern", "medium", 25,
             "Write a Python program that takes the number of rows R from the user and prints a right-angled triangle star pattern using nested loops.\n\n"
             "Example Input:\n4\n\n"
             "Example Output:\n*\n* *\n* * *\n* * * *",
             "rows = int(input())\n# Print star pattern using nested loops\n",
             [("4", "*\n* *\n* * *\n* * * *", False), ("3", "*\n* *\n* * *", True)]),

            (6, "Q27. Armstrong Number", "medium", 30,
             "Write a Python program that takes a three-digit integer and checks whether it is an Armstrong number.\n"
             "A three-digit Armstrong number equals the sum of the cubes of its digits (e.g., 153 = 1³ + 5³ + 3³ = 153).\n\n"
             "Output Format:\nPrint 'Armstrong' or 'Not Armstrong'.\n\n"
             "Example Input:\n153\n\n"
             "Example Output:\nArmstrong",
             "n = int(input())\n# Check if n is a 3-digit Armstrong number\n",
             [("153", "Armstrong", False), ("123", "Not Armstrong", True)]),

            (5, "Q28. Electricity Bill Calculator", "medium", 30,
             "Write a Python program to calculate an electricity bill from total units consumed using these slabs:\n"
             "• First 100 units: 5 per unit\n"
             "• Next 100 units (101–200): 7 per unit\n"
             "• Above 200 units: 10 per unit\n\n"
             "Example:\n250 units = (100 × 5) + (100 × 7) + (50 × 10) = 1700\n\n"
             "Example Input:\n250\n\n"
             "Example Output:\n1700",
             "units = int(input())\n# Calculate slab-wise electricity bill\n",
             [("250", "1700", False), ("80", "400", True), ("150", "850", True)]),

            (7, "Q29. Function to Find the Greatest Number", "medium", 30,
             "Create a function named `greatest(a, b, c)` that accepts three integers and returns the greatest among them.\n"
             "Read three integers from input, call `greatest(a, b, c)`, and print the returned result.\n\n"
             "Example Input:\n10\n42\n27\n\n"
             "Example Output:\n42",
             "def greatest(a, b, c):\n    # Return the greatest of a, b, c\n    pass\n\na = int(input())\nb = int(input())\nc = int(input())\nprint(greatest(a, b, c))\n",
             [("10\n42\n27", "42", False), ("9\n3\n9", "9", True)]),

            (7, "Q30. Function-Based Calculator", "medium", 35,
             "Create four separate functions: `add(a, b)`, `subtract(a, b)`, `multiply(a, b)`, and `divide(a, b)`.\n"
             "Read two numbers and an operator (+, -, *, /) from input (each on a new line), call the appropriate function, and display the result.\n"
             "Handle division by zero ('Cannot divide by zero') and invalid operators ('Invalid operator').\n\n"
             "Example Input:\n10\n5\n+\n\n"
             "Example Output:\n15.0",
             "def add(a, b): return a + b\ndef subtract(a, b): return a - b\ndef multiply(a, b): return a * b\ndef divide(a, b):\n    if b == 0:\n        return 'Cannot divide by zero'\n    return a / b\n\na = float(input())\nb = float(input())\nop = input().strip()\n# Call the matching function and print result\n",
             [("10\n5\n+", "15.0", False), ("10\n0\n/", "Cannot divide by zero", True), ("10\n5\n%", "Invalid operator", True)]),
        ]

        for topic_order, title, diff, marks, stmt, starter, cases in coding_data:
            cq = CodingQuestion.objects.create(
                unit=unit1,
                topic=topics[topic_order],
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
            f'Imported Unit 1: {Notes.objects.filter(topic__unit=unit1).count()} notes, '
            f'{Question.objects.filter(unit=unit1).count()} questions, '
            f'{CodingQuestion.objects.filter(unit=unit1).count()} coding challenges!'
        ))
