"""
User settings and configuration for pycansim.

Adapted from pycancensus. Note: Statistics Canada data is public,
so no API key is required. This module manages cache path settings.
"""

import os
import json
from pathlib import Path
from typing import Optional, Dict, Any


# Global variable to store cache path
_CACHE_PATH = None


# Config file location
def _get_config_path() -> Path:
    """Get the path to the config file."""
    config_dir = Path.home() / ".pycansim"
    config_dir.mkdir(exist_ok=True, mode=0o700)  # Secure permissions
    return config_dir / "config.json"


def _load_config() -> Dict[str, Any]:
    """Load configuration from file."""
    config_path = _get_config_path()
    if config_path.exists():
        try:
            with open(config_path, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {}
    return {}


def _save_config(config: Dict[str, Any]) -> None:
    """Save configuration to file."""
    config_path = _get_config_path()
    try:
        with open(config_path, "w") as f:
            json.dump(config, f, indent=2)
        # Set secure file permissions (read/write for owner only)
        config_path.chmod(0o600)
    except IOError as e:
        print(f"Warning: Could not save config file: {e}")


def set_cansim_cache_path(cache_path: str, install: bool = False) -> None:
    """
    Set the local cache path for downloaded Statistics Canada data.

    Parameters
    ----------
    cache_path : str
        Path to directory for caching downloaded data.
    install : bool, default False
        If True, saves the cache path persistently for future sessions.

    Examples
    --------
    >>> import pycansim
    >>> pycansim.set_cansim_cache_path("./data_cache")
    >>> pycansim.set_cansim_cache_path("./data_cache", install=True)  # Persist
    """
    global _CACHE_PATH

    cache_path = Path(cache_path).expanduser().resolve()

    # Create directory if it doesn't exist
    cache_path.mkdir(parents=True, exist_ok=True)

    _CACHE_PATH = str(cache_path)

    if install:
        # Save to config file for persistence
        config = _load_config()
        config["cache_path"] = str(cache_path)
        _save_config(config)
        print(f"Cache path set to: {cache_path} and saved persistently.")
    else:
        print(f"Cache path set to: {cache_path} for current session.")


def get_cache_path() -> str:
    """
    Get the current cache path.

    Returns
    -------
    str
        The current cache path.
    """
    global _CACHE_PATH

    # Check session variable first
    if _CACHE_PATH is not None:
        return _CACHE_PATH

    # Check environment variable
    env_path = os.environ.get("CANSIM_CACHE_PATH")
    if env_path:
        _CACHE_PATH = env_path
        return _CACHE_PATH

    # Check config file
    config = _load_config()
    config_path = config.get("cache_path")
    if config_path:
        _CACHE_PATH = config_path
        return _CACHE_PATH

    # Default to user's home directory
    default_path = Path.home() / ".pycansim" / "cache"
    default_path.mkdir(parents=True, exist_ok=True)
    _CACHE_PATH = str(default_path)

    return _CACHE_PATH


def show_cansim_cache_path() -> None:
    """
    Display the current cache path.

    Examples
    --------
    >>> import pycansim
    >>> pycansim.show_cansim_cache_path()
    Current cache path: /Users/username/.pycansim/cache
    """
    cache_path = get_cache_path()
    print(f"Current cache path: {cache_path}")


def remove_cache_path() -> None:
    """
    Reset cache path to default for session and remove from persistent storage.
    """
    global _CACHE_PATH
    _CACHE_PATH = None

    # Remove from environment variable if set
    if "CANSIM_CACHE_PATH" in os.environ:
        del os.environ["CANSIM_CACHE_PATH"]

    # Remove from config file
    config = _load_config()
    if "cache_path" in config:
        del config["cache_path"]
        _save_config(config)
        print("Cache path removed from persistent storage (reset to default).")
    else:
        print("Cache path reset to default for current session.")


# Convenience aliases matching R cansim naming
set_cache_path = set_cansim_cache_path
show_cache_path = show_cansim_cache_path
