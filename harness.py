# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Pi coding agent harness (`@earendil-works/pi-coding-agent`).

Runs one headless Pi session per task. Pi runs in the serve container while the
task's files live in the task container. `task-tools.ts` replaces Pi's built-in
`read`, `write`, `edit`, and `bash` tools with versions that operate on the task
container through `taskbridge.Relay`, and the task's MCP servers are proxied
through the same relay. Pi's agent loop handles model calls, tool execution,
retries, and conversation compaction, returning its last response as the final
message.

The model is configured from the environment variables set by the evaluator in
`models.json` for each task. Claude and Gemini models use their native APIs
under Pi's built-in provider names (`anthropic` and `google`) so Pi's catalog
supplies their limits, thinking support, and image input capabilities. Any other
model uses the OpenAI-compatible `MODEL_BASE_URL` and `MODEL_API_KEY` under a
custom `model` provider with `UNKNOWN_MODEL` limits.
"""

from __future__ import annotations

import asyncio
import json
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import tempfile
from typing import Any

import taskbridge

HERE = pathlib.Path(__file__).resolve().parent
# npm ci, from package-lock.json
PI = shutil.which("pi") or str(HERE / "node_modules" / ".bin" / "pi")
# pi's --thinking level: off, minimal, low, medium, high, xhigh or max
THINKING = os.environ.get("PLE_THINKING", "max")
# stop pi this long before the deadline (less on short tasks) so its answer
# arrives
STOP_BEFORE_SEC = int(os.environ.get("PLE_STOP_BEFORE_SEC", "90"))
# controlled improvement switch: 1 (default) enables the engineer protocol
# prompt, the deterministic deliverable guard, and the empty-reply retry; 0
# reproduces the original template behaviour for ablations.
IMPROVE = os.environ.get("PLE_IMPROVEMENTS", "1") != "0"
MAX_REPAIRS = int(os.environ.get("PLE_MAX_REPAIRS", "1"))
CATALOG_TIMEOUT_SEC = 30
# Request features the Google Cloud route for Claude refuses. pi leaves them
# out, and the Anthropic API works without them too.
COMPAT = {
    "supportsStrictTools": False,
    "supportsMidConvoEffort": False,
    "supportsMidConvoSystemMessages": False,
    "supportsMidConvoToolChanges": False,
}
# A model pi's catalog does not know gets these limits; tune them for yours.
UNKNOWN_MODEL = {"input": ["text"], "contextWindow": 128000, "maxTokens": 16384}
NOTE = (
    "You are working on an engineering task. Your tools act on the task's Linux"
    " container, whose working directory is {workdir}; it has no internet"
    " access. Read the whole instruction and the files it points to, put every"
    " deliverable exactly where and in the format the instruction asks, and"
    " check what you wrote. When you are done, reply with a short summary of"
    " what you delivered and where."
)
ENGINEER_NOTE = NOTE + (
    "\n\nWork like a licensed engineer:"
    "\n1. Read the whole instruction and every document it references before"
    " computing. Note the exact deliverable paths, file formats, units, and"
    " which document revision governs."
    "\n2. Write a complete first version of every deliverable to the exact"
    " paths early, then refine it in place."
    "\n3. Before you finish, run a script that verifies every deliverable"
    " exists and opens in its format, recomputes the key numbers independently"
    " from the source data, and checks units and sign conventions. Fix any"
    " failure and rerun."
    "\n4. End with a short summary listing each deliverable path and any"
    " assumption or unresolved ambiguity."
)
DELIVERABLE_RE = re.compile(
    r"(?<![\w./:-])/[A-Za-z0-9_./-]+\.(?:zip|docx|xlsx|pdf|ifc|dxf|md|py|csv|json|doc|xls)",
    re.IGNORECASE,
)


def deliverable_paths(instruction: str) -> list[str]:
  """Extracts absolute deliverable paths named in the task instruction."""
  seen: list[str] = []
  for match in DELIVERABLE_RE.finditer(instruction):
    path = match.group(0).rstrip(".,;)")
    if path not in seen:
      seen.append(path)
  return seen[:20]


async def missing_deliverables(
    session: taskbridge.Session, instruction: str, marker: str
) -> list[str]:
  """Returns deliverables the instruction names that are absent or empty.

  Falls back to counting files created under the workdir since `marker` when
  the instruction names no absolute path.
  """
  paths = deliverable_paths(instruction)
  try:
    if paths:
      checks = "; ".join(
          f"[ -s {shlex.quote(p)} ] && echo OK || echo MISSING"
          for p in paths
      )
      result = await session.exec(checks, timeout_sec=60)
      lines = (result.get("output") or "").split()
      return [p for p, status in zip(paths, lines) if status != "OK"]
    workdir = shlex.quote(session.workdir)
    result = await session.exec(
        f"find {workdir} -xdev -type f -newer {shlex.quote(marker)}"
        " ! -path '*/.git/*' ! -path '*/__pycache__/*' ! -path '*/.cache/*'"
        " 2>/dev/null | head -5",
        timeout_sec=60,
    )
    return [] if (result.get("output") or "").strip() else ["<no new files>"]
  except Exception as exc:  # pylint: disable=broad-exception-caught
    await session.log(f"harness: deliverable check failed: {exc}")
    return []


def provider() -> tuple[str, dict[str, Any]]:
  """Returns the Pi provider name and its `models.json` entry.

  Returns:
    A tuple of `(provider_name, provider_config)`.
  """
  if os.environ.get("ANTHROPIC_BASE_URL"):
    return "anthropic", {
        "baseUrl": os.environ["ANTHROPIC_BASE_URL"],
        "api": "anthropic-messages",
        "apiKey": "$ANTHROPIC_API_KEY",
        "compat": COMPAT,
    }
  if os.environ.get("GOOGLE_GEMINI_BASE_URL"):
    return "google", {
        "baseUrl": os.environ["GOOGLE_GEMINI_BASE_URL"] + "/v1beta",
        "api": "google-generative-ai",
        "apiKey": "$GEMINI_API_KEY",
    }
  return "model", {
      "baseUrl": os.environ["MODEL_BASE_URL"],
      "api": "openai-completions",
      "apiKey": "$MODEL_API_KEY",
  }


def in_catalog(name: str, model: str, env: dict[str, str]) -> bool:
  """Checks whether Pi's built-in model catalog recognizes `model`.

  If the probe hangs beyond `CATALOG_TIMEOUT_SEC` or fails, returns `False` so
  the model is configured explicitly with `UNKNOWN_MODEL` limits.

  Args:
    name: Provider name (`anthropic`, `google`, or `model`).
    model: Model identifier string.
    env: Subprocess environment variables for the Pi CLI probe.

  Returns:
    `True` if `(name, model)` appears in `pi --list-models`, else `False`.
  """
  try:
    out = subprocess.run(
        [PI, "--offline", "--list-models", model],
        env=env,
        capture_output=True,
        text=True,
        timeout=CATALOG_TIMEOUT_SEC,
        check=False,
    ).stdout
  except (subprocess.TimeoutExpired, OSError):
    return False
  return any(line.split()[:2] == [name, model] for line in out.splitlines())


def configure(
    agent_dir: pathlib.Path,
    relay: taskbridge.Relay,
    session: taskbridge.Session,
    env: dict[str, str],
) -> tuple[str, str]:
  """Writes Pi's model, settings, and MCP configuration files for a task.

  Args:
    agent_dir: Directory where Pi reads its configuration files.
    relay: Local HTTP relay for the task container and its MCP servers.
    session: Active task session.
    env: Environment dictionary passed to Pi subprocesses.

  Returns:
    A tuple of `(provider_name, model_name)`.
  """
  model = os.environ["MODEL_NAME"]
  name, config = provider()
  models = agent_dir / "models.json"
  # `pi --list-models` reads the provider here
  models.write_text(json.dumps({"providers": {name: config}}))
  if not in_catalog(name, model, env):
    config["models"] = [{"id": model, "name": model, **UNKNOWN_MODEL}]
    models.write_text(json.dumps({"providers": {name: config}}))
  settings = {
      "defaultProjectTrust": "never",
      "quietStartup": True,
      "cacheWarming": "off",
      "retry": {"maxRetries": 6, "maxAgentDelayMs": 60000},
  }
  (agent_dir / "settings.json").write_text(json.dumps(settings))
  servers = {
      s["name"]: {"url": relay.mcp_url(s["name"]), "timeout": 300}
      for s in session.mcp_servers
  }
  (agent_dir / "mcp.json").write_text(json.dumps({"mcpServers": servers}))
  return name, model


class Run:
  """Tracks JSON stream events from a single Pi subprocess run."""

  def __init__(self, session: taskbridge.Session, model: str):
    self.session, self.model, self.replies = session, model, 0

  async def on_event(self, event: dict[str, Any]) -> None:
    """Processes a parsed JSON event from Pi, updating final message and usage.

    Args:
      event: Decoded JSON event dictionary from Pi's stdout stream.
    """
    kind, message = event.get("type"), event.get("message") or {}
    if kind == "message_end" and message.get("role") == "assistant":
      self.replies += 1
      text = "\n".join(
          b.get("text", "")
          for b in message.get("content") or []
          if b.get("type") == "text"
      )
      if text.strip():
        self.session.final_message = text.strip()
      if message.get("stopReason") == "error":
        await self.session.log(
            f"pi: model error: {message.get('errorMessage')}"
        )
      # input_tokens counts cached prompt tokens too
      u = message.get("usage") or {}
      await self.session.usage(
          self.model,
          input_tokens=u.get("input", 0)
          + u.get("cacheRead", 0)
          + u.get("cacheWrite", 0),
          output_tokens=u.get("output", 0),
          cache_read_tokens=u.get("cacheRead", 0),
      )
    elif kind == "tool_execution_start":
      await self.session.log(
          f"pi: {event.get('toolName')} {json.dumps(event.get('args'))[:300]}"
      )
    elif kind in ("auto_retry_start", "compaction_start"):
      await self.session.log(f"pi: {kind} {json.dumps(event)[:300]}")

  async def on_line(self, line: bytes) -> None:
    """Parses a raw stdout line from Pi as JSON and forwards it to `on_event`.

    Args:
      line: Raw line bytes emitted by Pi.
    """
    try:
      event = json.loads(line)
    except ValueError:
      return
    if isinstance(event, dict):
      await self.on_event(event)


async def solve(session: taskbridge.Session) -> str:
  """Runs Pi on a single task and returns the final response.

  With PLE_IMPROVEMENTS enabled, adds the engineer-protocol prompt, retries a
  run that produced no assistant reply, and runs one repair pass if the
  instruction's named deliverables are still missing or empty when Pi ends.

  Args:
    session: Active task session.

  Returns:
    The final message produced by Pi.

  Raises:
    RuntimeError: If Pi exits before the model produces any assistant reply.
  """
  marker = "/tmp/.ple_start"
  if IMPROVE:
    try:
      await session.exec(f"touch {marker}", timeout_sec=30)
    except Exception:  # pylint: disable=broad-exception-caught
      pass
  with tempfile.TemporaryDirectory(
      prefix="pi-",
      dir=os.environ.get("HOME") or None,
      ignore_cleanup_errors=True,
  ) as scratch:
    agent_dir, work = (
        pathlib.Path(scratch) / "agent",
        pathlib.Path(scratch) / "work",
    )
    agent_dir.mkdir()
    work.mkdir()
    async with taskbridge.Relay(session) as relay:
      env = relay.env()
      env.update(
          PI_CODING_AGENT_DIR=str(agent_dir),
          PI_OFFLINE="1",
          PI_SKIP_VERSION_CHECK="1",
          PI_TELEMETRY="0",
          NODE_NO_WARNINGS="1",
          TASK_WORKDIR=session.workdir,
      )
      name, model = await asyncio.to_thread(
          configure, agent_dir, relay, session, env
      )
      argv = [
          PI,
          "--print",
          "--mode",
          "json",
          "--no-session",
          "-nc",
          "-ns",
          "-np",
          "-na",
          "-e",
          str(HERE / "task-tools.ts"),
          "--provider",
          name,
          "--model",
          model,
          "--thinking",
          THINKING,
          "--append-system-prompt",
          (ENGINEER_NOTE if IMPROVE else NOTE).format(workdir=session.workdir),
      ]

      async def run_once(prompt: str, stop: float) -> tuple[Run, Any]:
        run = Run(session, model)
        finished = await taskbridge.run_process(
            argv,
            session,
            env=env,
            cwd=str(work),
            on_line=run.on_line,
            stdin=prompt.encode(),
            stop_before_sec=stop,
            log_prefix="pi: ",
        )
        return run, finished

      run, done = await run_once(session.instruction, STOP_BEFORE_SEC)
      any_replies = run.replies > 0
      # Retry once if the model never answered (transient endpoint error).
      if (
          IMPROVE
          and not any_replies
          and not done.stopped
          and (session.time_left() or 0) > 300
      ):
        await session.log(
            "harness: pi exited without an assistant reply; retrying once"
        )
        run, done = await run_once(session.instruction, STOP_BEFORE_SEC)
        any_replies = run.replies > 0

      # Deterministic deliverable guard: if named deliverables are missing or
      # empty after the run, give Pi one repair pass.
      repairs = 0
      while (
          IMPROVE
          and repairs < MAX_REPAIRS
          and not done.stopped
          and (session.time_left() or 0) > 420
      ):
        missing = await missing_deliverables(
            session, session.instruction, marker
        )
        if not missing:
          break
        repairs += 1
        await session.log(
            "harness: repair pass "
            f"{repairs} for missing deliverables: {', '.join(missing)[:500]}"
        )
        repair_prompt = (
            session.instruction
            + "\n\n[HARNESS NOTICE] Your earlier attempt on this task ended"
            " with these required deliverables missing or empty: "
            + ", ".join(missing)
            + ". The task is not finished. Create or repair them now at the"
            " exact paths and formats the instruction requires, verify them,"
            " and reply with a short summary of what you delivered."
        )
        run, done = await run_once(repair_prompt, STOP_BEFORE_SEC)
        if not run.replies:
          break
        any_replies = True
  if not any_replies:
    raise RuntimeError(
        f"pi exited with {done.code} before the model answered:"
        f" {done.stderr[-2000:]}"
    )
  return session.final_message or "(pi stopped without a final message)"
