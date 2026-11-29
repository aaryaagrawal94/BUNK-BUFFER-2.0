"""
AI Study Mentor module for BunkBuffer.
Provides intelligent academic assistance, syllabus advice, exam preparation tips,
and concept breakdowns for B.Tech CSE and general engineering students.
"""

import os
import re

SYSTEM_PROMPT = """You are BufferAI, a warm, encouraging, and razor-sharp academic mentor for engineering students.
You specialize in computer science (Python, Java, 2D arrays, algorithms, data structures) and college exam survival.
Your tone is friendly, inspiring, and clear. Always break down complex topics simply."""

KNOWLEDGE_BASE = {
    "2d array": """### 💡 2D Arrays in Python & Java

A **2D Array** (or Matrix) is essentially a **list of lists** in Python, or an array of arrays in Java.
Think of it like a spreadsheet with **rows** and **columns**.

#### 🐍 Python Example:
```python
# 3x3 Matrix
matrix = [
    [1, 2, 3],  # Row 0
    [4, 5, 6],  # Row 1
    [7, 8, 9]   # Row 2
]

# Accessing row 1, col 2 (value: 6)
print(matrix[1][2])

# Traversing every element
for row in matrix:
    for val in row:
        print(val, end=" ")
    print()
```

#### ☕ Java Example:
```java
int[][] matrix = {
    {1, 2, 3},
    {4, 5, 6},
    {7, 8, 9}
};
// Accessing element at row 1, col 2
System.out.println(matrix[1][2]); // Output: 6
```

**Key Tip:** In both languages, `matrix[row][col]` always indexes the row first, then the column!""",

    "pattern": """### 🌟 Mastering Pattern Printing in Python

Pattern problems build your algorithmic muscle for nested loops.

#### 1. Right-Angled Triangle
```python
n = 5
for i in range(1, n + 1):
    print("* " * i)
```

#### 2. Number Pyramid
```python
n = 5
for i in range(1, n + 1):
    # Spaces for centering
    print(" " * (n - i), end="")
    # Numbers
    for j in range(1, i + 1):
        print(j, end=" ")
    print()
```

**Pro Tip for Viva:** Always look at:
1. Outer loop (`i`): Controls the number of rows.
2. Inner loop (`j`): Controls what prints in each column.
3. Spacing logic: How many spaces precede the stars/numbers.""",

    "80": """### 🎯 The 80% Attendance Golden Rule

Under university regulations, maintaining **80% attendance** is mandatory to appear for semester end examinations.

#### How BunkBuffer Calculates It:
- **Current %:** `(Attended Classes / Total Classes) * 100`
- **Safe Bunks Remaining:** 
  $$\\text{Safe Bunks} = \\left\\lfloor \\frac{\\text{Attended} - 0.80 \\times \\text{Total}}{0.80} \\right\\rfloor$$
- **Recovery Requirement (if below 80%):**
  $$\\text{Classes Needed} = \\left\\lceil \\frac{0.80 \\times \\text{Total} - \\text{Attended}}{0.20} \\right\\rceil$$

**Strategy:** Keep an attendance buffer above 80% so you stay protected against emergency leaves or practical exam reviews! Labs (2 hours) count for double weight!""",

    "75": """### 🎯 The 80% Attendance Requirement (Updated)

University criteria is set to **80% attendance**. The formula to compute safe bunks is:
$$\\text{Safe Bunks} = \\left\\lfloor \\frac{\\text{Attended} - 0.80 \\times \\text{Total}}{0.80} \\right\\rfloor$$
$$\\text{Classes Needed (if below 80%)} = \\left\\lceil \\frac{0.80 \\times \\text{Total} - \\text{Attended}}{0.20} \\right\\rceil$$""",

    "formula": """### 🎯 Attendance & Safe Bunk Formula (80% Criteria)

Under university regulations, maintaining **80% attendance** is mandatory to appear for semester end examinations.

- **Safe Bunks Formula:**
  $$\\text{Safe Bunks} = \\left\\lfloor \\frac{\\text{Attended} - 0.80 \\times \\text{Total}}{0.80} \\right\\rfloor$$
- **Recovery Classes (if < 80%):**
  $$\\text{Classes Needed} = \\left\\lceil \\frac{0.80 \\times \\text{Total} - \\text{Attended}}{0.20} \\right\\rceil$$""",

    "exam": """### 🚀 High-Yield 80/20 Exam Preparation Strategy

When you have limited time before an exam:
1. **The 80/20 Rule (Pareto Principle):** 80% of exam marks come from 20% of the syllabus (core repeated derivations, fundamental programs like 2D traversal and string search).
2. **Reverse Past Paper Audit:**
   - Pick the last 3 years of semester question papers.
   - Mark topics that appear repeatedly. Solve those first.
3. **Feynman Technique:**
   - Explain a complex concept (like recursion or matrix multiplication) in simple terms as if teaching a 10-year-old. If you get stuck, that's your gap!
4. **Active Recall:**
   - Don't just re-read notes. Close the notebook and write down the algorithm from memory.""",

    "dictionary": """### 📚 Python Dictionaries Quick Reference

A dictionary is an unordered, mutable collection of **key-value pairs**.

```python
# Student record
student = {
    "name": "Alex",
    "branch": "CSE",
    "attendance": 82.5,
    "subjects": ["Python", "Maths", "Physics"]
}

# Accessing
print(student["branch"]) # 'CSE'
print(student.get("gpa", "N/A")) # Safe access with default

# Updating / Adding
student["attendance"] = 85.0
student["semester"] = 1

# Iterating
for key, val in student.items():
    print(f"{key}: {val}")
```

**Complexity:** Dictionary lookups in Python operate in average **O(1)** constant time because of hashing!"""
}

