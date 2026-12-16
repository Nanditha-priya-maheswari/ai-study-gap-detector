from models import db, TopicLesson, QuizQuestion

LESSONS_DATA = {
    "Arrays & Strings": {
        "summary": "Arrays store elements in contiguous memory locations allowing O(1) index access, while strings are sequences of characters.",
        "key_points": [
            "Accessing an element by index takes O(1) constant time.",
            "Inserting or deleting in the middle requires shifting elements, taking O(n) time.",
            "Two-pointer technique is commonly used to reverse arrays or check palindromes in O(n) time."
        ],
        "example": "arr = [10, 20, 30, 40]\nprint(arr[2])  # Output: 30 in O(1) time",
        "questions": [
            {"q": "What is the time complexity to access an element in an array using its index?", "options": ["O(1)", "O(n)", "O(log n)", "O(n^2)"], "answer": 0},
            {"q": "Why is inserting an element at the beginning of a static array slow?", "options": ["Memory must be freed", "All existing elements must shift right", "Arrays cannot store numbers", "Pointers break"], "answer": 1},
            {"q": "Which technique uses two indices moving toward each other to check a palindrome string?", "options": ["Binary Search", "Recursion", "Two-Pointer Technique", "Hashing"], "answer": 2},
            {"q": "In zero-based indexing, what is the index of the last element in an array of size N?", "options": ["N", "N + 1", "N - 1", "0"], "answer": 2}
        ]
    },
    "Linked Lists": {
        "summary": "A Linked List is a linear data structure where each node stores data and a pointer (reference) to the next node in memory.",
        "key_points": [
            "Nodes are not stored in contiguous memory; they are connected via pointers.",
            "Inserting or deleting at the head takes O(1) time without shifting elements.",
            "Finding the k-th element requires traversing from the head, taking O(n) time."
        ],
        "example": "class Node:\n    def __init__(self, data):\n        self.data = data\n        self.next = None",
        "questions": [
            {"q": "What does each node in a singly linked list contain?", "options": ["Only data", "Data and a pointer to the next node", "Two array indices", "Only memory addresses"], "answer": 1},
            {"q": "What is the time complexity to insert a new node at the very beginning (head) of a linked list?", "options": ["O(n)", "O(log n)", "O(1)", "O(n log n)"], "answer": 2},
            {"q": "What does the 'next' pointer of the last node in a singly linked list point to?", "options": ["The head node", "Itself", "None / NULL", "Index 0"], "answer": 2},
            {"q": "Why can't you do O(1) random index access in a linked list?", "options": ["Nodes are scattered in memory and must be traversed sequentially", "Linked lists are unsorted", "They have fixed size", "Pointers only move backward"], "answer": 0}
        ]
    },
    "Stacks & Queues": {
        "summary": "Stacks follow LIFO (Last-In, First-Out) order, whereas Queues follow FIFO (First-In, First-Out) order.",
        "key_points": [
            "Stack operations: push() adds to the top, pop() removes from the top.",
            "Queue operations: enqueue() adds to the rear, dequeue() removes from the front.",
            "Stacks power function call recursion and undo features; Queues power task scheduling."
        ],
        "example": "stack = []\nstack.append('A')\nstack.append('B')\nprint(stack.pop()) # Output: 'B'",
        "questions": [
            {"q": "Which principle does a Stack follow?", "options": ["FIFO (First-In, First-Out)", "LIFO (Last-In, First-Out)", "Random Access", "Priority Order"], "answer": 1},
            {"q": "Which data structure is best suited for managing a print job waiting line?", "options": ["Stack", "Queue", "Binary Tree", "Graph"], "answer": 1},
            {"q": "What happens if you call pop() on an empty stack?", "options": ["Returns 0", "Stack Overflow", "Stack Underflow", "Creates a new node"], "answer": 2},
            {"q": "Which data structure is used internally by computers to manage recursive function calls?", "options": ["Queue", "Call Stack", "Hash Table", "Linked Array"], "answer": 1}
        ]
    },
    "Trees & Recursion": {
        "summary": "Trees represent hierarchical data using nodes and edges, and Recursion solves problems by breaking them into smaller self-similar subproblems.",
        "key_points": [
            "Every recursive function needs a Base Case to stop infinite calls.",
            "In a Binary Search Tree (BST), left child < parent < right child.",
            "Inorder traversal (Left -> Root -> Right) of a BST visits elements in sorted order."
        ],
        "example": "def factorial(n):\n    if n <= 1:\n        return 1\n    return n * factorial(n - 1)",
        "questions": [
            {"q": "What prevents a recursive function from running forever?", "options": ["A for loop", "A Base Case", "A global variable", "A queue"], "answer": 1},
            {"q": "In a Binary Search Tree (BST), where are values smaller than the root stored?", "options": ["Right subtree", "Left subtree", "At the leaf only", "Outside the tree"], "answer": 1},
            {"q": "Which BST traversal produces values in ascending sorted order?", "options": ["Preorder", "Postorder", "Inorder", "Level-order"], "answer": 2},
            {"q": "What is the top-most node of a tree called?", "options": ["Leaf", "Branch", "Root", "Parent"], "answer": 2}
        ]
    },
    "Fractions & Pizza Slices": {
        "summary": "A fraction shows equal parts of a whole thing—just like cutting a pizza into equal slices!",
        "key_points": [
            "Top number (Numerator) = How many slices you have.",
            "Bottom number (Denominator) = Total equal slices in the whole pizza.",
            "1/2 means half of the whole, and 1/4 means one quarter."
        ],
        "example": "Pizza has 4 equal slices.\nYou eat 1 slice = 1/4 of the pizza.\nSlices left = 3/4 of the pizza!",
        "questions": [
            {"q": "A pizza is cut into 4 equal slices and you eat 1 slice. What fraction did you eat?", "options": ["1/2", "1/4", "3/4", "4/1"], "answer": 1},
            {"q": "In the fraction 3/5, what is the bottom number (5) called?", "options": ["Numerator", "Denominator", "Whole Number", "Remainder"], "answer": 1},
            {"q": "Which fraction is equal to one-half?", "options": ["2/4", "1/3", "3/4", "1/5"], "answer": 0},
            {"q": "If you share 1 chocolate bar equally between 2 friends, how much does each get?", "options": ["1/4", "1/3", "1/2", "2/2"], "answer": 2}
        ]
    },
    "Multiplication Basics": {
        "summary": "Multiplication is a fast way of adding the same number over and over again!",
        "key_points": [
            "3 x 4 means 3 groups of 4 (4 + 4 + 4 = 12).",
            "Any number multiplied by 0 is 0.",
            "Any number multiplied by 1 stays the same number."
        ],
        "example": "4 baskets with 5 apples each:\n5 + 5 + 5 + 5 = 20\nFast way: 4 x 5 = 20 apples!",
        "questions": [
            {"q": "What is 3 x 5?", "options": ["8", "15", "10", "20"], "answer": 1},
            {"q": "What is 7 x 0?", "options": ["7", "1", "0", "70"], "answer": 2},
            {"q": "There are 4 boxes and each box has 6 pencils. How many pencils in total?", "options": ["10", "20", "24", "18"], "answer": 2},
            {"q": "What is 9 x 1?", "options": ["1", "0", "10", "9"], "answer": 3}
        ]
    },
    "The Solar System": {
        "summary": "Our Solar System has the Sun at the center and 8 planets orbiting around it!",
        "key_points": [
            "The Sun is a giant star that gives us light and heat.",
            "Earth is the 3rd planet from the Sun and supports life.",
            "Jupiter is the biggest planet, and Mercury is the closest to the Sun."
        ],
        "example": "Order from Sun:\nMercury -> Venus -> Earth -> Mars -> Jupiter -> Saturn -> Uranus -> Neptune",
        "questions": [
            {"q": "Which star is at the center of our Solar System?", "options": ["Moon", "Mars", "The Sun", "Polaris"], "answer": 2},
            {"q": "Which planet is known as the Red Planet?", "options": ["Venus", "Mars", "Jupiter", "Saturn"], "answer": 1},
            {"q": "Which is the largest planet in our Solar System?", "options": ["Earth", "Mercury", "Jupiter", "Neptune"], "answer": 2},
            {"q": "Which position is Earth from the Sun?", "options": ["1st", "2nd", "3rd", "4th"], "answer": 2}
        ]
    }
}

