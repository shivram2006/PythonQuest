from django.core.management.base import BaseCommand
from django.db import transaction

from coding.models import CodingQuestion, TestCase

UNIT1_CASES = {
    "Q1. Display a Welcome Message": [
        ("", "Welcome to Python Programming\nI am learning Python.", False),
    ],
    "Q2. Print Personal Details": [
        ("Aarav\n19\nJaipur\nABC College", "Name: Aarav\nAge: 19\nCity: Jaipur\nCollege: ABC College", False),
        ("Priya\n20\nPune\nMIT Pune", "Name: Priya\nAge: 20\nCity: Pune\nCollege: MIT Pune", False),
        ("Riya\n21\nDelhi\nXYZ University", "Name: Riya\nAge: 21\nCity: Delhi\nCollege: XYZ University", True),
        ("Kabir\n18\nMumbai\nSt Xavier", "Name: Kabir\nAge: 18\nCity: Mumbai\nCollege: St Xavier", True),
        ("Neha\n22\nBangalore\nRVCE", "Name: Neha\nAge: 22\nCity: Bangalore\nCollege: RVCE", True),
    ],
    "Q3. Add Two Numbers": [
        ("12\n8", "20", False),
        ("0\n0", "0", False),
        ("-5\n15", "10", True),
        ("-10\n-20", "-30", True),
        ("999\n1", "1000", True),
    ],
    "Q4. Basic Arithmetic Operations": [
        ("10\n2", "Sum: 12\nDifference: 8\nProduct: 20\nDivision: 5.0", False),
        ("10\n0", "Sum: 10\nDifference: 10\nProduct: 0\nCannot divide by zero", False),
        ("15\n3", "Sum: 18\nDifference: 12\nProduct: 45\nDivision: 5.0", True),
        ("-8\n4", "Sum: -4\nDifference: -12\nProduct: -32\nDivision: -2.0", True),
        ("0\n5", "Sum: 5\nDifference: -5\nProduct: 0\nDivision: 0.0", True),
    ],
    "Q5. Area and Perimeter of a Rectangle": [
        ("5\n3", "Area: 15\nPerimeter: 16", False),
        ("10\n4", "Area: 40\nPerimeter: 28", False),
        ("1\n1", "Area: 1\nPerimeter: 4", True),
        ("12\n8", "Area: 96\nPerimeter: 40", True),
        ("25\n10", "Area: 250\nPerimeter: 70", True),
    ],
    "Q6. Convert Celsius to Fahrenheit": [
        ("0", "32.0", False),
        ("100", "212.0", False),
        ("25", "77.0", True),
        ("-40", "-40.0", True),
        ("37", "98.6", True),
    ],
    "Q7. Swap Two Variables": [
        ("10\n20", "Before: 10 20\nAfter: 20 10", False),
        ("hello\nworld", "Before: hello world\nAfter: world hello", False),
        ("0\n99", "Before: 0 99\nAfter: 99 0", True),
        ("A\nB", "Before: A B\nAfter: B A", True),
        ("-5\n5", "Before: -5 5\nAfter: 5 -5", True),
    ],
    "Q8. Calculate Simple Interest": [
        ("1000\n5\n2", "100.0", False),
        ("2000\n10\n3", "600.0", False),
        ("5000\n8\n1", "400.0", True),
        ("1500\n4\n5", "300.0", True),
        ("10000\n0\n3", "0.0", True),
    ],
    "Q9. Find the Average of Three Numbers": [
        ("10\n20\n30", "20.0", False),
        ("5\n10\n15", "10.0", False),
        ("0\n0\n0", "0.0", True),
        ("-10\n0\n10", "0.0", True),
        ("100\n200\n300", "200.0", True),
    ],
    "Q10. Convert Minutes into Hours and Minutes": [
        ("135", "2 hours and 15 minutes", False),
        ("75", "1 hours and 15 minutes", False),
        ("60", "1 hours and 0 minutes", True),
        ("45", "0 hours and 45 minutes", True),
        ("185", "3 hours and 5 minutes", True),
    ],
    "Q11. Even or Odd": [
        ("14", "Even", False),
        ("9", "Odd", False),
        ("0", "Even", True),
        ("-4", "Even", True),
        ("-7", "Odd", True),
    ],
    "Q12. Positive, Negative or Zero": [
        ("-7", "Negative", False),
        ("0", "Zero", False),
        ("12", "Positive", True),
        ("-0.5", "Negative", True),
        ("100.25", "Positive", True),
    ],
    "Q13. Greatest of Two Numbers": [
        ("15\n25", "25", False),
        ("10\n10", "Both are equal", False),
        ("50\n12", "50", True),
        ("-5\n-10", "-5", True),
        ("0\n0", "Both are equal", True),
    ],
    "Q14. Greatest of Three Numbers": [
        ("12\n45\n23", "45", False),
        ("99\n10\n5", "99", False),
        ("1\n2\n3", "3", True),
        ("10\n10\n5", "10", True),
        ("-3\n-1\n-7", "-1", True),
    ],
    "Q15. Check Voting Eligibility": [
        ("19", "Eligible to vote", False),
        ("16", "Not eligible to vote", False),
        ("18", "Eligible to vote", True),
        ("17", "Not eligible to vote", True),
        ("65", "Eligible to vote", True),
    ],
    "Q16. Check Divisibility by 5 and 11": [
        ("55", "Divisible by 5 and 11", False),
        ("25", "Not divisible by 5 and 11", False),
        ("110", "Divisible by 5 and 11", True),
        ("33", "Not divisible by 5 and 11", True),
        ("0", "Divisible by 5 and 11", True),
    ],
    "Q17. Calculate Student Grade": [
        ("82", "B", False),
        ("105", "Invalid marks", False),
        ("95", "A", True),
        ("60", "C", True),
        ("35", "Fail", True),
    ],
    "Q18. Print Numbers from 1 to N": [
        ("4", "1\n2\n3\n4", False),
        ("3", "1\n2\n3", False),
        ("1", "1", True),
        ("5", "1\n2\n3\n4\n5", True),
        ("6", "1\n2\n3\n4\n5\n6", True),
    ],
    "Q19. Multiplication Table": [
        ("5", "\n".join(f"5 x {i} = {5*i}" for i in range(1, 11)), False),
        ("3", "\n".join(f"3 x {i} = {3*i}" for i in range(1, 11)), False),
        ("1", "\n".join(f"1 x {i} = {1*i}" for i in range(1, 11)), True),
        ("7", "\n".join(f"7 x {i} = {7*i}" for i in range(1, 11)), True),
        ("10", "\n".join(f"10 x {i} = {10*i}" for i in range(1, 11)), True),
    ],
    "Q20. Sum of Natural Numbers": [
        ("5", "15", False),
        ("10", "55", False),
        ("1", "1", True),
        ("20", "210", True),
        ("100", "5050", True),
    ],
    "Q21. Count the Digits of a Number": [
        ("58321", "5", False),
        ("100", "3", False),
        ("7", "1", True),
        ("9999", "4", True),
        ("1000000", "7", True),
    ],
    "Q22. Reverse a Number": [
        ("1234", "4321", False),
        ("905", "509", False),
        ("7", "7", True),
        ("120", "21", True),
        ("98765", "56789", True),
    ],
    "Q23. Palindrome Number": [
        ("121", "Palindrome", False),
        ("123", "Not Palindrome", False),
        ("1001", "Palindrome", True),
        ("9", "Palindrome", True),
        ("1234", "Not Palindrome", True),
    ],
    "Q24. Check Prime Number": [
        ("17", "Prime", False),
        ("12", "Not Prime", False),
        ("2", "Prime", True),
        ("29", "Prime", True),
        ("15", "Not Prime", True),
    ],
    "Q25. Find Factorial": [
        ("5", "120", False),
        ("0", "1", False),
        ("-3", "Invalid input", True),
        ("1", "1", True),
        ("6", "720", True),
    ],
    "Q26. Print a Star Pattern": [
        ("4", "*\n* *\n* * *\n* * * *", False),
        ("3", "*\n* *\n* * *", False),
        ("1", "*", True),
        ("2", "*\n* *", True),
        ("5", "*\n* *\n* * *\n* * * *\n* * * * *", True),
    ],
    "Q27. Armstrong Number": [
        ("153", "Armstrong", False),
        ("123", "Not Armstrong", False),
        ("370", "Armstrong", True),
        ("371", "Armstrong", True),
        ("407", "Armstrong", True),
    ],
    "Q28. Electricity Bill Calculator": [
        ("250", "1700", False),
        ("80", "400", False),
        ("100", "500", True),
        ("150", "850", True),
        ("200", "1200", True),
    ],
    "Q29. Function to Find the Greatest Number": [
        ("10\n42\n27", "42", False),
        ("9\n3\n9", "9", False),
        ("100\n50\n25", "100", True),
        ("-1\n-5\n-3", "-1", True),
        ("7\n7\n7", "7", True),
    ],
    "Q30. Function-Based Calculator": [
        ("10\n5\n+", "15.0", False),
        ("10\n0\n/", "Cannot divide by zero", False),
        ("10\n5\n-", "5.0", True),
        ("10\n5\n*", "50.0", True),
        ("10\n5\n%", "Invalid operator", True),
    ],
}

