import argparse
import json
import sys
from pathlib import Path

from .pipeline import inspect_dataset, train, predict, evaluate
from .control import Store, Settings, resources, authorize_provider
from .review import create_manifest, verify_manifest
from .curation import decide, decide_sample, materialize
from .review_log import ReviewLog
from .configuration import ConfigStore
from .runner import run_inspection
from .optimization import optimize
from .acceptance import assess
from .plans import PlanStore
from .jobs import InspectionJobs
from .monitor import Monitor
from .recovery import Recovery
from .tabular import train_csv, evaluate_csv, predict_row


def main():
    parser = argparse.ArgumentParser(description="AutoTopic local image classifier")
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("inspect", help="Inspect a labelled image directory")
    scan.add_argument("dataset", type=Path)
    fit = sub.add_parser("train", help="Train and evaluate a baseline")
    fit.add_argument("dataset", type=Path)
    fit.add_argument("output", type=Path)
    fit.add_argument("--seed", type=int, default=42)
    fit.add_argument("--groups", type=Path, help="CSV mapping paths to related groups")
    optimization = sub.add_parser("optimize", help="Compare bounded local image classifiers")
    optimization.add_argument("dataset", type=Path)
    optimization.add_argument("output", type=Path)
    optimization.add_argument("--seed", type=int, default=42)
    optimization.add_argument("--max-files", type=int, default=2000)
    optimization.add_argument("--groups", type=Path, help="CSV mapping paths to related groups")
    infer = sub.add_parser("predict", help="Predict an image with a locally trained model")
    infer.add_argument("model", type=Path)
    infer.add_argument("image", type=Path)
    evaluation = sub.add_parser("evaluate", help="Evaluate trusted model on separately supplied data")
    evaluation.add_argument("model", type=Path)
    evaluation.add_argument("training_report", type=Path)
    evaluation.add_argument("dataset", type=Path)
    evaluation.add_argument("output", type=Path)
    check = sub.add_parser("assess", help="Check evaluation metrics against recorded thresholds")
    check.add_argument("evaluation", type=Path)
    check.add_argument("criteria", type=Path)
    check.add_argument("output", type=Path)
    manifest = sub.add_parser("manifest", help="Record local dataset provenance and inspection")
    manifest.add_argument("dataset", type=Path)
    manifest.add_argument("output", type=Path)
    manifest.add_argument("--source", required=True)
    manifest.add_argument("--rights", required=True)
    verify = sub.add_parser("manifest-verify", help="Compare a local dataset with a manifest")
    verify.add_argument("dataset", type=Path)
    verify.add_argument("manifest", type=Path)
    decision = sub.add_parser("review-decide", help="Record a decision for an inspected issue index")
    decision.add_argument("dataset", type=Path)
    decision.add_argument("database", type=Path)
    decision.add_argument("project")
    decision.add_argument("issue_index", type=int)
    decision.add_argument("decision", choices=("quarantine", "retain", "reopen"))
    decision.add_argument("--rationale", required=True)
    sample = sub.add_parser("review-sample", help="Review a usable image by its dataset-relative path")
    sample.add_argument("dataset", type=Path)
    sample.add_argument("database", type=Path)
    sample.add_argument("project")
    sample.add_argument("path")
    sample.add_argument("decision", choices=("quarantine", "retain", "reopen"))
    sample.add_argument("--rationale", required=True)
    history = sub.add_parser("review-history")
    history.add_argument("database", type=Path)
    history.add_argument("project")
    curated = sub.add_parser("curate", help="Copy validated data to a new reviewed snapshot")
    curated.add_argument("dataset", type=Path)
    curated.add_argument("output", type=Path)
    curated.add_argument("database", type=Path)
    curated.add_argument("project")
    curated.add_argument("--source", required=True)
    curated.add_argument("--rights", required=True)
    config = sub.add_parser("config-show")
    config.add_argument("database", type=Path)
    configset = sub.add_parser("config-set")
    configset.add_argument("database", type=Path)
    configset.add_argument("--mode", choices=("FREE_ONLY", "OFFLINE_LOCAL"), required=True)
    configset.add_argument("--compute", choices=("AUTO", "CPU"), default="AUTO")
    run = sub.add_parser("run-inspection", help="Run a local inspection with project state")
    run.add_argument("database", type=Path)
    run.add_argument("project")
    run.add_argument("dataset", type=Path)
    plan = sub.add_parser("plan-create", help="Create a single-inspection plan")
    plan.add_argument("database", type=Path)
    plan.add_argument("project")
    plan.add_argument("--max-attempts", type=int, default=1)
    planview = sub.add_parser("plan-show")
    planview.add_argument("database", type=Path)
    planview.add_argument("project")
    job = sub.add_parser("job-create", help="Create an inspection job")
    job.add_argument("database", type=Path)
    job.add_argument("project")
    job.add_argument("dataset", type=Path)
    for name in ("job-run", "job-show", "job-cancel"):
        command = sub.add_parser(name)
        command.add_argument("database", type=Path)
        command.add_argument("job")
    dashboard = sub.add_parser("dashboard", help="Run the local dashboard")
    dashboard.add_argument("database", type=Path)
    dashboard.add_argument("--port", type=int, default=8787)
    monitor = sub.add_parser("monitor-scan", help="Detect inspection incidents")
    monitor.add_argument("database", type=Path)
    incidents = sub.add_parser("incident-list")
    incidents.add_argument("database", type=Path)
    incidents.add_argument("--status", choices=("OPEN", "RESOLVED"))
    recover = sub.add_parser("recover-inspection", help="Retry an expired read-only inspection")
    recover.add_argument("database", type=Path)
    recover.add_argument("incident")
    recovery_log = sub.add_parser("recovery-list")
    recovery_log.add_argument("database", type=Path)
    tabtrain = sub.add_parser("tabular-train", help="Train a local CSV baseline")
    tabtrain.add_argument("dataset", type=Path)
    tabtrain.add_argument("output", type=Path)
    tabtrain.add_argument("--target", required=True)
    tabtrain.add_argument("--task", choices=("classification", "regression"), required=True)
    tabtrain.add_argument("--seed", type=int, default=42)
    tabeval = sub.add_parser("tabular-evaluate", help="Evaluate a trusted tabular model")
    tabeval.add_argument("model", type=Path)
    tabeval.add_argument("dataset", type=Path)
    tabeval.add_argument("output", type=Path)
    tabpredict = sub.add_parser("tabular-predict", help="Predict with a trusted tabular model")
    tabpredict.add_argument("model", type=Path)
    tabpredict.add_argument("--row-json", required=True)
    sub.add_parser("resources", help="Show selected compute")
    create = sub.add_parser("project-create", help="Create a persistent project specification")
    create.add_argument("database", type=Path)
    create.add_argument("--objective", required=True)
    create.add_argument("--intended-use", required=True)
    create.add_argument("--task", default="image_classification")
    show = sub.add_parser("project-show")
    show.add_argument("database", type=Path)
    show.add_argument("id")
    change = sub.add_parser("project-transition")
    change.add_argument("database", type=Path)
    change.add_argument("id")
    change.add_argument("state")
    change.add_argument("--revision", type=int, required=True)
    args = parser.parse_args()
    try:
        # All currently implemented commands are local; external providers are denied.
        authorize_provider(Settings(), "local")
        if args.command == "inspect":
            result = inspect_dataset(args.dataset)[1]
        elif args.command == "train":
            result = train(args.dataset, args.output, args.seed, args.groups)
        elif args.command == "optimize":
            result = optimize(args.dataset, args.output, args.seed, args.max_files, args.groups)
        elif args.command == "predict":
            result = predict(args.model, args.image)
        elif args.command == "evaluate":
            result = evaluate(args.model, args.training_report, args.dataset, args.output)
        elif args.command == "assess":
            result = assess(args.evaluation, args.criteria, args.output)
            print(json.dumps(result, indent=2))
            return 0 if result["thresholds_met"] else 1
        elif args.command == "manifest":
            result = create_manifest(args.dataset, args.output, args.source, args.rights)
        elif args.command == "manifest-verify":
            result = verify_manifest(args.dataset, args.manifest)
            print(json.dumps(result, indent=2))
            return 0 if result["matches"] else 1
        elif args.command == "review-decide":
            result = {"decision_id": decide(args.dataset, args.database, args.project, args.issue_index, args.decision, args.rationale)}
        elif args.command == "review-sample":
            result = {"decision_id": decide_sample(args.dataset, args.database, args.project, args.path, args.decision, args.rationale)}
        elif args.command == "review-history":
            result = ReviewLog(args.database).list(args.project)
        elif args.command == "curate":
            result = materialize(args.dataset, args.output, args.database, args.project, args.source, args.rights)
        elif args.command in {"config-show", "config-set"}:
            config = ConfigStore(args.database)
            settings = config.get() if args.command == "config-show" else config.save({"mode": args.mode, "compute": args.compute, "max_external_inr": 0})
            result = {"mode": settings.mode.value, "compute": settings.compute, "max_external_inr": settings.max_external_inr}
        elif args.command == "run-inspection":
            result = run_inspection(args.database, args.project, args.dataset)
        elif args.command == "plan-create":
            result = PlanStore(args.database).save(args.project, {"steps": ["inspect"], "max_attempts": args.max_attempts})
        elif args.command == "plan-show":
            result = PlanStore(args.database).get(args.project)
        elif args.command == "job-create":
            result = {"job_id": InspectionJobs(args.database).create(args.project, args.dataset)}
        elif args.command in {"job-run", "job-show", "job-cancel"}:
            jobs = InspectionJobs(args.database)
            result = {"job-run": jobs.run, "job-show": jobs.get, "job-cancel": jobs.cancel}[args.command](args.job)
            if args.command == "job-run":
                print(json.dumps(result, indent=2))
                return 0 if result["status"] == "SUCCEEDED" else 1
        elif args.command == "dashboard":
            if not 1024 <= args.port <= 65535:
                raise ValueError("port must be between 1024 and 65535")
            import uvicorn
            from .web import create_app
            uvicorn.run(create_app(args.database), host="127.0.0.1", port=args.port)
            return 0
        elif args.command == "monitor-scan":
            result = Monitor(args.database).scan()
        elif args.command == "incident-list":
            result = Monitor(args.database).list(args.status)
        elif args.command == "recover-inspection":
            result = Recovery(args.database).recover(args.incident)
            print(json.dumps(result, indent=2))
            return 0 if result["status"] == "SUCCEEDED" else 1
        elif args.command == "recovery-list":
            result = Recovery(args.database).list()
        elif args.command == "tabular-train":
            result = train_csv(args.dataset, args.output, args.target, args.task, args.seed)
        elif args.command == "tabular-evaluate":
            result = evaluate_csv(args.model, args.dataset, args.output)
        elif args.command == "tabular-predict":
            result = predict_row(args.model, json.loads(args.row_json))
        elif args.command == "resources":
            result = {"settings": {"mode": Settings().mode.value, "compute": Settings().compute,
                                    "max_external_inr": Settings().max_external_inr}, **resources()}
        elif args.command == "project-create":
            identifier = Store(args.database).create({"objective": args.objective, "intended_use": args.intended_use, "task": args.task})
            result = Store(args.database).get(identifier)
        elif args.command == "project-show":
            result = Store(args.database).get(args.id)
        else:
            result = Store(args.database).transition(args.id, args.state, args.revision)
        print(json.dumps(result, indent=2))
    except (ValueError, OSError, PermissionError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
