"""Secure credential storage. Requires optional keyring package on Windows."""
import os

_SERVICE = "Recodoc"


def _backend():
    try:
        import keyring
    except ImportError as exc:
        raise RuntimeError("Install the windows-credentials extra to use Credential Manager") from exc
    backend_cls = type(keyring.get_keyring())
    if os.name == "nt" and "windows" not in f"{backend_cls.__module__}.{backend_cls.__name__}".lower():
        raise RuntimeError("No Windows Credential Manager backend is active")
    return keyring


def set_secret(account: str, secret: str) -> None:
    _backend().set_password(_SERVICE, account, secret)


def get_secret(account: str) -> str | None:
    return _backend().get_password(_SERVICE, account)


def delete_secret(account: str) -> None:
    try:
        _backend().delete_password(_SERVICE, account)
    except Exception as exc:
        if "password was not found" not in str(exc).lower() and "not found" not in str(exc).lower():
            raise
