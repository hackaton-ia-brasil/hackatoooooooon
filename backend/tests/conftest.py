"""Configuração comum dos testes."""
import pytest

@pytest.fixture(autouse=True)
def _modo_telefone(monkeypatch):
    """Testes rodam no modo padrão (telefone), mesmo se o .env da máquina estiver em "navegador"."""
    from app import config
    monkeypatch.setattr(config, "MODO_LIGACAO", "telefone")
