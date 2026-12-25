# Connector Studio

[Try the interactive demo](https://kartikvwr.github.io/connector-studio-demo/) · [Explore six design states](https://kartikvwr.github.io/connector-studio-demo/design.html) · [Python test results](results.txt)

A SaaS administrator can review a Calendly integration before deciding whether to investigate unused seats. This prototype never revokes access.

## Two-minute evaluation

1. Open the demo and use the bundled synthetic organization, or upload [the sample JSON](example.json).
2. Check the read permissions. Change the review period on the mapping screen and download the resulting Python connector.
3. Try a malformed event page. The report is withheld. Switch to the successful sync or a retryable 429.
4. Over 60 days, 35 of 50 fictional members hosted a qualifying event, 3 joined recently and 12 merit review. Compare 30 days (17 candidates) or 14 days (33).
5. Try an unsafe spec. Approval locks. Restore the safe plan and enter a fictional reviewer name. Approval is session-only.

## Technical scope

The public demo uses a reviewed Calendly mapping and synthetic fixtures. Upload checks only required paths, server and response declarations. The optional local Gemini lab proposes a structured mapping from vendor OpenAPI. It does not send a Calendly token or customer rows to the model. Use public vendor documentation only. Local extraction and live API calls require your own credentials and are separate from the public simulation.

The Python generator checks the full plan against a strict allowlist before filling a fixed template. No arbitrary model code runs. The default build is connector.py. The test double provides pagination, errors and synthetic records without network access. Do not assume that an event host is a paid license holder or that a missing event means someone no longer needs access.

## Reproduce

Use Python 3.11+ in a fresh virtual environment.

    python -m pip install -r requirements.txt
    python -m unittest discover -v
    node test_demo.cjs
    LOCAL_MODE=1 streamlit run app.py --server.address 127.0.0.1

Node is optional for browser logic checks. For the lab, set GEMINI_API_KEY privately in the process environment. Use the expanded local panel below the demo for extraction, and a separate read-only token for the Calendly test. Never host LOCAL_MODE. The public site is static and has no server-side keys. The bundled teaching JSON is hand-authored. For a real evaluation use the [official API specification](https://developer.calendly.com/openapi.yaml).

## Design

The figma folder contains the editable design generator and frame data. In the desktop editor, import the development plugin from its manifest in a blank design document. If Figma requires a generated ID, create a new local plugin and use the provided code.js. The browser walkthrough uses the same frame data.
