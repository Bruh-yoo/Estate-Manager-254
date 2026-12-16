"""Shared plot API serialization helpers."""

from __future__ import annotations

from app.models.property import Plot
from app.schemas.property import PlotDetailResponse, PlotResponse


def plot_response(plot: Plot) -> PlotResponse:
    coords = plot.coordinates if isinstance(plot.coordinates, dict) else {}
    zone_code = None
    zone_rel = getattr(plot, "zone", None)
    if zone_rel is not None and getattr(zone_rel, "code", None):
        zone_code = zone_rel.code
    return PlotResponse(
        id=plot.id,
        plot_number=plot.plot_number,
        block=plot.block,
        size_sq_m=float(plot.size_sq_m) if plot.size_sq_m is not None else None,
        size_sq_f=float(plot.size_sq_f) if plot.size_sq_f is not None else None,
        category=plot.category,
        type=plot.type,
        status=plot.status,
        zone_id=plot.zone_id,
        occupancy_type=coords.get("occupancy_type"),
        zone_code=zone_code,
    )


def plot_detail_response(plot: Plot) -> PlotDetailResponse:
    base = plot_response(plot)
    return PlotDetailResponse(
        **base.model_dump(),
        coordinates=plot.coordinates if isinstance(plot.coordinates, dict) else None,
        amenities=plot.amenities,
    )


__all__ = ["plot_detail_response", "plot_response"]
