from pathlib import Path

APP = (Path(__file__).parents[1] / "app.py").read_text(encoding="utf-8")

def test_six_independent_stage_labels_exist():
    for label in ["Workflow Overview", "Upload Dataset", "Review Analytics",
                  "Fee Explainer + Weekly Product Pulse", "Approval & Publish",
                  "Activity & Completion"]:
        assert label in APP

def test_stage_rendering_is_separate_not_one_shared_upload_block():
    for stage in ["Review Analytics", "Fee Explainer + Weekly Product Pulse",
                  "Approval & Publish", "Activity & Completion"]:
        assert f"elif nav==PAGES[{PAGES_INDEX[stage]}]:" in APP

PAGES_INDEX = {
    "Review Analytics": 2,
    "Fee Explainer + Weekly Product Pulse": 3,
    "Approval & Publish": 4,
    "Activity & Completion": 5,
}

def test_approval_and_publish_are_explicit_actions():
    assert "Approve exact version" in APP
    assert "Reject" in APP
    assert "Save draft" in APP
    assert "Publish approved version" in APP

def test_rating_and_sentiment_visual_categories_exist():
    assert "#E64B4B" in APP and "#F28C28" in APP and "#38B86B" in APP
    assert "class=\"positive\"" in APP
    assert "class=\"pain\"" in APP
    assert "class=\"neutral\"" in APP
