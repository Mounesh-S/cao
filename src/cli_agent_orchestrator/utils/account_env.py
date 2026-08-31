"""myai extension: resolve a profile's ``account`` field to a provider-specific
config-directory env var override, so multiple subscription accounts for the
same provider CLI can run side by side without logging in/out.

Each provider CLI keeps its OAuth/session state in a directory that the CLI
itself lets you relocate via an env var (verified live for both providers
handled here):

- Claude Code: ``CLAUDE_CONFIG_DIR`` (an empty dir makes the CLI report
  "Not logged in", confirming the override actually takes effect).
- Codex: ``CODEX_HOME`` (documented by Codex itself; ``codex.py``'s own
  comments already note this provider "has no reliable way to resolve
  per-account" -- this module is that resolution).

Antigravity CLI (agy) has no equivalent single-directory override -- its
state is split across ``~/.antigravity``, ``~/.antigravity-cli`` and
``~/.gemini/config`` -- so it is deliberately not handled here yet. Wiring
a second agy account safely needs a directory-swap strategy, not an env var,
and is scoped out of this first pass.

Accounts are declared in ``<CAO_HOME_DIR>/accounts.json``:

    {
      "claude_code": {"default": "~/.claude", "account2": "~/myai/accounts/claude-2"},
      "codex": {"default": "~/.codex", "account2": "~/myai/accounts/codex-2"}
    }

An account name of "default" (or an absent/unset account on the profile)
means "don't override anything" -- the provider CLI uses its normal config
location.
"""

import json
from pathlib import Path
from typing import Dict, Optional

from cli_agent_orchestrator.constants import CAO_HOME_DIR

ACCOUNTS_CONFIG_PATH = CAO_HOME_DIR / "accounts.json"

# provider -> env var the CLI itself honors for relocating its config dir
_PROVIDER_CONFIG_ENV_VAR: Dict[str, str] = {
    "claude_code": "CLAUDE_CONFIG_DIR",
    "codex": "CODEX_HOME",
}


def _load_accounts_config() -> dict:
    if not ACCOUNTS_CONFIG_PATH.exists():
        return {}
    try:
        return json.loads(ACCOUNTS_CONFIG_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def resolve_account_env_var(provider: str, account: Optional[str]) -> Optional[tuple[str, str]]:
    """Return (env_var_name, dir_path) to export before launching this
    provider's CLI, or None when no override applies (no account set, the
    account is "default", the provider has no known override var, or the
    account name isn't declared in accounts.json).
    """
    if not account or account == "default":
        return None

    env_var = _PROVIDER_CONFIG_ENV_VAR.get(provider)
    if env_var is None:
        return None

    accounts = _load_accounts_config()
    provider_accounts = accounts.get(provider, {})
    raw_dir = provider_accounts.get(account)
    if not raw_dir:
        return None

    resolved = str(Path(raw_dir).expanduser())
    return (env_var, resolved)
