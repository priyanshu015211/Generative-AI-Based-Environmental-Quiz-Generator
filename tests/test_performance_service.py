from src.analytics.performance_service import build_attempt_record, build_performance_summary


def test_attempt_record_does_not_retain_answers_or_explanations():
    session = {"mode": "CURRICULUM", "topic": "Algorithms", "course_code": "C1", "course_title": "Algorithms", "learner_id": "learner-1"}
    result = {
        "score": 1,
        "total": 1,
        "accuracy": 1.0,
        "results": [{
            "question_id": "q1",
            "selected_answer": "A",
            "correct_answer": "A",
            "explanation": "private review detail",
            "is_correct": True,
            "course_code": "C1",
            "module_number": 1,
            "module_title": "Module 1",
            "concept": "Big O",
        }],
    }

    record = build_attempt_record(learner_id="learner-1", quiz_id="quiz-1", session=session, result=result)
    question = record["question_results"][0]

    assert record["learner_id"] == "learner-1"
    assert question["concept"] == "Big O"
    assert "selected_answer" not in question
    assert "correct_answer" not in question
    assert "explanation" not in question


def test_empty_performance_summary_returns_zero_metrics():
    summary = build_performance_summary([])

    assert summary["overall"]["attempt_count"] == 0
    assert summary["overall"]["questions_answered"] == 0
    assert summary["overall"]["accuracy_percent"] == 0
    assert summary["curriculum"]["weak_concepts"] == []
    assert summary["recent_attempts"] == []


def test_concept_needs_two_questions_before_weakness_classification():
    attempts = [{
        "attempt_id": "a1",
        "mode": "CURRICULUM",
        "course_code": "C1",
        "course_title": "Algorithms",
        "question_results": [{
            "course_code": "C1",
            "course_title": "Algorithms",
            "semester": 4,
            "module_number": 1,
            "module_title": "Foundations",
            "concept": "Complexity",
            "is_correct": False,
        }],
    }]

    concept = build_performance_summary(attempts)["curriculum"]["concepts"][0]
    assert concept["status"] == "MORE_DATA"
    assert concept["questions_answered"] == 1


def test_evs_attempts_are_summarised_by_topic_and_concept():
    attempt = {
        "attempt_id": "evs-1",
        "learner_id": "learner-evs",
        "mode": "EVS",
        "topic": "Biodiversity and Habitats",
        "topic_id": "BIODIVERSITY_HABITATS",
        "education_system": "SCHOOL",
        "score": 1,
        "total": 2,
        "accuracy_percent": 50.0,
        "question_results": [
            {"topic": "Biodiversity and Habitats", "topic_id": "BIODIVERSITY_HABITATS", "concept": "Biodiversity", "concept_id": "BIODIVERSITY", "is_correct": True},
            {"topic": "Biodiversity and Habitats", "topic_id": "BIODIVERSITY_HABITATS", "concept": "Biodiversity", "concept_id": "BIODIVERSITY", "is_correct": False},
        ],
    }
    summary = build_performance_summary([attempt])
    assert summary["evs"]["attempt_count"] == 1
    assert summary["evs"]["questions_answered"] == 2
    assert summary["evs"]["topics"][0]["topic"] == "Biodiversity and Habitats"
    assert summary["evs"]["concepts"][0]["status"] == "NEEDS_REVIEW"
    assert summary["evs"]["weak_concepts"][0]["concept"] == "Biodiversity"
