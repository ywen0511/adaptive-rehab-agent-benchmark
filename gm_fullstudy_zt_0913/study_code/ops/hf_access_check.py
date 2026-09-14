import json
from huggingface_hub import HfApi
api = HfApi()  # token from HF_TOKEN env; never printed
w = api.whoami()
print("account:", w.get("name"), "| type:", w.get("type"))
print("orgs:", sorted(o.get("name") for o in w.get("orgs", [])))
print("token role:", w.get("auth", {}).get("accessToken", {}).get("role"))
reg = json.load(open("configs/remotes.json"))["hugging_face"]
ok = True
for key in ("input_dataset", "output_dataset"):
    d = reg[key]
    try:
        info = api.repo_info(d["repo_id"], repo_type="dataset", revision=d["revision"])
        print(f"{d['repo_id']}@{d['revision']}: ACCESS OK private={info.private} sha_match={info.sha == d['revision']}")
        ok &= bool(info.private) and info.sha == d["revision"]
    except Exception as e:
        print(f"{d['repo_id']}@{d['revision']}: NO ACCESS -> {type(e).__name__}")
        ok = False
raise SystemExit(0 if ok else 1)
