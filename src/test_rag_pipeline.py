
import unittest

from rag_pipeline import answer_question
from semantic_search import detect_section


class TestRAGPipeline(unittest.TestCase):

    # -----------------------------------------
    # 1. Section Detection Tests
    # -----------------------------------------

    def test_detect_tuition_section(self):
        self.assertEqual(
            detect_section("How much is the tuition fee?"),
            "tuition_fees"
        )

    def test_detect_programs_section(self):
        self.assertEqual(
            detect_section("What Bachelor programs are available?"),
            "academic_programs"
        )

    def test_detect_admissions_section(self):
        self.assertEqual(
            detect_section("What are the admission requirements?"),
            "admissions"
        )

    def test_detect_scholarships_section(self):
        self.assertEqual(
            detect_section("What scholarships are available?"),
            "scholarships"
        )

    def test_detect_contact_section(self):
        self.assertEqual(
            detect_section("How can I contact the university?"),
            "contact"
        )

    def test_detect_arabic_sections(self):
        questions = {
            "ما هي الرسوم الدراسية؟": "tuition_fees",
            "ما هي برامج البكالوريوس؟": "academic_programs",
            "ما هي شروط القبول؟": "admissions",
            "ما هي أنواع المنح الدراسية؟": "scholarships",
            "كيف يمكنني التواصل مع الجامعة؟": "contact"
        }

        for question, expected_section in questions.items():
            with self.subTest(question=question):
                self.assertEqual(
                    detect_section(question),
                    expected_section
                )

    # -----------------------------------------
    # 2. English Answer Tests
    # -----------------------------------------

    def check_answer(self, question):
        result = answer_question(question)

        self.assertIsInstance(result, dict)
        self.assertIn("answer", result)
        self.assertIn("sources", result)
        self.assertIn("retrieved_documents", result)

        self.assertIsInstance(result["answer"], str)
        self.assertTrue(result["answer"].strip())

        self.assertIsInstance(result["sources"], list)
        self.assertIsInstance(result["retrieved_documents"], list)

        return result

    def test_tuition_english(self):
        result = self.check_answer(
            "How much is the tuition fee?"
        )
        self.assertTrue(result["sources"])

    def test_programs_english(self):
        result = self.check_answer(
            "What Bachelor programs are available?"
        )
        self.assertTrue(result["sources"])

    def test_admissions_english(self):
        result = self.check_answer(
            "What are the admission requirements?"
        )
        self.assertTrue(result["sources"])

    def test_scholarships_english(self):
        result = self.check_answer(
            "What scholarships are available?"
        )
        self.assertTrue(result["sources"])

    def test_contact_english(self):
        result = self.check_answer(
            "How can I contact Stardom University?"
        )
        self.assertTrue(result["sources"])

    # -----------------------------------------
    # 3. Arabic Answer Tests
    # -----------------------------------------

    def test_tuition_arabic(self):
        result = self.check_answer(
            "ما هي الرسوم الدراسية؟"
        )
        self.assertTrue(result["sources"])

    def test_programs_arabic(self):
        result = self.check_answer(
            "ما هي برامج البكالوريوس المتاحة؟"
        )
        self.assertTrue(result["sources"])

    def test_admissions_arabic(self):
        result = self.check_answer(
            "ما هي شروط القبول؟"
        )
        self.assertTrue(result["sources"])

    def test_scholarships_arabic(self):
        result = self.check_answer(
            "ما هي المنح الدراسية المتاحة؟"
        )
        self.assertTrue(result["sources"])

    def test_contact_arabic(self):
        result = self.check_answer(
            "كيف يمكنني التواصل مع جامعة ستاردوم؟"
        )
        self.assertTrue(result["sources"])

    # -----------------------------------------
    # 4. Unsupported / Empty Question Tests
    # -----------------------------------------

    def test_empty_question(self):
        result = answer_question("")

        self.assertEqual(
            result["answer"],
            "Please enter a question."
        )

        self.assertEqual(result["sources"], [])
        self.assertEqual(result["retrieved_documents"], [])

    def test_unknown_section_detection(self):
        self.assertIsNone(
            detect_section(
                "Tell me about something unrelated to the university."
            )
        )

    def test_unknown_question_response_structure(self):
        result = self.check_answer(
            "What is the university's favorite color?"
        )

        # This checks the response structure only.
        # It does not assume that semantic search must reject the question.

    def test_undergraduate_admission_only(self):
        result = answer_question(
            "What documents are required for undergraduate admission?"
        )

        answer = result["answer"]

        self.assertIn("High School Certificate", answer)
        self.assertNotIn("Master's:", answer)
        self.assertNotIn("Doctoral:", answer)

    def test_masters_admission_only(self):
        result = answer_question(
            "What documents are required for Master's admission?"
        )

        answer = result["answer"]

        self.assertIn("Bachelor's Degree", answer)
        self.assertNotIn("Undergraduate:", answer)
        self.assertNotIn("Doctoral:", answer)

    def test_doctoral_admission_only(self):
        result = answer_question(
            "What documents are required for doctoral admission?"
        )

        answer = result["answer"]

        self.assertIn("Master's Degree", answer)
        self.assertNotIn("Undergraduate:", answer)
        self.assertNotIn("Master's:", answer)


if __name__ == "__main__":
    unittest.main(verbosity=2)
