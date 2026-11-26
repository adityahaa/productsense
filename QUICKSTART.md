# Start ProductSense

## On Windows

Extract the entire ZIP into a folder you can write to. Install Python 3.11 or 3.12 if needed. Double-click **Start ProductSense.cmd**. First use downloads the locked dependencies into a private environment in this folder. Later launches reuse it. Keep the terminal open while working. When the app is ready, your browser opens at http://127.0.0.1:8001.

Choose **Load public demo**, then **Analyze feedback**. Open an opportunity, inspect the evidence, enter any corrections and tick the approval checkbox. After drafting, open **PRD Editor** to edit or export. You can use a feedback CSV instead. Enter your product name and goal before analysis. The saved demo works without a key.

Press Ctrl+C in the launcher window to stop. Reopen with the same browser and folder to resume. Keep the runtime directory and browser cookies. To back up for reading or sharing, export the document. To back up the installation, stop the app before copying the runtime folder, keep that copy private, and retain your browser profile. If port 8001 is occupied, open PowerShell in this folder and run:

```powershell
.\.venv\Scripts\python.exe launch.py start --port 8002 --open-browser
```

For optional Gemini use on Windows, put your free-project settings in a private .env next to launch.py, using .env.example as the template. Only enable confirmations after checking the free project and intended public input. Restart after changing settings.

## Run on a computer with Docker Compose

From the extracted folder run:

```
docker compose up --build -d
docker compose ps
```

Open http://127.0.0.1:8001. Compose binds to loopback, supports CSV and uses the offline workflow. It does not forward host credentials. The named volume stores SQLite sessions, versions and LangGraph checkpoints. Use the same folder and browser on later visits. To stop, use docker compose down. To resume, use docker compose up -d. The -v option on down deletes volumes, including workspace data. Use docker compose logs productsense to inspect startup failures.

## Preparing a hosted saved demo

The Dockerfile defaults to the public saved-demo entry point. A container host should run the default command as one process and one replica, terminate HTTPS, set PORT to the assigned port (default 8000), preserve the incoming Host, and probe GET /api/health. Public demo mode uses secure visitor cookies, the built-in example and the saved PRD workflow. CSV uploads, live Gemini and research routes are disabled. Mount a writable persistent volume at /app/runtime for UID 10001 if workspaces must survive replacement. Export before shutdown on temporary storage. Check the provider's free storage and compute terms before creating resources.

The Docker build reads an explicit allowlist. The archive and image omit .env, runtime databases, research material and raw feedback collections. The Compose override is for private use on the local computer. For a public host, use the default Dockerfile command.

## Vercel status

The current full app requires durable SQLite files and a long-running process for background jobs. A Vercel Functions release still needs the shared database, durable LangGraph checkpoints, job execution and isolation tests wired together. Uploading the static folder alone cannot run the API. See the [Vercel runtimes documentation](https://vercel.com/docs/functions/runtimes).

## Optional local models

The upgraded workspace on this laptop already has both models. For a new ZIP extraction, run the launcher once to install Python dependencies, stop the app, and run these commands in PowerShell from the extracted folder.

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -c requirements.lock.txt -r requirements-nli.txt
.\.venv\Scripts\python.exe benchmarks/decision_v2/fetch_models.py models-local --models mobilebert minilm
.\.venv\Scripts\python.exe launch.py start --open-browser
```

The models directory holds about 50 MB of quantized weights plus tokenizer files. The CPU packages require additional disk space. First installation needs internet. Then use **Saved sample / local template** with your own CSV. After approval, go to **Traceability**, expand **Inspect source fit** and select **Check with local model**. A one-click launch can reuse these installed files on future visits. The document draft in this mode comes from the local template. Both grouping and citation checking can run model inference.

For an interview walkthrough, use the synthetic data/interview_feedback.csv file. Upload the three invoice/password reports, compare the suggested groups and approve invoice scope with a correction. Edit R1 to cite the password report for an invoice requirement. Inspect the other suggested source, correct the citation and reverse the action using “never.” Compare the original sentence with the model suggestion, then export Markdown and Word.
