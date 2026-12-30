# Zenith · January World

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

Choose Connected model. Direct makes one call. Review drafts, critiques and revises. Deep adds a second independent draft. Max uses three parallel approaches, an audit, synthesis, challenge and final revision. All calls use the same model, which can repeat errors. Compare adds one direct call. Each call requests up to 2,048 output tokens. The provider receives prompts and intermediate outputs and may charge for each call. Large histories can exceed model limits. No web search or code execution is included.

## Integrate
Generate a key in the dashboard. In a second zsh terminal enter

    read -rs 'ZENITH_KEY?Zenith app key: '
    export ZENITH_KEY

Paste the key at the hidden prompt and press Return. Use Copy curl in the dashboard and run that command. For a server-side client on this Mac set base URL http://127.0.0.1:8787/v1, bearer key ZENITH_KEY, model zenith, and send POST /chat/completions with a JSON body like

    {"model":"zenith","reasoning_effort":"max","messages":[{"role":"user","content":"Find all positive integers whose square is 49."}]}

Read choices[0].message.content and zenith for timing, calls and provider-reported total tokens when available. Effort defaults to deep. Only this text subset is supported. Extra generation options are ignored. Set stream to false. Use zenith-local for the offline solver. Generated keys authorize the gateway only. Revocation blocks future requests. Two concurrent jobs maximum. This is a loopback prototype without production billing, user isolation or spend limits. Do not expose it publicly.

## Checks
Run python3 test_gateway.py for offline integration tests. With a configured model and exported Zenith key, python3 benchmark.py --run compares direct and max on five integer-answer tasks (40 provider calls). Exact scoring penalizes formatting errors. These are smoke tests. To evaluate parity, compare on unseen representative tasks under equal budgets with a specified reference model, repeated trials and independent grading. No Astra parity or accuracy gain has been established.
