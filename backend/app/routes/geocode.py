"""Endereço a partir de lat/lon (Nominatim)."""
from fastapi import APIRouter, HTTPException

from app.services import geocode

router = APIRouter()


@router.get("/geocode")
async def get_geocode(lat: float, lon: float):
    try:
        return await geocode.reverso(lat, lon)
    except Exception as e:
        raise HTTPException(502, f"falha no geocode: {e}")
