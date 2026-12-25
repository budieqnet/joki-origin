"""Skema validasi konfigurasi joki menggunakan Pydantic v2.

Modul ini menyediakan model Pydantic untuk memvalidasi struktur konfigurasi
model yang dimuat dari config.json, sehingga validasi skema tidak lagi
terjadi secara manual dengan pengecekan field tunggal di config.py.
"""

from pydantic import BaseModel, Field, field_validator


class ModelConfig(BaseModel):
    """Skema untuk satu entri model di config.json."""

    name: str
    base_url: str
    model: str
    provider: str
    max_tokens: int = Field(gt=0)
    api_keys: list[str] = Field(default_factory=list)
    context_window: int | None = None
    max_iterations: int | None = None
    dry_threshold: int | None = None
    max_tool_calls: int | None = None
    temperature: float | None = None
    top_p: float | None = None
    fallback: str | None = None
    default: bool | None = None
    effective_context: int | None = None
    extra_body: dict[str, object] | None = None

    @field_validator("api_keys", mode="before")
    @classmethod
    def _normalize_api_keys(cls, value: object) -> list[str]:
        """Migrasi legacy `api_key` string menjadi list."""
        if value is None:
            return []
        if isinstance(value, str):
            return [value] if value else []
        if isinstance(value, list):
            return [str(k) for k in value]
        return []
