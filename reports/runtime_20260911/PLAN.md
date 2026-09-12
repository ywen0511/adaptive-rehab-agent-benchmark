# Offline execution and publication integration

Owner approved completing implementation and offline tests, not live calls/GPU/upload.
No new scientific experiment, reward, data use, dependency install or credentials.

Plan: implement lazy gated local-Transformers and official CLI transports; durable
request reservation/response journal and resume; private HF publication with optimistic
concurrency, immutable downloads, hash verification and interruption recovery; test with
injected doubles only. Connect saved responses to existing M1 scoring/replay. Preserve
all prior evidence and frozen inputs. Update English handoff and pending release checklist.
Build a new upload snapshot after checks; earlier snapshots remain historical.

Resources: new explicitly named runtime preparation phase, <=600 seconds cumulative,
<=120 seconds/command, one compute child, single numerical threads, <=1280 MiB child
RSS, total target <2 GiB. Reuse existing isolated dependencies. No torch import, model
download, CLI invocation, authenticated Hub use or remote run in this phase. Public
official documentation access only. Same-machine isolated acceptance, not Linux/GPU.