def ask_study_mentor(query: str) -> str:
    """
    Answers academic queries. Uses intelligent topic matching and synthesis.
    """
    if not query or not query.strip():
        return "Please ask an academic question, and I'll break it down for you!"

    q_lower = query.lower()

    # Direct match in knowledge base
    for key, response in KNOWLEDGE_BASE.items():
        if key in q_lower:
            return response

    # Topic-specific heuristics
    if any(w in q_lower for w in ["list", "tuple", "difference"]):
        return """### 🐍 Lists vs. Tuples in Python

| Feature | List (`[]`) | Tuple (`()`) |
| :--- | :--- | :--- |
| **Mutability** | **Mutable** (can add/remove elements) | **Immutable** (cannot be modified after creation) |
| **Syntax** | `my_list = [1, 2, 3]` | `my_tuple = (1, 2, 3)` |
| **Memory** | Consumes slightly more memory | More memory efficient |
| **Speed** | Slightly slower traversal | Faster iteration |
| **Use Case** | Dynamic collections (e.g. daily logs) | Fixed constants (e.g. coordinates, days of week) |

```python
# Lists can change:
fruits = ["apple", "banana"]
fruits.append("cherry") # Allowed!

# Tuples cannot:
days = ("Mon", "Tue", "Wed")
# days[0] = "Sunday" -> Raises TypeError!
```"""

    if any(w in q_lower for w in ["string", "manipulation", "palindrome", "slice"]):
        return """### 🧵 High String Manipulation in Python

Python provides powerful slicing and built-in methods for strings:

#### 1. Slicing Syntax: `string[start:stop:step]`
```python
text = "BunkBuffer CSE"

print(text[0:10])   # "BunkBuffer"
print(text[::-1])   # Reverse string: "ESC refuBknuB"
print(text[::2])    # Every 2nd character
```

#### 2. Palindrome Check
```python
def is_palindrome(s):
    clean = "".join(ch.lower() for ch in s if ch.isalnum())
    return clean == clean[::-1]

print(is_palindrome("Race car")) # True
```

#### 3. Essential String Methods:
- `.strip()`: Removes leading/trailing whitespace.
- `.split(",")`: Splits into a list of substrings.
- `" ".join(words)`: Combines a list into a string.
- `.find("sub")`: Returns index or `-1` if absent."""

    if any(w in q_lower for w in ["schedule", "time", "routine", "timetable"]):
        return """### ⏰ Optimal Engineering Study Schedule

Here is an effective daily cadence designed around college classes:

- **08:30 – 16:30:** College lectures & labs.
  - *Golden rule:* Take brief bullet notes in class. It reduces night study by 50%.
- **17:00 – 17:30:** Evening decompress & physical recharge (tea/snack, walk).
- **17:30 – 17:45:** **Log today's attendance in BunkBuffer** to stay aware of your safety margin.
- **18:00 – 20:00:** **Deep Focus Block 1 (Problem Solving / Coding)**
  - Write 2–3 programs (Python pattern printing, 2D array traversals).
- **21:00 – 22:30:** **Deep Focus Block 2 (Theory & Derivations)**
  - Mathematics formulas, Physics derivations, or Digital Logic circuits.
- **22:30 – 23:00:** Review flashcards or plan tomorrow's priority tasks."""

    # Default general engineering guidance
    return f"""### 🎓 Study Mentor Insight for: "{query.strip()}"

Here are 3 concrete steps to tackle this:

1. **Deconstruct the Core Concept:**
   Break the problem down into inputs, required process, and outputs. For any programming challenge, write out the steps on pen & paper before touching the keyboard.

2. **Connect to Your Foundation:**
   Whether solving a problem in Python or Java, ask:
   - *Can this be stored in a list, dictionary, or 2D matrix?*
   - *Do I need a single loop or nested loops?*

3. **Verify with Edge Cases:**
   Test with empty values, minimum inputs (e.g. 0 or 1), and boundary values.

Feel free to ask for specific code examples in **Python**, **Java**, or **exam tips**!"""
