# Zenith

January World's local reasoning gateway pairs language models with exact solvers for tasks such as arithmetic, graph search and planning. This repository collects five preserved development snapshots. Start with [Zenith 1.1](versions/1.1/README.md).

## Try it locally

Use Python 3.12. From the repository root, run the offline tests first.

    cd versions/1.1
    python3 -B -m unittest -q

To install the optional local model and start the dashboard on macOS or Linux, run the following from that same folder.

    sh start_local.sh

The installer downloads dependencies and approximately 491 MB of Qwen model weights. Keep the printed dashboard URL private. Connected profiles can send prompts to your chosen provider and incur charges. Use the local modes for offline work. Treat every snapshot as experimental single-user software and keep it on localhost.

## Version history

| Snapshot | Highlights | Tests |
|---|---|---:|
| [Original](versions/original/README.md) | Developer gateway and integer solver | 2 |
| [0.5](versions/0.5/README.md) | Profiles, exact tools and budget controls | 4 |
| [0.6](versions/0.6/README.md) | Trained planner and evaluation artifacts | 8 |
| [1.0](versions/1.0/V1.md) | Memory, proof checks and planning | 15 |
| [1.1](versions/1.1/README.md) | Local inference with optional tool routing | 20 |

The 0.5 notes describe 0.2–0.4 and the 1.0 notes cover 0.7–0.9. Separate source snapshots for those intermediate milestones were unavailable. Git history records the import of the saved archives. Run tests inside each version directory to isolate module names.

See the [1.1 benchmark notes](versions/1.1/BENCHMARK.md) for the small paired evaluation and limitations. These results do not measure general intelligence. Model weights from external publishers and third-party datasets remain subject to their own terms. The small planner parameters are included.

## License

Original Zenith code is available under the [MIT License](LICENSE).
