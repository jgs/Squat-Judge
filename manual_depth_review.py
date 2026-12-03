"""Audit exported human observations without approving labels or changing weights."""

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path


LABELS = {"sufficient", "insufficient", "not_evaluable"}


def audit_reviews(catalog, exports):
    """Use catalog provenance as authority; matching aliases do not prove independence."""
    rows = catalog["rows"] if isinstance(catalog, dict) else catalog
    by_file = {row["file"]: row for row in rows}
    groups = defaultdict(list)
    rejected = []
    count = 0
    for export in exports:
        if export.get("schema") != "manual_depth_observations_v1" or not isinstance(export.get("observations"), list):
            raise ValueError("Formato de exportación no reconocido")
        for observation in export["observations"]:
            count += 1
            try:
                if not isinstance(observation, dict):
                    raise ValueError("Observación mal formada")
                row = by_file.get(observation.get("file"))
                if row is None:
                    raise ValueError("Archivo fuera del catálogo")
                if observation.get("schema") != "manual_depth_observation_v1":
                    raise ValueError("Esquema de observación no reconocido")
                if not row.get("sha256") or observation.get("source_sha256") != row["sha256"]:
                    raise ValueError("La huella no coincide con el catálogo")
                start, end = observation.get("start"), observation.get("end")
                if any(type(v) not in (int, float) or not math.isfinite(v) for v in (start, end)):
                    raise ValueError("Intervalo no numérico o no finito")
                duration = row.get("duration")
                if duration is None or not math.isfinite(duration) or not 0 <= start < end <= duration:
                    raise ValueError("Intervalo fuera del vídeo")
                reviewer = observation.get("reviewer")
                notes = observation.get("notes")
                if not isinstance(reviewer, str) or not reviewer.strip() or not isinstance(notes, str) or not notes.strip():
                    raise ValueError("Faltan revisor o evidencia")
                if observation.get("label") not in LABELS:
                    raise ValueError("Etiqueta desconocida")
                if row.get("synthetic") and observation["label"] != "not_evaluable":
                    raise ValueError("El sintético no es evidencia humana")
                key = (row["file"], start, end)
                groups[key].append((reviewer.strip().casefold(), observation["label"]))
            except (ValueError, TypeError) as exc:
                rejected.append({"observation_number": count, "reason": str(exc)})

    intervals = []
    for (file, start, end), observations in sorted(groups.items()):
        row = by_file[file]
        reviewers = defaultdict(set)
        for reviewer, label in observations:
            reviewers[reviewer].add(label)
        labels = set().union(*reviewers.values())
        if any(len(values) > 1 for values in reviewers.values()):
            status = "reviewer_revision_requires_resolution"
        elif len(labels) > 1:
            status = "disagreement"
        elif labels == {"not_evaluable"}:
            status = "not_evaluable"
        elif len(reviewers) < 2:
            status = "second_review_needed"
        else:
            status = "agreement_pending_independence_check"
        blockers = ["independent_review_not_verified", "training_not_approved"]
        if row.get("evaluation_group") == "reserved_unscored":
            blockers.append("reserved_for_evaluation_only")
        if row.get("evaluation_group") == "quarantined_seen":
            blockers.append("quarantined_identity")
        if row.get("duplicate_of"):
            blockers.append("duplicate_file")
        if row.get("synthetic"):
            blockers.append("synthetic")
        if row.get("source_family") in {"hf_real", "github_stress"} or row.get("source_rights_verified") is False:
            blockers.append("source_rights_not_verified")
        if not row.get("source_identity_group") or row.get("source_identity_verified") is False:
            blockers.append("identity_group_not_verified")
        intervals.append({
            "file": file, "source_sha256": row["sha256"], "start": start, "end": end,
            "source_identity_group": row.get("source_identity_group"),
            "evaluation_group": row.get("evaluation_group"), "status": status,
            "distinct_reviewer_aliases": len(reviewers), "observed_labels": sorted(labels),
            "blockers": blockers, "independent_review_validated": False, "training_approved": False,
        })
    return {
        "schema": "manual_depth_review_audit_v1", "input_observations": count,
        "rejected_observations": rejected, "intervals": intervals,
        "independent_review_validated": False, "training_approved": False,
        "interval_matching": "Exact file and start/end seconds; different boundaries require manual reconciliation.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--observations", type=Path, nargs="*", default=[])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
    exports = [json.loads(path.read_text(encoding="utf-8")) for path in args.observations]
    report = audit_reviews(catalog, exports)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(report['intervals'])} intervalos; {len(report['rejected_observations'])} observaciones rechazadas")
    return 1 if report["rejected_observations"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
