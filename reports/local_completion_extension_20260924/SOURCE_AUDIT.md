# Source-path audit supplement

Twenty catalog rows were inspected at explicitly recorded snapshots. Seven original
abbreviations resolve to six unique repository commits; the TextWorld engine is a
separately unpinned dependency. New snapshots do not recover missing historical pins.

This is static source inspection, not execution, runtime authentication, an exhaustive
literature review or proof that a metric was never published. Historical reporting
labels are not newly verified here. The original CSV remains unchanged.

## BALROG

Status: `recorded_pin`.

Supports default substitution after action-space membership failure. The wrapper stores rejected candidates; this file alone does not verify every environment's default action or published reporting rates.

- [balrog-ai/BALROG: balrog/environments/env_wrapper.py, lines 82-92](https://github.com/balrog-ai/BALROG/blob/b7afe79e3e4265811cfa985ed7c95c4d1a11e3f5/balrog/environments/env_wrapper.py#L82-L92)
  SHA-256: `a2bb22fc891f4908a5f2a5336cb57b7e1c300e0b9ca06b0c75728c419bf269af`.

## ALFWorld (TextWorld engine)

Status: `dependency_pin_missing`.

The ALFWorld requirement is textworld[pddl]>=1.6.1, not an exact dependency revision. The newly inspected TextWorld step catches ValueError and returns no-effect feedback; internal moves increment in the success path. Turn-budget consumption requires the outer loop, not an assertion about this counter.

- [alfworld/alfworld: requirements.txt, lines 1-2](https://github.com/alfworld/alfworld/blob/aaba6870f86c5be6a08a491f32a50b906227bc3e/requirements.txt#L1-L2)
  SHA-256: `595e39de3b031c7f5d2d3d104ac9b778e407beba4e9842adab13086d3901d817`.
- [microsoft/TextWorld: textworld/envs/pddl/pddl.py, lines 135-168](https://github.com/microsoft/TextWorld/blob/5b4a085fdeb2199a7aac145e1fcdc1adb09947a4/textworld/envs/pddl/pddl.py#L135-L168)
  SHA-256: `3795f5fb7471c7a4551e137267785ffb3e21e49653d17491d6be963b41f454b4`.

## ALFWorld (THOR embodied)

Status: `recorded_pin`.

Controller initializes no-effect feedback and catches dispatch exceptions. This supports an error/no-effect path, not rollback of every partially executed operation.

- [alfworld/alfworld: alfworld/agents/controller/oracle.py, lines 164-172](https://github.com/alfworld/alfworld/blob/aaba6870f86c5be6a08a491f32a50b906227bc3e/alfworld/agents/controller/oracle.py#L164-L172)
  SHA-256: `f55b3fce644eb35f9bc9039da9173e35e7cf9c8b5d5aec3f7419e74f06ec69f5`.
- [alfworld/alfworld: alfworld/agents/controller/oracle.py, lines 328-339](https://github.com/alfworld/alfworld/blob/aaba6870f86c5be6a08a491f32a50b906227bc3e/alfworld/agents/controller/oracle.py#L328-L339)
  SHA-256: `f55b3fce644eb35f9bc9039da9173e35e7cf9c8b5d5aec3f7419e74f06ec69f5`.

## ReAct ALFWorld loop

Status: `new_snapshot`.

The saved notebook loop passes action strings to env.step and permits 49 iterations. Its behavior inherits the environment dependency; the loop alone does not identify that dependency's historical revision.

- [ysymyth/ReAct: alfworld.ipynb, lines 90-113](https://github.com/ysymyth/ReAct/blob/6bdb3a1fd38b8188fc7ba4102969fe483df8fdc9/alfworld.ipynb#L90-L113)
  SHA-256: `bf13b2d204e89d2a078eec19d44b03ebbebb55114322d2573fa070b78316645b`.

## AgentBench v0.2

Status: `recorded_pin_correction`.

BLEU mapping happens only above 0.01; otherwise process_action returns the unmatched action. The caller sends it to the environment. Malformed/missing tool calls inject feedback and continue; a repeated-action rule can terminate separately. The catalog's simple substitution-else-termination description is not accurate for this pinned implementation.

- [THUDM/AgentBench: src/server/tasks/alfworld/utils.py, lines 21-48](https://github.com/THUDM/AgentBench/blob/d1e4a10db08c87075c78972e48ecc182be03e2d5/src/server/tasks/alfworld/utils.py#L21-L48)
  SHA-256: `3cdb6c1803d73876243a5472ee01a993abdb150f4991a4ea73bbf1f30cb743c6`.
- [THUDM/AgentBench: src/server/tasks/alfworld/task.py, lines 150-218](https://github.com/THUDM/AgentBench/blob/d1e4a10db08c87075c78972e48ecc182be03e2d5/src/server/tasks/alfworld/task.py#L150-L218)
  SHA-256: `e74b0dd1216dd5b394bce98ffecf5f351be44b0a223a4dd6777f84d0e36c1bbf`.

## AgentBoard

Status: `new_snapshot`.

The BabyAI wrapper returns observation/reward/done with action_is_valid=False before its low-level environment execution branch for a rejected action. This verifies the wrapper path, not a reporting-frequency claim.

- [hkust-nlp/AgentBoard: agentboard/environment/babyai_env.py, lines 670-740](https://github.com/hkust-nlp/AgentBoard/blob/bb7255e2daf1989069a186dad9e53f70680961db/agentboard/environment/babyai_env.py#L670-L740)
  SHA-256: `9c6ed31d492772ff902d8bddcb4096199fb8a17d866b5d1841f173b1ebbf6b33`.

## AgentGym

Status: `new_snapshot`.

The targeted BabyAI wrapper has the same early invalid-action return and validity flag, so this inspection establishes more than flag existence. It does not establish published invalid-rate reporting.

- [WooooDyy/AgentGym: agentenv-babyai/agentenv_babyai/environment.py, lines 613-658](https://github.com/WooooDyy/AgentGym/blob/3ef9235d23e68e7c2920c5422ad957dc8ced5c6c/agentenv-babyai/agentenv_babyai/environment.py#L613-L658)
  SHA-256: `7035437627a221bc114d30f98357fff4f4c9ed96b24f3a375f3d5f01f5389baa`.

## WebArena

Status: `recorded_pin_qualified`.

PromptAgent retries configurable generations then emits NONE. At this pin max_retry defaults to 1, meaning one generation attempt, not one additional retry. The runner defaults to stopping after three consecutive NONE actions; these are configurable settings.

- [web-arena-x/webarena: agent/agent.py, lines 120-154](https://github.com/web-arena-x/webarena/blob/dce04686a56253aefba7b18a4fa0937cf1dc987b/agent/agent.py#L120-L154)
  SHA-256: `50a90dc9f8abb3b0c01610a9707e910fd5883d0bea4beef1b02bcd47035d1a53`.
- [web-arena-x/webarena: run.py, lines 100-130](https://github.com/web-arena-x/webarena/blob/dce04686a56253aefba7b18a4fa0937cf1dc987b/run.py#L100-L130)
  SHA-256: `ca855a6750e7e8546970889c68587c4d4f8476d58f70016293af168a75c41245`.
- [web-arena-x/webarena: run.py, lines 161-185](https://github.com/web-arena-x/webarena/blob/dce04686a56253aefba7b18a4fa0937cf1dc987b/run.py#L161-L185)
  SHA-256: `ca855a6750e7e8546970889c68587c4d4f8476d58f70016293af168a75c41245`.

## VisualWebArena

Status: `new_snapshot`.

PromptAgent retries parsing failures up to its configured bound then emits NONE. Default bound and runner termination must not be inherited from WebArena without separately matching their configuration.

- [web-arena-x/visualwebarena: agent/agent.py, lines 161-198](https://github.com/web-arena-x/visualwebarena/blob/89f5af29305c3d1e9f97ce4421462060a70c9a03/agent/agent.py#L161-L198)
  SHA-256: `3c11f3f858a11ee3cc8ea4d6af76bb8e3f074db9853eebb987f63343d77cf27f`.

## BrowserGym core

Status: `new_snapshot_correction`.

Exceptions are caught after attempted action execution and exposed as last_action_error before post_step. Partial action effects are not rolled back here. Categorize as execution error observation, not a guaranteed no-op.

- [ServiceNow/BrowserGym: browsergym/core/src/browsergym/core/env.py, lines 443-465](https://github.com/ServiceNow/BrowserGym/blob/9e779f087de9a65668b6974d11f9ce9816026e96/browsergym/core/src/browsergym/core/env.py#L443-L465)
  SHA-256: `867cc6efdfead356839fef8a26b492502b8b5e3d165d1b3c17d24aaeec268d63`.

## AgentLab GenericAgent

Status: `new_snapshot_qualified`.

GenericAgent uses a configured retry helper (default 4); each parse failure appends feedback. Exhaustion raises ParseError and the agent returns action=None plus retry statistics. Episode truncation depends on the external runner, which is not verified by these files.

- [ServiceNow/AgentLab: src/agentlab/agents/generic_agent/generic_agent.py, lines 123-147](https://github.com/ServiceNow/AgentLab/blob/cbc35a9bc0facaf731bc858c5825edbe757c719f/src/agentlab/agents/generic_agent/generic_agent.py#L123-L147)
  SHA-256: `9e02ab608fc8c0e5ecb5f89846584a35c120ce97e2c5af5dfc39a9532f51895c`.
- [ServiceNow/AgentLab: src/agentlab/llm/llm_utils.py, lines 52-98](https://github.com/ServiceNow/AgentLab/blob/cbc35a9bc0facaf731bc858c5825edbe757c719f/src/agentlab/llm/llm_utils.py#L52-L98)
  SHA-256: `c1e24a6f26b52277a012fcf031064732bd24955844738a647dd60caed2a715d1`.

## MiniWoB++ (Farama)

Status: `new_snapshot_correction`.

A structured Dict action-space declaration is not proof that an arbitrary supplied action is valid. create_action can raise on unknown types or fields, and step delegates to an instance. Withdraw the universal cannot-occur claim; classify the interface as structured. The underlying instance implementation was not recovered at the attempted path.

- [Farama-Foundation/miniwob-plusplus: miniwob/action.py, lines 196-220](https://github.com/Farama-Foundation/miniwob-plusplus/blob/33c3b4ddef8c6eb67c57a29663d844b1eda7e614/miniwob/action.py#L196-L220)
  SHA-256: `da544e3b4c36e3ec7939c8521684e1430c5a21e403f95c4882e195ba2f3e18e9`.
- [Farama-Foundation/miniwob-plusplus: miniwob/environment.py, lines 146-177](https://github.com/Farama-Foundation/miniwob-plusplus/blob/33c3b4ddef8c6eb67c57a29663d844b1eda7e614/miniwob/environment.py#L146-L177)
  SHA-256: `1fe34ddbb0cabf848ed2c9c22183fee6f0d90ac68b0054ef2b57623abfa81013`.
- [Farama-Foundation/miniwob-plusplus: miniwob/environment.py, lines 234-252](https://github.com/Farama-Foundation/miniwob-plusplus/blob/33c3b4ddef8c6eb67c57a29663d844b1eda7e614/miniwob/environment.py#L234-L252)
  SHA-256: `1fe34ddbb0cabf848ed2c9c22183fee6f0d90ac68b0054ef2b57623abfa81013`.

## SWE-agent

Status: `recorded_pin_qualified`.

The default configuration bounds requeries at 3. Format errors trigger requery; exhaustion attempts automatic submission. Submission is an attempt, not a guarantee of a nonempty valid patch. Distinguish agent retry/termination from benchmark artifact grading.

- [SWE-agent/SWE-agent: sweagent/agent/agents.py, lines 153-161](https://github.com/SWE-agent/SWE-agent/blob/3ea751c087f32b16e039a2233dd6eefecef325d5/sweagent/agent/agents.py#L153-L161)
  SHA-256: `d6cdf7ac66a6509ceba08e3541b856f0734acf79f9a485ed8a6e2c72f0d211a8`.
- [SWE-agent/SWE-agent: sweagent/agent/agents.py, lines 1106-1124](https://github.com/SWE-agent/SWE-agent/blob/3ea751c087f32b16e039a2233dd6eefecef325d5/sweagent/agent/agents.py#L1106-L1124)
  SHA-256: `d6cdf7ac66a6509ceba08e3541b856f0734acf79f9a485ed8a6e2c72f0d211a8`.
- [SWE-agent/SWE-agent: sweagent/agent/agents.py, lines 1208-1220](https://github.com/SWE-agent/SWE-agent/blob/3ea751c087f32b16e039a2233dd6eefecef325d5/sweagent/agent/agents.py#L1208-L1220)
  SHA-256: `d6cdf7ac66a6509ceba08e3541b856f0734acf79f9a485ed8a6e2c72f0d211a8`.

## SWE-bench harness

Status: `new_snapshot_qualified`.

Grading initializes resolved=False and retains it when a patch is None or successful evaluation evidence is absent. This is artifact/test scoring, not an executed fallback policy. Current infrastructure-failure annotations further distinguish operational failure from resolution.

- [SWE-bench/SWE-bench: swebench/harness/grading.py, lines 345-390](https://github.com/SWE-bench/SWE-bench/blob/02e7a74ffd0b707aab73d203fe87bdc7c76afc8e/swebench/harness/grading.py#L345-L390)
  SHA-256: `a095273010175001a6779e365b3b77abb8657c7ac2e4f80b4bc360faa6f09483`.

## tau-bench

Status: `new_snapshot_correction`.

Unknown tools return an error observation; tool exceptions are caught after invocation with mutable data. That catch does not prove a no-op or rollback; named terminating tools can still finish the episode.

- [sierra-research/tau-bench: tau_bench/envs/base.py, lines 90-119](https://github.com/sierra-research/tau-bench/blob/59a200c6d575d595120f1cb70fea53cef0632f6b/tau_bench/envs/base.py#L90-L119)
  SHA-256: `1ad0402073f0ac9ca6b527efa0706e2aa8836dd2e5c1d453ed414ecb768c6d21`.

## tau2-bench

Status: `new_snapshot_qualified`.

The inspected orchestrator defaults max_errors to 10 and terminates when the accumulated count reaches its configured bound, subject to waiting-for-environment gating. This supports error-limit termination, not a universal error=no-op characterization.

- [sierra-research/tau2-bench: src/tau2/orchestrator/orchestrator.py, lines 90-114](https://github.com/sierra-research/tau2-bench/blob/b7ea9074c1cba482b30687fecdb5c8425fd6f619/src/tau2/orchestrator/orchestrator.py#L90-L114)
  SHA-256: `ff6c2631a02b68a3341b1ca3d9a6122bb43ab872ee6acc960379c78015eca420`.
- [sierra-research/tau2-bench: src/tau2/orchestrator/orchestrator.py, lines 735-750](https://github.com/sierra-research/tau2-bench/blob/b7ea9074c1cba482b30687fecdb5c8425fd6f619/src/tau2/orchestrator/orchestrator.py#L735-L750)
  SHA-256: `ff6c2631a02b68a3341b1ca3d9a6122bb43ab872ee6acc960379c78015eca420`.

## OSWorld

Status: `new_snapshot_correction`.

The parser accepts sentinel commands and can recover truncated fenced code; truly unmatched text can yield an empty list. One runner skips the execution loop, while other runners break on empty/error output. The old unqualified no-op row conflates parser and runner behavior.

- [xlang-ai/OSWorld: mm_agents/agent.py, lines 162-205](https://github.com/xlang-ai/OSWorld/blob/b138d348256078fa634fc3b73567a7337c793e6b/mm_agents/agent.py#L162-L205)
  SHA-256: `af472ad238a1fd1cf28b67541d2235d767d7fd405f9c819a299f2823f8e2a303`.
- [xlang-ai/OSWorld: lib_run_single.py, lines 30-48](https://github.com/xlang-ai/OSWorld/blob/b138d348256078fa634fc3b73567a7337c793e6b/lib_run_single.py#L30-L48)
  SHA-256: `53d74cb9a6f9ae71e57e89a9350d23312c22fdc1bc791d65d151a90947bde489`.
- [xlang-ai/OSWorld: lib_run_single.py, lines 119-131](https://github.com/xlang-ai/OSWorld/blob/b138d348256078fa634fc3b73567a7337c793e6b/lib_run_single.py#L119-L131)
  SHA-256: `53d74cb9a6f9ae71e57e89a9350d23312c22fdc1bc791d65d151a90947bde489`.

## SmartPlay (Crafter and MineDojo)

Status: `recorded_pin`.

The example match_act selects the earliest action-name substring and returns index 0 when none matches. This is a concrete example-agent fallback, not proof that every agent using the benchmark shares that parser or default.

- [microsoft/SmartPlay: examples/experiment.py, lines 53-67](https://github.com/microsoft/SmartPlay/blob/9dec5f2247da0dc88a47fe3daf3fb4fa02629b89/examples/experiment.py#L53-L67)
  SHA-256: `8d2b3ff6cf531e06258cc0d779b56258014ee4770fc8495bdb979c616673806f`.

## NetPlay

Status: `new_snapshot_qualified`.

Skill parsing returns an error, which the selector raises. The caller catches ordinary exceptions and continues; ten no-progress attempts is the default failure limit. This is retry/control flow, not immediate environmental action substitution.

- [CommanderCero/NetPlay: netplay/nethack_agent/skill_selection.py, lines 184-191](https://github.com/CommanderCero/NetPlay/blob/6acb90d865411f28d440e042372d9034f971e54a/netplay/nethack_agent/skill_selection.py#L184-L191)
  SHA-256: `fda536d4abf4dc2a6f041a31787084a72121efdf61d74f5b03c7ba2c6205e3bc`.
- [CommanderCero/NetPlay: netplay/nethack_agent/agent.py, lines 150-185](https://github.com/CommanderCero/NetPlay/blob/6acb90d865411f28d440e042372d9034f971e54a/netplay/nethack_agent/agent.py#L150-L185)
  SHA-256: `8aa213e9ddd0ce2ed3bb1d383cc2d6221c6c8d88c98076f624d8efaf284ed8d2`.

## GLAM / BabyAI-Text

Status: `new_snapshot_qualified`.

The inspected policy obtains candidate scores, samples a categorical index and maps it into environment actions. It avoids free-form command parsing in this path, but does not prove absence of every numerical/environment error or apply to arbitrary LLM wrappers.

- [flowersteam/Grounding_LLMs_with_online_RL: experiments/agents/ppo/llm_ppo_agent.py, lines 89-116](https://github.com/flowersteam/Grounding_LLMs_with_online_RL/blob/31847fb8c1db58bc8f595bea8f8cbaf26fb79dc2/experiments/agents/ppo/llm_ppo_agent.py#L89-L116)
  SHA-256: `1e24db7fa886e445767a2af8fcdefcbf1f9b595fe0a17569fed5d63688d6fc85`.

