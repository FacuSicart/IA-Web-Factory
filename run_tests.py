import os
import subprocess
import sys
import uuid


def main() -> int:
    os.environ["USE_MOCK_LLM"] = "true"
    os.environ.setdefault("OPENAI_API_KEY", "")
    basetemp = os.path.abspath(f"tmp/pytest-basetemp-{uuid.uuid4().hex}")
    os.environ.setdefault("TMP", basetemp)
    os.environ.setdefault("TEMP", basetemp)
    print("Running AI Web Factory test suite in mock mode...", flush=True)
    args = sys.argv[1:]
    if not any(arg.startswith("--basetemp") for arg in args):
        args = ["--basetemp", basetemp, *args]
    if not any(arg.startswith("tmp_path_retention_policy") for arg in args):
        args = ["-o", "tmp_path_retention_policy=all", *args]
    result = subprocess.run([sys.executable, "-m", "pytest", *args])
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
