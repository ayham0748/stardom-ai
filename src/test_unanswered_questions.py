
from unanswered_questions import (
    create_unanswered_table,
    log_question,
    get_unanswered_questions,
    mark_question_answered
)

create_unanswered_table()

# Test Arabic question
log_question("هل يمكنني الدراسة بمنحة؟")

# Test English question
log_question("Does the university offer financial aid?")

questions = get_unanswered_questions()

print("Pending questions:", len(questions))

for question in questions:
    print("\nID:", question[0])
    print("Question:", question[1])
    print("Language:", question[2])
    print("Status:", question[4])

# Test updating a question.
if questions:
    question_id = questions[0][0]

    result = mark_question_answered(question_id)

    print("\nQuestion updated:", result)
