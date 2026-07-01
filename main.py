import argparse

from core.orchestrator import run_pipeline


def main():
    parser = argparse.ArgumentParser(description="AI Web Factory MVP")
    parser.add_argument(
        "--workspace",
        default=None,
        metavar="NAME",
        help="Workspace name (created if not exists). Default: 'default'.",
    )
    args = parser.parse_args()
    workspace_name = args.workspace or "default"
    run_pipeline(workspace_name=workspace_name)


if __name__ == "__main__":
    main()
