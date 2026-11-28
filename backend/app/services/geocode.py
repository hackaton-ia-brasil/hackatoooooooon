"""Endereço a partir de lat/lon via Nominatim (OpenStreetMap), com cache em memória.

Política do Nominatim: User-Agent próprio e no máximo 1 req/s.
"""
import httpx

URL = "https://nominatim.openstreetmap.org/reverse"
HEADERS = {"User-Agent": "socorro-surdos-hackathon/0.1"}

_cache: dict[tuple[float, float], dict] = {}


async def reverso(lat: float, lon: float) -> dict:
    chave = (round(lat, 4), round(lon, 4))  # ~11 m
    if chave in _cache:
        return _cache[chave]
    params = {"lat": lat, "lon": lon, "format": "jsonv2", "accept-language": "pt-BR"}
    async with httpx.AsyncClient(timeout=10, headers=HEADERS) as client:
        r = await client.get(URL, params=params)
        r.raise_for_status()
        dados = r.json()
    resultado = {"endereco": dados.get("display_name", ""), "detalhes": dados.get("address", {})}
    _cache[chave] = resultado
    return resultado