UNIT2_CASES = {
    "Q1. Largest and Smallest in a List": [
        ("10 25 3 45 12", "Largest: 45\nSmallest: 3", False),
        ("-5 0 99 12", "Largest: 99\nSmallest: -5", False),
        ("7 7 7", "Largest: 7\nSmallest: 7", True),
        ("100 50 25 10", "Largest: 100\nSmallest: 10", True),
        ("-10 -20 -3 -50", "Largest: -3\nSmallest: -50", True),
    ],
    "Q2. List Sum and Average": [
        ("10 20 30 40 50", "Sum: 150\nAverage: 30.0", False),
        ("2 4 6 8 10", "Sum: 30\nAverage: 6.0", False),
        ("0 0 0 0 0", "Sum: 0\nAverage: 0.0", True),
        ("1 2 3 4 5", "Sum: 15\nAverage: 3.0", True),
        ("-10 10 -20 20 5", "Sum: 5\nAverage: 1.0", True),
    ],
    "Q3. Remove Duplicates Without set()": [
        ("1 2 2 3 4 4 5", "[1, 2, 3, 4, 5]", False),
        ("5 5 1 2 1", "[5, 1, 2]", False),
        ("9 9 9", "[9]", True),
        ("1 2 3 4", "[1, 2, 3, 4]", True),
        ("10 20 10 30 20", "[10, 20, 30]", True),
    ],
    "Q4. Reverse a List Using a Loop": [
        ("10 20 30 40", "[40, 30, 20, 10]", False),
        ("1 2 3", "[3, 2, 1]", False),
        ("5", "[5]", True),
        ("9 8 7 6 5", "[5, 6, 7, 8, 9]", True),
        ("-1 0 1", "[1, 0, -1]", True),
    ],
    "Q5. Second Largest Number in a List": [
        ("10 45 25 45 12", "25", False),
        ("5 1 9 3 7", "7", False),
        ("100 200", "100", True),
        ("-5 -1 -10 -3", "-3", True),
        ("50 50 40 30", "40", True),
    ],
    "Q6. Merge and Sort Two Lists": [
        ("1 5 3\n4 2 6", "[1, 2, 3, 4, 5, 6]", False),
        ("10 20\n5 15", "[5, 10, 15, 20]", False),
        ("3 1\n2", "[1, 2, 3]", True),
        ("-5 0\n-2 3", "[-5, -2, 0, 3]", True),
        ("9 7\n8 6", "[6, 7, 8, 9]", True),
    ],
    "Q7. Check Element in Tuple": [
        ("10 20 30 40\n30", "Found", False),
        ("10 20 30\n99", "Not Found", False),
        ("5 10 15\n5", "Found", True),
        ("1 2 3 4\n0", "Not Found", True),
        ("100\n100", "Found", True),
    ],
    "Q8. Tuple Unpacking": [
        ("10 20 30 40 50", "10, 20, 30, 40, 50", False),
        ("1 2 3 4 5", "1, 2, 3, 4, 5", False),
        ("9 8 7 6 5", "9, 8, 7, 6, 5", True),
        ("0 0 0 0 0", "0, 0, 0, 0, 0", True),
        ("-1 -2 -3 -4 -5", "-1, -2, -3, -4, -5", True),
    ],
    "Q9. Count Element Frequency in Tuple": [
        ("1 2 2 3 2 4\n2", "3", False),
        ("5 5 5 1\n5", "3", False),
        ("1 2 3 4\n9", "0", True),
        ("7 7 7 7\n7", "4", True),
        ("10 20 10 30\n10", "2", True),
    ],
    "Q10. Add Element to an Existing Tuple": [
        ("10 20 30\n40", "(10, 20, 30, 40)", False),
        ("1 2\n3", "(1, 2, 3)", False),
        ("5\n10", "(5, 10)", True),
        ("0 0\n1", "(0, 0, 1)", True),
        ("9 8 7\n6", "(9, 8, 7, 6)", True),
    ],
    "Q11. Top Scoring Student from Dictionary": [
        ("Aarav 85\nPriya 94\nRohan 78", "Priya", False),
        ("Neha 99\nAman 90\nRavi 88", "Neha", False),
        ("Kabir 70\nZoya 75\nDev 92", "Dev", True),
        ("A 100\nB 50\nC 25", "A", True),
        ("X 10\nY 20\nZ 15", "Y", True),
    ],
    "Q12. Character Frequency Dictionary": [
        ("hello", "{'h': 1, 'e': 1, 'l': 2, 'o': 1}", False),
        ("aab", "{'a': 2, 'b': 1}", False),
        ("python", "{'p': 1, 'y': 1, 't': 1, 'h': 1, 'o': 1, 'n': 1}", True),
        ("aaa", "{'a': 3}", True),
        ("abca", "{'a': 2, 'b': 1, 'c': 1}", True),
    ],
    "Q14. Search Key in Dictionary": [
        ("Riya", "95", False),
        ("Zoya", "Not Found", False),
        ("Aman", "88", True),
        ("Kabir", "76", True),
        ("Unknown", "Not Found", True),
    ],
    "Q15. Sum of Dictionary Values": [
        ("a 10\nb 20\nc 30", "60", False),
        ("x 5\ny 15\nz 25", "45", False),
        ("p 0\nq 0\nr 0", "0", True),
        ("m 100\nn 200\no 300", "600", True),
        ("k -5\nl 10\nm 5", "10", True),
    ],
    "Q18. Unique Elements from List Using Set": [
        ("4 2 4 1 2 3", "[1, 2, 3, 4]", False),
        ("9 9 5 1", "[1, 5, 9]", False),
        ("7 7 7", "[7]", True),
        ("10 30 20 10", "[10, 20, 30]", True),
        ("-1 0 -1 1", "[-1, 0, 1]", True),
    ],
    "Q20. Common Characters Between Two Strings": [
        ("python\npytorch", "['h', 'o', 'p', 't', 'y']", False),
        ("apple\npear", "['a', 'e', 'p']", False),
        ("abc\ndef", "[]", True),
        ("hello\nworld", "['l', 'o']", True),
        ("data\nscience", "[]", True),
    ],
    "Q25. Palindrome String Checker": [
        ("madam", "Palindrome", False),
        ("python", "Not Palindrome", False),
        ("Level", "Palindrome", True),
        ("racecar", "Palindrome", True),
        ("hello", "Not Palindrome", True),
    ],
    "Q26. Count Vowels and Consonants": [
        ("Hello World", "Vowels: 3\nConsonants: 7", False),
        ("Python", "Vowels: 1\nConsonants: 5", False),
        ("aeiou", "Vowels: 5\nConsonants: 0", True),
        ("bcdfg", "Vowels: 0\nConsonants: 5", True),
        ("AI Viva 2026!", "Vowels: 4\nConsonants: 2", True),
    ],
    "Q28. Write and Verify a Text File (intro.txt)": [
        ("Aarav\nPython\nJaipur", "Aarav\nPython\nJaipur", False),
        ("Priya\nNumPy\nPune", "Priya\nNumPy\nPune", False),
        ("Rohan\nPandas\nDelhi", "Rohan\nPandas\nDelhi", True),
        ("Neha\nSeaborn\nMumbai", "Neha\nSeaborn\nMumbai", True),
        ("Kabir\nDjango\nKota", "Kabir\nDjango\nKota", True),
    ],
    "Q29. Count Lines and Words in a Text File": [
        ("Hello Python\nData Structures", "Lines: 2\nWords: 4", False),
        ("One\nTwo Three Four", "Lines: 2\nWords: 4", False),
        ("Python is fun\nLearn daily", "Lines: 2\nWords: 5", True),
        ("Hi\nBye", "Lines: 2\nWords: 2", True),
        ("A B C\nD E F", "Lines: 2\nWords: 6", True),
    ],
}


class Command(BaseCommand):
    help = 'Expand Unit 1 and Unit 2 input-based coding questions to 5 verified test cases each.'

    @transaction.atomic
    def handle(self, *args, **options):
        total_updated = 0
        for unit_num, mapping in [(1, UNIT1_CASES), (2, UNIT2_CASES)]:
            for title, cases in mapping.items():
                cq = CodingQuestion.objects.filter(unit__number=unit_num, title=title).first()
                if not cq:
                    continue
                cq.test_cases.all().delete()
                for inp, exp, hid in cases:
                    TestCase.objects.create(
                        coding_question=cq,
                        input_data=inp,
                        expected_output=exp,
                        is_hidden=hid,
                    )
                total_updated += 1
        self.stdout.write(self.style.SUCCESS(f'Expanded test cases for {total_updated} coding questions.'))
