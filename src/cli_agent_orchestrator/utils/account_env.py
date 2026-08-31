"""myai: resolve a profile's ``account`` field to a provider config-dir env
var override (CLAUDE_CONFIG_DIR, CODEX_HOME), so multiple subscription
accounts of the same provider CLI can run without logging in/out.

Not handled yet: Antigravity CLI (agy) -- its state spans multiple
directories with no single override var.

Accounts are declared in ``<CAO_HOME_DIR>/accounts.json``:

    {
      "claude_code": {"account2": "~/myai/accounts/claude-2"},
      "codex": {"account2": "~/myai/accounts/codex-2"}
    }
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
