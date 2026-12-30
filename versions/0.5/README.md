# Zenith 0.5 · January World

Local reasoning gateway for one developer. Python 3.10+ with standard library only.

## First run on Mac
Extract the folder, open Terminal in Zenith and run

    python3 server.py

The private dashboard opens automatically. If needed, open the full URL printed in Terminal. Keep that link private. Control-C stops the server. The admin token changes on restart. App keys persist as hashes in keys.sqlite. Keep that file private and out of source control.

Run the integer solver example. It searches 132,651 assignments and finds x=10, y=8, z=12. Change the bounds or equations to try another problem. Use one user message, lowercase single-letter variables, integer constants, parentheses, +, - and *, and one comparison per line. Results include the total count and up to five examples.

## Connect a model
Stop the server. In macOS Terminal (zsh), replace the placeholders with your trusted provider's chat completions base URL and model ID. The gateway appends /chat/completions. Use a model supporting system/user/assistant text, max_tokens and non-streaming responses. A local server can use http://127.0.0.1 with its port and base path. Omit the secret prompt for an unauthenticated local server.

    export MODEL_BASE='https://provider.example/v1'
    export MODEL_NAME='your-model-id'
    read -rs 'MODEL_KEY?Provider API key: '
    export MODEL_KEY
    python3 server.py

Choose Connected model and pick an effort level. Optional ALT_MODEL and CRITIC_MODEL environment variables select different model IDs from the same provider. Set them before starting. Leave both unset for one model taking all roles. The dashboard lists active role assignments.

| API model | Calls for general prompts | Method |
|---|---:|---|
| zenith-direct | 1 | Unmodified text request |
| zenith-review | 3 | Draft, critic audit and revision |
| zenith-auto | 2 or 5 | Stops if two trimmed replies match exactly and are at most 100 characters. Agreement can be wrong. Otherwise runs Deep. |
| zenith-deep | 5 | Two independent solutions followed by requirements and counterexample reviews, then synthesis |
| zenith-max | 8 or 9 | Two solutions plus a formalization attempt or third solution. Three reviews, synthesis, a final challenge and repair unless the critic says PASS. |
| zenith-local | 0 | Explicit exact tasks only |

Max can check a proposed calculation before review. Inspect zenith.calculation in the response. The math can be correct even when the model translated the question incorrectly. No verification guarantee applies to free text. Compare adds one direct call, which also sends the task to the provider. Each provider call requests up to 2,048 output tokens. Prompts and intermediate outputs go to your configured provider. Charges may apply. Large histories can exceed context limits. Truncated provider replies fail the request. Use a long client timeout. No browsing or arbitrary code execution.

## Exact commands
Local, Auto, Deep and Max use zero model calls for a single user message in one of the following formats. Explicit commands bypass the language model. Use the dashboard examples to see their results.

    calc (0.1 + 0.2) / (7/9 - 1/3)

    count x,y in 1..30
    x+y=31
    x<y

    route A D
    A B 2
    B D 8
    A C 5
    C D 1
    B C 1

calc returns a reduced fraction or integer. count uses the solve syntax and returns only the number of matches. Use 1–5 variables and 1–10 comparisons over at most 250,000 assignments. route returns minimum cost or unreachable. Each row is a directed edge with a nonnegative integer cost. A shortest path appears in zenith.path.

## Integrate
Generate a key in the dashboard. In a second zsh terminal enter

    read -rs 'ZENITH_KEY?Zenith app key: '
    export ZENITH_KEY

Paste the key at the hidden prompt and press Return. Use Copy curl in the dashboard and run that command. For a server-side client on this Mac set base URL http://127.0.0.1:8787/v1, bearer key ZENITH_KEY, model zenith, and send POST /chat/completions with a JSON body like

    {"model":"zenith","reasoning_effort":"max","messages":[{"role":"user","content":"Find all positive integers whose square is 49."}]}

Read choices[0].message.content for the answer. zenith contains timing, stages, call counts, tool details and token usage where available. The original zenith model defaults to deep. GET /v1/models lists profiles, including those requiring provider setup. Pass max_calls as an integer for a per-request ceiling. General requests are rejected before execution if the profile could exceed the cap. This is a call cap, not a price cap.

Only non-streaming plain text messages are supported. Extra generation settings are ignored. Keep keys server-side. Revocation blocks future requests. The service accepts two concurrent jobs. Keep it on loopback. This local prototype lacks production billing, user isolation and cumulative spend limits.

## Evaluations
Run python3 test_gateway.py for integration checks using a simulated endpoint. Run python3 benchmark.py for 150 generated offline tasks with reference answers computed separately. The included offline-results.json records this run. To reproduce the second run use python3 benchmark.py --seed 991 --per-family 100.

For a connected model, export ZENITH_KEY as above. The following compares all profiles on the same three natural-language questions, using up to 69 provider calls. It does not send formal commands or reference answers to the model.

    python3 benchmark.py --live direct review auto deep max --allow-calls 69

Increase --per-family and the budget together for larger samples. Scores require exact output formatting. Run with identical roles to isolate strategy differences, then change ALT_MODEL and CRITIC_MODEL to measure model mix. Compare costs and latency as well as correct answers. Small synthetic tasks cannot establish general reasoning ability or Astra parity.

## Changes since 0.1
- 0.2 introduced individually addressable profiles and optional role-specific model IDs.
- 0.3 added rational arithmetic, counting, shortest paths and structured task routing.
- 0.4 added adaptive stopping, parallel reviews and conditional repair.
- 0.5 integrates proposed calculations into Max, per-request limits, stage reporting and paired evaluations.
