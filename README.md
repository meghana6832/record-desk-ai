# RecordDesk AI

RecordDesk AI is a hackathon demo for broadband complaint handling. It gives customers a separate complaint portal and support agents a dashboard with AI-assisted replies, local long-term memory, repeat-issue context and clear human handoff.

The inbox examples are synthetic. This is a local prototype, not a production customer-support service.

## Problem and solution

Customers often have to repeat troubleshooting steps when a connection problem returns. RecordDesk keeps relevant prior messages and verified resolutions available to the support agent, so the next response can acknowledge what the customer already tried and suggest an appropriate next step. Customers can also explicitly request human support.

## Features

- Separate customer complaint portal and agent inbox.
- Free-text complaint intake with automatic issue classification and a larger support taxonomy.
- Local SQLite ticket history, session tracking and case resolution.
- Optional local Hindsight semantic memory for recalling symptoms, devices, locations, failed checks, preferences and verified outcomes.
- Optional Groq-generated replies, with a local policy fallback if Groq is unavailable.
- Similar-ticket matching and workspace issue trends to surface repeat problems.
- Customer-controlled Hindsight memory reset that clears the ticket memory while keeping its visible transcript.
- Human handoff flag and copyable handoff summary; no real call or dispatch is sent.
- Customer browser-cookie isolation for the local demo.
- Synthetic seeded cases and automated tests.

## Quick start on Windows

Requirements: Windows x64, Python 3.11, Node.js 18 or newer, npm and PowerShell.

1. Clone or download this repository.
2. Open PowerShell in the project folder.
3. For the full local-memory setup, run:

   ```powershell
   .\setup-memory.ps1
   .\run.ps1
   ```

   First-time setup downloads Python packages, Hindsight with its embedded database, and the MiniLM embedding model. It also builds the frontend. Keep the terminal open while using the app.
4. Open the customer portal at <http://127.0.0.1:8766> and the agent inbox at <http://127.0.0.1:8765>.
5. Stop the app with Ctrl+C in the terminal.

For an already-installed workspace, double-click **Start RecordDesk.cmd**. If Hindsight has not been installed, use the setup commands above first. To run without semantic memory, set `HINDSIGHT_BASE_URL=` in a private `.env` file before launching.

## Optional Groq replies

The demo works without a Groq key and uses its local policy responder. To enable Groq, create a Groq API key and run **Connect Groq.cmd**; the key is validated and stored locally using Windows DPAPI under the ignored `.runtime` directory. Alternatively, copy `.env.example` to `.env` and set `GROQ_API_KEY` in that private file. Never commit or share `.env` or API keys. The configured default model is `openai/gpt-oss-120b`.

## Demo flow

1. Submit a fictional complaint using **Let RecordDesk figure it out**, or choose a category. Try an issue about evening slowdowns, a device, or weak Wi-Fi in a particular room.
2. Add a follow-up after starting a new session. Hindsight can recall devices, rooms, time patterns and checks already attempted, not only contact preferences.
3. In the inbox, inspect the classification source, recalled evidence, learned support context, and similar ticket matches. Customers can clear AI memory from a ticket; its transcript remains visible.
4. Compare the response with memory on and off to show how prior details change the support plan.
5. Request human support or resolve the issue. The Analytics page groups issue types and current case states.

The dashboard also includes a **Compare replies** preview to show how prior context can change a suggested response. This preview does not send a message.

## Architecture and project files

- `portal.py`: customer-facing FastAPI portal and customer ticket access.
- `main.py`: agent API, ticket lifecycle and static dashboard serving.
- `agent.py`: Hindsight recall, Groq reply generation, complaint classification, explainable support context and similar-case matching.
- `policy.py`: issue checks, consent detection, ticket context and response safety rules.
- `memory_server.py`, `setup-memory.ps1`, `download_model.py`: local Hindsight startup and setup.
- `customer.jsx`, `customer.css`: customer portal interface.
- `ui.jsx`, `parts.jsx`, `style.css`: agent dashboard interface.
- `test_desk.py`, `test_portal.py`, `test_review.py`, `verify_memory.py`: automated checks.
- `requirements.txt`: pinned Python dependencies; `package.json` and `package-lock.json`: frontend dependencies.
- `run.ps1` and `Start RecordDesk.cmd`: local launch options.

The React interface is bundled locally by esbuild. FastAPI serves both interfaces and their APIs. SQLite stores tickets on the local machine. Hindsight runs locally on `127.0.0.1:8894` with its embedded PostgreSQL and CPU embeddings. Complaint classification uses Groq when configured and validated; local triage rules remain the fallback. If Groq is enabled, complaint text, the suggested reply and recalled excerpts may be sent to Groq. Each reply shows whether Groq or local rules actually answered.

## Data, safety and limitations

- Use synthetic data only. Ticket records are stored unencrypted in the local SQLite database.
- The agent inbox has no production authentication. The services bind to localhost and must not be exposed to the public internet.
- Human handoff is a local status and summary; the demo does not contact a real agent, ISP, CRM, email address or phone number.
- No technician is dispatched and no callback is scheduled.
- Local Hindsight uses chunk retention and semantic retrieval. It does not use LLM-based extraction or reflection in this configuration.
- An external Hindsight endpoint, if configured, will receive ticket content. Keep credentials and customer data private.

## Tests and checks

With the virtual environment installed, run:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

To verify actual Hindsight retention, cross-session recall, memory-off behavior and customer separation, start the local memory server and then run:

```powershell
.\.venv\Scripts\python.exe verify_memory.py
```

To rebuild only the frontend, run `npm.cmd ci` followed by `node build.mjs`.

## License

This project is released under the MIT License. See [LICENSE](LICENSE).

