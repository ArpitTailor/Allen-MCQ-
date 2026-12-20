import os
import sys
import tempfile
import uuid
import pytest
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app import create_app  # noqa: E402
from database import mongo_manager  # noqa: E402
from pdf_processor import PDFProcessingPipeline  # noqa: E402


def _create_sample_allens_pdf(path: str) -> None:
    c = canvas.Canvas(path, pagesize=letter)
    pages = [
        # Page 1: Publisher boilerplate (should be excluded)
        [
            "KEYNOTES AND CHARACTERISTICS WITH COMPARISONS",
            "Published by B. Jain Publishers (P) Ltd.",
            "ISBN 978-81-319-0000-0. Printed in India.",
            "All rights reserved. No part of this publication may be reproduced.",
            "First Edition. Reprint Edition 2020. Copyright 1998.",
        ],
        # Page 2: Aconitum Napellus
        [
            "ACONITUM NAPELLUS (Monkshood)",
            "Mind.— Great fear and anxiety of mind, with great nervous excitability; fears death, predicts the day he will die.",
            "Complaints caused by exposure to dry, cold winds, dry north or west winds, or sudden check of perspiration.",
            "Physical Generals: Sudden, violent, acute onset with intense restlessness and tossing about in agony.",
            "Modalities: Aggravation: Evening and night, warm room, lying on affected side, dry cold winds.",
            "Amelioration: In the open air, after perspiration sets in.",
            "Relations: Complementary: Coffea, Sulphur. Compare: Belladonna, Chamomilla.",
        ],
        # Page 3: Arsenicum Album
        [
            "ARSENICUM ALBUM (White Oxide of Arsenic)",
            "Mind.— Great anguish and restlessness; changes place continually; fears death and believes it useless to take medicine.",
            "Physical Generals: Great prostration with rapid sinking of vital forces; burning pains relieved by heat.",
            "Thirst for small quantities of cold water often, drinks frequently but little at a time.",
            "Modalities: Aggravation: After midnight (1 to 2 a.m.), from cold drinks or cold food, seashore.",
            "Amelioration: From heat in general, warm drinks, elevating the head.",
            "Relations: Complementary: Allium sativum, Phosphorus. Antidote: Hepar sulph.",
        ],
        # Page 4: Belladonna
        [
            "BELLADONNA (Deadly Nightshade)",
            "Head.— Rush of blood to head and face; throbbing carotids; headache worse from light, noise, and jarring.",
            "Keynote: Sudden onset and sudden disappearance of pains; hot red skin, dilated pupils, strawberry tongue.",
            "Modalities: Aggravation: Touch, motion, noise, draught of air, 3 p.m., lying down.",
            "Amelioration: Semi-erect posture, resting in a dark quiet room.",
            "Relations: Complementary: Calcarea carbonica. Follows well: Aconitum.",
        ],
        # Page 5: Pulsatilla Nigricans
        [
            "PULSATILLA NIGRICANS (Wind Flower)",
            "Mind.— Mild, gentle, yielding disposition; weeps easily when telling her symptoms; craves sympathy and consolation.",
            "Physical Generals: Thirstlessness with nearly all complaints; changeable shifting symptoms; rich fatty food disagrees.",
            "Modalities: Aggravation: Warm close room, evening, after eating rich fatty food, letting feet hang down.",
            "Amelioration: Open cool air, gentle motion, cold applications, cold food and drinks.",
            "Relations: Complementary: Kali muriaticum, Silicea. Antidote: Chamomilla.",
        ],
        # Page 6: Bowel Nosodes
        [
            "BOWEL NOSODES",
            "MORGAN PURE (Paterson)",
            "Keynote: Congestion is the keynote of Morgan pure; passive venous congestion of skin, liver, and portal system.",
            "Skin.— Eczema, itching worse from heat and at night, dry hot skin eruptions around flexures.",
            "Relations: Compare: Sulphur, Graphites, Calcarea carbonica in chronic skin affections.",
        ],
        # Page 7: Repertorial Index
        [
            "REPERTORIAL INDEX",
            "Fear of death, predicts the day: Acon., Ars.",
            "Thirst, small quantities often: Ars., Chin.",
            "Thirstlessness during fever: Puls., Gels., Apis.",
            "Headache, throbbing, worse jar and light: Bell., Glon.",
            "Congestion, portal and cutaneous: Morgan pure, Sulph.",
        ],
    ]

    for lines in pages:
        y = 740
        for line in lines:
            c.drawString(50, y, line)
            y -= 24
        c.showPage()
    c.save()


