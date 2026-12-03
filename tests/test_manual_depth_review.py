from copy import deepcopy

import pytest

from manual_depth_review import audit_reviews


def run(observations, **overrides):
    row = dict(file="clip.mp4", sha256="abc", duration=5, source_identity_group="source:p1",
               evaluation_group="development", source_family="mendeley")
    row.update(overrides)
    export = dict(schema="manual_depth_observations_v1", observations=observations)
    return audit_reviews([row], [export])


def observation(**overrides):
    item = dict(schema="manual_depth_observation_v1", file="clip.mp4", source_sha256="abc",
                start=1, end=4, reviewer="Ana", label="sufficient", notes="Referencias visibles")
    item.update(overrides)
    return item


def test_repeated_export_is_not_second_reviewer():
    item = observation()
    result = run([item, deepcopy(item)])
    assert result["intervals"][0]["status"] == "second_review_needed"


def test_alias_case_and_whitespace_do_not_create_independence():
    other = observation()
    other["reviewer"] = " ANA "
    assert run([observation(), other])["intervals"][0]["distinct_reviewer_aliases"] == 1


def test_agreement_never_auto_approves():
    other = observation()
    other["reviewer"] = "Luis"
    report = run([observation(), other])
    assert report["intervals"][0]["status"] == "agreement_pending_independence_check"
    assert not report["training_approved"]
    assert not report["intervals"][0]["independent_review_validated"]


@pytest.mark.parametrize("same_reviewer,status", [(False, "disagreement"), (True, "reviewer_revision_requires_resolution")])
def test_conflicts_are_not_majority_voted(same_reviewer, status):
    other = observation()
    other.update(reviewer="Ana" if same_reviewer else "Luis", label="insufficient")
    assert run([observation(), other])["intervals"][0]["status"] == status


@pytest.mark.parametrize("field,value", [("source_sha256", "changed"), ("start", float("nan")),
                                       ("end", 6), ("start", True), ("label", "good"), ("notes", "")])
def test_invalid_observations_are_rejected(field, value):
    item = observation()
    item[field] = value
    report = run([item])
    assert len(report["rejected_observations"]) == 1
    assert not report["intervals"]


def test_catalog_reserve_cannot_be_overridden_by_export():
    item = observation()
    item.update(evaluation_group="development", training_approved=True)
    report = run([item], evaluation_group="reserved_unscored")
    assert "reserved_for_evaluation_only" in report["intervals"][0]["blockers"]
    assert not report["intervals"][0]["training_approved"]


def test_different_boundaries_are_not_silently_combined():
    other = observation()
    other.update(reviewer="Luis", end=3.99)
    report = run([observation(), other])
    assert len(report["intervals"]) == 2
    assert all(item["status"] == "second_review_needed" for item in report["intervals"])


def test_synthetic_cannot_be_human_truth():
    assert run([observation()], synthetic=True)["rejected_observations"]


def test_empty_real_exports_do_not_invent_labels():
    assert run([])["intervals"] == []


@pytest.mark.parametrize("metadata,blocker", [
    ({"duplicate_of": "original.mp4"}, "duplicate_file"),
    ({"evaluation_group": "quarantined_seen"}, "quarantined_identity"),
    ({"source_family": "hf_real"}, "source_rights_not_verified"),
    ({"source_identity_group": None}, "identity_group_not_verified"),
    ({"source_family": "new_cohort", "source_rights_verified": False}, "source_rights_not_verified"),
    ({"source_identity_group": "conservative-session-group", "source_identity_verified": False}, "identity_group_not_verified"),
])
def test_provenance_exclusions_survive_manual_labels(metadata, blocker):
    report = run([observation()], **metadata)
    assert blocker in report["intervals"][0]["blockers"]


def test_unrecognised_export_is_not_silently_empty():
    with pytest.raises(ValueError):
        audit_reviews([], [{"schema": "unknown", "observations": []}])
