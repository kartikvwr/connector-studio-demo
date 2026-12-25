# Connector Studio for CloudEagle

[Run the prototype](https://kartikvwr.github.io/connector-studio-demo/) · [Walk through the designs](https://kartikvwr.github.io/connector-studio-demo/design.html) · [Figma board](https://www.figma.com/design/mflccfmt98l51xQxbZaB0Y/Connector-Studio-%E2%80%94-CloudEagle-%7C-Kartik?node-id=0-1) · [Test results](results.txt)

An IT admin preparing for a renewal needs to know whose access deserves a second look. This prototype turns Calendly documentation into a constrained, read-only Python connector and explains the limits of the resulting evidence. It never removes anyone.

## Try it in two minutes

1. Use the included Calendly documentation snapshot or upload [the example JSON](example.json). Switch to Qwen 2B to see a plausible but incorrect extraction. Return to Qwen 4B.
2. Check the three permissions and inspect the mapping against the linked vendor documentation. Change the lookback window and download the generated Python client.
3. Simulate a malformed page. The report is withheld. Try a 429 to see recovery.
4. In the 60-day fixture, 35 of 50 members hosted active meetings and three joined recently. Review the other 12 with their managers. A shorter window increases that number to 17 at 30 days or 33 at 14 days. A meeting host is a usage proxy. The API data here cannot establish paid status, login activity or savings.
5. Try an unsafe spec to lock approval. Restore it, choose a cadence and use a fictional reviewer name. Approval and scheduling are session previews only.

The public page replays saved model outputs, checks compatible Calendly JSON in the browser, generates a Python file and simulates a sandbox with fictional records. The URL selects a pinned snapshot. It cannot fetch arbitrary sites, use credentials or launch a production sync. The separate local Streamlit app runs new inference.

## What was measured

| Recorded extraction | Paths | Scopes | Fields | Elapsed | Decision |
| --- | ---: | ---: | ---: | ---: | --- |
| [Qwen 3.5 2B](evidence/qwen3.5-2b.json) | 1/3 | 1/3 | 2/10 | 11.39 s | Blocked |
| [Qwen 3.5 4B](evidence/qwen3.5-4b.json) | 3/3 | 3/3 | 10/10 | 32.41 s | [Generated Python](evidence/qwen3.5-4b.py) |
| [Gemma 3 12B](evidence/gemma3-12b.json) | 3/3 | 3/3 | 10/10 | 57.80 s | [Generated Python](evidence/gemma3-12b.py) |

These are individual local Ollama runs on one document. Times include loading and generation. The seven candidates and field definitions were fixed. Qwen 4B was the faster of the two correct runs, so it is the prototype default. A separate Streamlit smoke test also returned an exact 4B mapping. No hosted inference fees were incurred. Local compute still costs time and memory. Test multiple providers and repeated runs before selecting a production model.

[extract.py](extract.py) reduced 63 documented paths to 29 GET operations with a JSON success schema and no path variables. [The catalog](evidence/catalog.json) records the original source and file digest. To test selection, [benchmark.py](benchmark.py) supplied three manually shortlisted target operations and four distractors. The models received an 8,192-token context budget and used less than 1,800 input tokens each. The models chose paths, read scopes and field paths. The application supplies source links and derives pagination and authentication from the schema. The reference supplies the reviewed policy. Qwen 2B selected contacts as members and guests as hosts, which could misclassify seats.

[The validator](validator.py) and schema evidence check reject mismatches before [the generator](generator.py) renders a fixed Python client. Only approved configuration enters executable files. [Runtime code](runtime.py) bounds attempts, wait time and pages, blocks redirects and logs only path, status and attempt. Both accepted files ran through the mock API in [the evidence tests](tests/test_evidence.py). The tests cover software behavior on fixtures. The public evidence contains synthetic records only. Authenticated account checks are separate and do not trigger a production rollout.

## Reproduce

Use Python 3.11+ in an isolated environment. No key or model is needed to replay the stored outputs.

    python -m pip install -r requirements.txt
    python build.py
    python -m unittest discover -v
    node test_demo.cjs

The Node check is optional and exercises browser logic with a stub DOM. For fresh inference, run Ollama locally with qwen3.5:4b installed. Start Streamlit on loopback and select Generate connector. Upload the [official OpenAPI YAML](https://developer.calendly.com/openapi/calendly-api.yaml) or keep the included catalog.

    LOCAL_MODE=1 streamlit run app.py --server.address 127.0.0.1

The separate private account form accepts a short-lived, read-only Calendly token. Use an admin or owner account for organization coverage. Never publish the local lab or commit credentials.

To repeat the comparison, use a disposable copy with all three model tags installed. These commands overwrite the stored trial files. Check the vendor digest and inspect model output before rebuilding. A changed schema or rejected default stops the build.

    curl -fsS https://developer.calendly.com/openapi/calendly-api.yaml -o calendly.yaml
    python extract.py calendly.yaml
    python benchmark.py qwen3.5:2b qwen3.5:4b gemma3:12b
    python build.py
    python -m unittest discover -v

## Shipping boundaries

This vertical slice supports a single provider. An additional provider needs a reviewed host and permission policy, a definition of activity, fixtures and a reference mapping. Unrecognized evidence should enter a review queue. A pilot would add vault-backed OAuth, isolated jobs with outbound restrictions, a limited read-only canary, signed approval per version, circuit breaking and rollback. Track the percentage of unique app requests that reach a complete production sync within 30 days without engineering help, including unsupported requests in the denominator.

The Figma board shows six design states. The separate design walkthrough links them. The figma directory includes source data and a development plugin for rebuilding editable frames.
