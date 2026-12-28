"""Publish Fabric items from a git folder to a workspace with fabric-cicd.

Usage (in CI, authenticated as a service principal via azure/login or env vars):
    python deploy.py --workspace-id <guid> --environment TEST --repo-dir ./fabric
"""

from __future__ import annotations

import argparse

from fabric_cicd import FabricWorkspace, publish_all_items, unpublish_all_orphan_items


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--workspace-id", required=True)
    p.add_argument("--environment", required=True, choices=["DEV", "TEST", "PROD"])
    p.add_argument("--repo-dir", default="./fabric")
    args = p.parse_args()

    ws = FabricWorkspace(
        workspace_id=args.workspace_id,
        environment=args.environment,          # selects values in parameter.yml
        repository_directory=args.repo_dir,
        # TODO: add Lakehouse, SemanticModel, Report as needed
        item_type_in_scope=["Notebook", "DataPipeline", "Environment"],
    )
    publish_all_items(ws)
    # TODO: decide whether to delete items that are no longer in git. Safer in TEST than PROD.
    unpublish_all_orphan_items(ws)


if __name__ == "__main__":
    main()