def get_lesson_for_topic(topic):
    # 1. Check if custom lesson/questions were created in the database
    db_lesson = db.session.execute(
        db.select(TopicLesson).where(TopicLesson.topic_id == topic.id)
    ).scalar_one_or_none()

    db_questions = db.session.execute(
        db.select(QuizQuestion).where(QuizQuestion.topic_id == topic.id)
    ).scalars().all()

    base = LESSONS_DATA.get(topic.title, {
        "summary": f"Core concepts and guided revision module for {topic.title} ({topic.subject}).",
        "key_points": [
            f"Review the fundamental concepts of {topic.title}.",
            f"Refer to study material: {topic.resource_title}.",
            "Complete the quiz below to test your understanding."
        ],
        "example": f"# Topic: {topic.title}\n# Subject: {topic.subject}",
        "questions": []
    })

    summary = db_lesson.summary if db_lesson else base["summary"]
    key_points = [line.strip() for line in db_lesson.key_points.splitlines() if line.strip()] if db_lesson else base["key_points"]
    example = db_lesson.example if (db_lesson and db_lesson.example) else base["example"]

    questions = list(base["questions"])
    for q in db_questions:
        questions.append({
            "q": q.question_text,
            "options": [q.opt0, q.opt1, q.opt2, q.opt3],
            "answer": q.answer_idx
        })

    if not questions:
        questions = [
            {"q": f"Have you reviewed '{topic.resource_title}' for {topic.title}?", "options": ["Yes, thoroughly", "Partially", "Not yet", "Skipped"], "answer": 0},
            {"q": "What is the best step to close a Persistent Study Gap?", "options": ["Ignore it", "Review notes and practice regularly", "Skip tests", "Guess answers"], "answer": 1}
        ]

    return {
        "summary": summary,
        "key_points": key_points,
        "example": example,
        "questions": questions
    }