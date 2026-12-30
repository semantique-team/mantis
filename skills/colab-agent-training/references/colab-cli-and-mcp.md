# Google Colab CLI, MCP Server, and Manual Fallback

> Always check upstream READMEs before relying on newly added flags: [googlecolab/colab-cli](https://github.com/googlecolab/colab-cli) and [googlecolab/colab-mcp](https://github.com/googlecolab/colab-mcp).

## 1. Option A — `google-colab-cli` (Preferred for Reproducible Jobs)

Install:

```sh
uv tool install google-colab-cli
# or: pip install google-colab-cli
```

Core commands verified from the upstream README:

```sh
# Ephemeral one-shot job (provisions VM, runs script, tears down on exit)
colab run --gpu A100 train.py --epochs 10

# Keep VM alive for inspection after completion (remember to stop it!)
colab run --gpu T4 --keep train.py --epochs 1

# Persistent named session execution (script or notebook)
colab exec -s my-session -f train.py --env SEED=0
colab exec -s my-session -f report.ipynb

# SSH shell or one-shot diagnostic command inside /content
colab ssh -s my-session
colab ssh -s my-session -- nvidia-smi
```

Supported accelerator flags include `--gpu <type>` (`T4`, `L4`, `A100`, `H100`), `--tpu`, and `--high-mem`. Note that `.ipynb` execution writes `<basename>_output.ipynb`.

## 2. Option B — `googlecolab/colab-mcp` (Interactive Agent Debugging)

Useful when the agent needs iterative kernel exploration, notebook building, or inspecting intermediate errors inside a live Colab session.

Requires `uv`. Example MCP client entry:

```json
{
  "mcpServers": {
    "colab-mcp": {
      "command": "uvx",
      "args": ["git+https://github.com/googlecolab/colab-mcp"],
      "timeout": 30000
    }
  }
}
```

Use MCP for interactive prototyping and smoke tests, then promote full training runs to reproducible scripts (`colab run` or a clean snapshot notebook).

## 3. Code & Data Hygiene Rules (Lessons from ANT-4B / ANT-08B)

- **Uncommitted tree risk:** `git archive` silently drops uncommitted edits under test, while ad-hoc manual zips risk stale files or wrong `/kaggle/input` archives. `scripts/snapshot_manifest.py --pack` records `git HEAD`, dirty count, and SHA-256 of every included file deterministically.
- **No secrets in uploads:** `snapshot_manifest.py` fails closed (exit `2`) on `.env`, `*.pem`, `*.key`, `id_rsa*`, `*credentials*.json`, and `*secret*`.
- **Verify exact archive name:** when attaching a dataset/snapshot on Colab or Kaggle, assert the exact filename and SHA-256 in cell 1 instead of grabbing the first file in `/kaggle/input`.
- **Atomic writes & CUDA safety:** avoid frequent `.item()` / device-side scalar conversions inside CUDA loops; write checkpoints atomically (temp + `fsync` + `os.replace`) including optimizer/scheduler/RNG state.

## 4. Windows Client Gotchas

- **Python & shell syntax:** invoke `py -3` or `python` when `python3` is not installed (or opens the Microsoft Store stub); PowerShell uses backtick `` ` `` instead of `\` for line continuation and `$env:VAR="value"` for environment variables.
- **Line endings (CRLF vs LF):** Colab VMs run Linux. Ensure any `.sh` scripts or shell entrypoints packed from Windows use LF line endings (`.gitattributes`: `*.sh text eol=lf`), otherwise `bash` fails with `\r: command not found`.
- **Tar paths & permissions:** `scripts/snapshot_manifest.py` normalizes archive paths to POSIX `/` and zeros timestamps/UID/GID so archives packed on Windows extract cleanly on Colab/Kaggle. Note that Windows file attributes do not preserve POSIX executable bits (`chmod +x` on Linux, or invoke via `sh script.sh` / `python script.py`).
- **MCP config location:** check your MCP client's Windows config path (commonly under `%APPDATA%` or `%USERPROFILE%`) and prefer running `uv` / `uvx` from a clean terminal or WSL2 if Windows symlink/cache permissions interfere.

## 5. Manual Colab / Kaggle Fallback

If CLI/MCP auth is unavailable or you run on free-tier Kaggle:

1. Generate `code-snapshot.tar.gz` and `snapshot-manifest.json` locally.
2. Upload explicitly to a private dataset (Kaggle) or Google Drive (Colab) and check its SHA-256 in cell 1 before extracting.
3. Run the 20-step smoke test, save periodic resumable checkpoints to persistent storage, and download + verify SHA-256 locally before closing the notebook.
