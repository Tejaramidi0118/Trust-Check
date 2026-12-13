from huggingface_hub import HfApi, SpaceHardware, CommitOperationAdd
from dotenv import dotenv_values
from pathlib import Path
import hashlib, sys

api = HfApi(token=dotenv_values("../../.env")["HF_TOKEN"])
repo = "TejaRamidi/trustcheck-screening-pilot"
zero = SpaceHardware.ZERO_A10G


def status():
    r = api.get_space_runtime(repo)
    print(r.stage, r.hardware, r.requested_hardware)
    return r


if __name__ == "__main__":
    cmd = sys.argv[1]
    try:
        if cmd == "create":
            d = api.whoami()
            assert d["name"] == repo.split("/")[0] and not d["isPro"]
            print(zero.value)
            print(
                api.create_repo(
                    repo,
                    repo_type="space",
                    space_sdk="gradio",
                    space_hardware=zero,
                    private=False,
                )
            )
        r = status()
        if cmd == "publish":
            assert (r.requested_hardware or r.hardware) == zero
            ops = []
            for line in Path("manifest.sha256").read_text().splitlines():
                digest, path = line.split()
                b = Path(path).read_bytes()
                assert hashlib.sha256(b).hexdigest() == digest
                ops.append(
                    CommitOperationAdd(path_in_repo=Path(path).name, path_or_fileobj=b)
                )
            assert len(ops) == 7
            print(
                api.create_commit(
                    repo_id=repo,
                    repo_type="space",
                    operations=ops,
                    commit_message="Add Frontier and GPTTrace screening pilot",
                ).oid
            )
    except Exception as e:
        print(type(e).__name__, str(e)[:400])
        sys.exit(1)
