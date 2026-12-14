# DREAM

DREAM stores autonomous vehicle sensor recordings losslessly. It infers how a driver rendered a message, stores the underlying measurements and an exact correction, and verifies the reconstructed bytes with SHA-256.

| Paper section | Code |
|---|---|
| §3 · Exact restoration and archive objective | [Message identity](dream/message.py), [restoration](dream/restore.py), [verification](dream/verify.py) |
| §4 · De-rendering and writing | [Renderers](dream/families/), [binding](dream/binding.py), [fitting and selection](dream/select.py), [guards](dream/guards.py) |
| §5 · Storage and access | [Layout](dream/layout.py), [catalog](dream/catalog.py), [workloads](dream/workloads.py), [reader](dream/reader.py), [native kernels](dream/native/) |

## Build and smoke test

Use Docker on Linux x86-64 with AVX2. Run these commands from the repository root. The image build downloads dependencies and compiles the native code.

```sh
docker build -f environment/Dockerfile -t dream-code .
docker run --rm --network none dream-code make test
docker run --rm --network none dream-code make smoke
```

The smoke test generates 48 ROS messages, builds and reopens an archive, and checks W1–W4 and both MCAP readers. A successful run prints `48 messages, four workload families, both MCAP readers, time ties and guards verified.`

The experiment runners and [manifest schema](data/manifest.schema.json) are included. The recordings, data manifests and results needed for the paper experiments will follow in a later release.
