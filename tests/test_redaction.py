from __future__ import annotations

import hashlib
import io
import os

from repoops.verification import _redact, _stream_evidence


def test_overlap_does_not_extend_original_preview_boundary() -> None:
    secret = "S" * 30 + "END"
    raw = "|".join([secret] * 3).encode()
    digest, preview, truncated = _stream_evidence(io.BytesIO(raw), 50, (secret,))
    assert digest == hashlib.sha256(raw).hexdigest()
    assert preview == "[REDACTED]|[REDACTED]\n[TRUNCATED]"
    assert truncated


def test_environment_surrogateescape_is_redacted_and_json_safe() -> None:
    secret = "a\udcffz"
    raw = os.fsencode(secret)
    assert _stream_evidence(io.BytesIO(raw), 64, (secret,))[1] == "[REDACTED]"
    assert _redact("prefix:" + secret, (secret,)) == "prefix:[REDACTED]"
    assert "\udcff" not in _redact("unknown:\udcff", ())


def test_preview_retains_existing_redaction_and_handles_overlapping_tokens() -> None:
    secret = "sensitive-secret-value"
    raw = ("prefix:" + secret + "\n").encode()
    assert _stream_evidence(io.BytesIO(raw), 16, (secret,))[1] == "prefix:[REDACTED\n[TRUNCATED]"
    assert _stream_evidence(io.BytesIO(b"plain\n"), 64, ())[1] == "plain\n"
    assert _stream_evidence(io.BytesIO(b"ABCD"), 64, ("ABC", "BCD"))[1] == "[REDACTED]"
    assert _stream_evidence(io.BytesIO("pré:秘密".encode()), 64, ("秘密",))[1] == "pré:[REDACTED]"
