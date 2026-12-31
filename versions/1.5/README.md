# Zenith 1.5 · Bounded exhaustive review

Optionally pass event as a known interior integer boundary (for example, cancellation time). The planner adds start, end and event before sampling. Never supply actual fault locations.
After retaining up to five boundary-prioritized input checks and sampling interior gaps, extend to the requested budget. The domain covers every integer from start minus one to end plus one and optional renewal states. Set margin (1–4096) to extend the generated grid equally beyond both bounds. Supplied checks remain within one tick of the bounds. Use screening.evaluate(test, **request) locally with a trusted callback. True passes one check, False fails it and other values are unknown. An incomplete run cannot pass. Exceptions propagate. The API only plans and never executes callbacks. A full plan does not prove successful execution.

This snapshot retains the 1.1 gateway and adds an offline interval planner. Use Python 3.12 in this directory.

    python3 -B -m unittest -q
    echo '{"start":0,"end":100,"checks":[41,40,99,0,1,-1,100,101,39,75],"renewal":true,"budget":5}' | python3 screening.py

POST the same JSON with a gateway Bearer key to /v1/screen. Supply unique integer coordinates in upstream priority order, from start minus one through end plus one. Budget is 1 to 4096. A changed renewal rule reserves active and cancelled checks after the first coordinate. The caller executes probes. No model download, user code or test outcomes enter this endpoint.

## Original gateway notes

Zenith Agent supports local Qwen inference and bounded calls to symbolic tools. Zenith Base runs the same model alone. Earlier Connected profiles still require an upstream chat endpoint. No provider key is needed for Agent or Base.

## Run on a Mac

Use Python 3.12 and Terminal inside the extracted folder. Run

    sh start_local.sh

The script creates .venv and installs llama-cpp-python 0.3.38 and dependencies. A missing binary wheel can trigger a source build requiring Apple command line tools. It downloads approximately 491 MB of Qwen2.5-0.5B-Instruct Q4_K_M once from the model publisher and checks its SHA-256 before installing. Weights and third-party packages are separate downloads. Setup was exercised on Linux with the CPU wheel, not on macOS. For later offline starts use

    .venv/bin/python server.py

Open the private URL printed in Terminal. Try "What is 18% of 250?" then "Now multiply that by 3". Use Clear conversation to erase the current dashboard thread. The UI passes up to four recent exchanges and holds them in the tab. Compare sends identical history to both local modes and retains the agent answer. Do not share admin URLs or keys. Stop with Control-C.

For restricted machines, install dependencies separately and run python setup_local.py /path/to/the/verified.gguf. For a compatible alternative set ZENITH_GGUF to the absolute path before starting server.py. Only use trusted weights. Results below are for the stated Qwen file only.

## Local API

Use the dashboard to create an app key. POST to http://127.0.0.1:8787/v1/chat/completions with Authorization Bearer and JSON. The dashboard generates a sample curl command.

    {"model":"zenith-agent","messages":[{"role":"user","content":"Compute 7/8"},{"role":"assistant","content":"7/8"},{"role":"user","content":"Multiply that by 16"}],"max_calls":1,"max_tokens":256}

The API is stateless for agent chat. Include the prior messages. Numeric references use the immediately preceding assistant answer only. Never insert an untrusted assistant reply as an instruction. Valid token limits are 1–768 with a 4096-token model context. Responses report route, calls, status and optional translation. Use zenith-base for raw local generation. Set max_calls to zero to allow deterministic routes only. Browser and local API provide a text subset of chat completions. There are no arbitrary shell commands, browser actions, image inputs or general function-calling protocol.

## Routing

Whole-question patterns recognize arithmetic, percentages, numeric follow-ups, polynomial coefficients, distinct integer combinations and directed paths. Explicit 1.0 commands also work. The agent can ask Qwen for an arithmetic expression on numerical word problems. It checks allowed syntax and evaluates the expression without executing model code. Incorrect translations can still produce incorrect answers. A local model answer is unverified. In a separate dashboard check both systems gave Florence as Italy's capital. The correct answer is Rome.

## Paired test

See BENCHMARK.md and evidence/. Both systems ran offline on CPU, temperature zero, seed 110, maximum 96 generated tokens and one possible local model call per question. Matched user and initial system messages. Zenith adds its arithmetic instruction for some questions. Solvers may bypass inference. Inputs were processed by the underlying inference functions. HTTP routing and browser behavior were checked separately. Timing includes startup and overlapping work, so it is not a speed benchmark.

The 40 generated questions reuse Zenith 1.0 templates and seed 123. Four families were explicitly supported during development. The remaining 32 questions are a random sample without replacement from the GSM8K public test split using Python random seed 110. They were not used to design parsing rules. Pretraining overlap is unknown. The strict score requires the entire trimmed reply to match the reference, ignoring case. Truncated generations fail. A correct number inside an explanation can receive zero credit. This is a format-sensitive local test, not a standard GSM8K leaderboard score or Artificial Analysis evaluation. No external judge.

To rerun from the extracted folder after setup, activate .venv, then run

    python -m unittest -q
    python suite.py
    curl -fL https://raw.githubusercontent.com/openai/grade-school-math/master/grade_school_math/data/test.jsonl -o gsm.jsonl
    python paired.py base gsm.jsonl new-base.jsonl
    python paired.py agent gsm.jsonl new-agent.jsonl
    python report.py

The paired runner checks the expected hashes of weights and dataset and refuses to overwrite results. report.py validates the supplied evidence; pass alternate paths as two arguments to verify a fresh run. Hardware and library differences can change generation. Some long replies have been cut off by the model budget. The dashboard defaults to 256 tokens.

Sources
- https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF (Apache 2.0, publisher Qwen)
- https://github.com/openai/grade-school-math (GSM8K test file, not bundled)

For the earlier API key workflow, connected profiles and exact syntax see [LEGACY.md](LEGACY.md) and [V1.md](V1.md).