@pytest.fixture(scope="module")
def app_client():
    db_name = f"test_allens_{uuid.uuid4().hex[:8]}"
    app = create_app(
        test_config={
            "TESTING": True,
            "MONGO_URI": os.getenv("MONGO_URI", "mongodb://localhost:27017/"),
            "MONGO_DB_NAME": db_name,
            "LLM_PROVIDER": "local",
            "OCR_ENABLED": False,
        }
    )
    if not mongo_manager.ping():
        pytest.skip("MongoDB is not reachable on localhost:27017")

    with tempfile.TemporaryDirectory() as tmpdir:
        pdf_path = os.path.join(tmpdir, "Allen's Keynotes.pdf")
        _create_sample_allens_pdf(pdf_path)
        pipeline = PDFProcessingPipeline(db=mongo_manager.db, ocr_enabled=False)
        doc = pipeline.register_pdf(pdf_path, "Allen's Keynotes.pdf", uploaded_by="pytest")
        pipeline.process_document_sync(doc["document_id"], force=True)

        with app.test_client() as client:
            yield client, doc["document_id"]

    if mongo_manager.client is not None:
        mongo_manager.client.drop_database(db_name)


def test_pdf_extraction_excludes_boilerplate_and_categorizes(app_client):
    client, doc_id = app_client
    res = client.get(f"/api/pdf/status/{doc_id}")
    assert res.status_code == 200
    doc = res.get_json()["document"]
    assert doc["status"] == "completed"
    assert doc["total_pages"] == 7
    assert doc["processed_pages"] == 7
    assert doc["excluded_pages"] == 1  # Page 1 publisher info excluded
    assert doc["extracted_chunks"] >= 6

    topics_res = client.get("/api/topics")
    assert topics_res.status_code == 200
    cat_names = {c["name"] for c in topics_res.get_json()["categories"]}
    assert "Bowel Nosodes" in cat_names
    assert "Repertorial Index" in cat_names
    assert "Modalities" in cat_names

    chapters_res = client.get("/api/chapters")
    assert chapters_res.status_code == 200
    remedies = chapters_res.get_json()["remedies"]
    assert any("Aconitum" in r for r in remedies)
    assert any("Arsenicum" in r for r in remedies)
    assert any("Belladonna" in r for r in remedies)


def test_unlimited_mcq_practice_feedback_explanation_and_submit(app_client):
    client, _doc_id = app_client

    # Guest auth
    auth_res = client.post("/api/auth/guest", json={})
    assert auth_res.status_code == 200
    token = auth_res.get_json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Fetch first batch
    q_res = client.get("/api/mcq/questions?mode=unlimited&batch_size=6", headers=headers)
    assert q_res.status_code == 200
    q_data = q_res.get_json()
    attempt_id = q_data["attempt_id"]
    questions = q_data["questions"]
    assert len(questions) >= 4
    for q in questions:
        assert set(q["options"].keys()) == {"A", "B", "C", "D"}
        assert q["page_number"] >= 2  # Never from excluded page 1

    # Answer first question & verify lock + instant feedback
    q0 = questions[0]
    ans_res = client.post(
        "/api/mcq/answer",
        json={"attempt_id": attempt_id, "question_uid": q0["question_uid"], "selected_option": "A"},
        headers=headers,
    )
    assert ans_res.status_code == 200
    ans_data = ans_res.get_json()
    assert ans_data["locked"] is True
    assert ans_data["correct_option"] in ("A", "B", "C", "D")
    assert ans_data["message"] in ("Correct Answer!", "Incorrect Answer!")
    assert str(q0["page_number"]) in ans_data["explanation"]

    # Re-answering the same question returns locked state without changing answer
    re_ans = client.post(
        "/api/mcq/answer",
        json={"attempt_id": attempt_id, "question_uid": q0["question_uid"], "selected_option": "B"},
        headers=headers,
    )
    assert re_ans.status_code == 200
    assert re_ans.get_json()["already_answered"] is True
    assert re_ans.get_json()["selected_option"] == "A"

    # Show explanation endpoint
    exp_res = client.get(f"/api/mcq/explanation?question_uid={q0['question_uid']}", headers=headers)
    assert exp_res.status_code == 200
    assert exp_res.get_json()["page_number"] == q0["page_number"]

    # Fetch second batch on same attempt_id (unlimited continuation)
    exclude = ",".join(q["question_uid"] for q in questions)
    q_res2 = client.get(
        f"/api/mcq/questions?mode=unlimited&batch_size=4&attempt_id={attempt_id}&exclude_uids={exclude}",
        headers=headers,
    )
    assert q_res2.status_code == 200
    q2_uids = {q["question_uid"] for q in q_res2.get_json()["questions"]}
    assert q2_uids.isdisjoint({q["question_uid"] for q in questions})

    # Submit test
    sub_res = client.post("/api/mcq/submit", json={"attempt_id": attempt_id}, headers=headers)
    assert sub_res.status_code == 200
    summary = sub_res.get_json()["summary"]
    assert summary["attempted_count"] == 1
    assert summary["total_questions"] >= 4
    assert summary["unanswered_count"] == summary["total_questions"] - 1

    # Progress & history endpoints
    prog_res = client.get("/api/user/progress", headers=headers)
    assert prog_res.status_code == 200
    assert prog_res.get_json()["total_attempted"] == 1

    hist_res = client.get("/api/user/history", headers=headers)
    assert hist_res.status_code == 200
    assert len(hist_res.get_json()["attempts"]) >= 1

