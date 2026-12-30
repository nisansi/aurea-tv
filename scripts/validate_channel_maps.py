#!/usr/bin/env python3
"""Fail CI when a source ID points at the wrong packaged Áurea channel."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

EXPECTED_CHANNELS = [
    "La 1", "La 2", "Antena 3", "Cuatro", "Telecinco", "laSexta", "FDF", "DMAX",
    "Movistar Plus+", "M+ Cine Español", "M+ Comedia", "M+ Drama", "M+ Acción",
    "M+ LaLiga 1", "M+ LaLiga 2", "M+ LaLiga 3", "M+ LaLiga 4", "M+ LaLiga 5",
    "M+ LaLiga 6", "M+ LaLiga HyperMotion 1", "M+ LaLiga HyperMotion 2",
    "M+ LaLiga HyperMotion 3", "M+ LaLiga HyperMotion 4", "M+ LaLiga HyperMotion 5",
    "DAZN LaLiga 1", "DAZN LaLiga 2", "DAZN LaLiga 3", "DAZN LaLiga 4",
    "DAZN LaLiga 5", "M+ Liga de Campeones 1", "M+ Liga de Campeones 2",
    "M+ Liga de Campeones 3", "M+ Liga de Campeones 4", "M+ Liga de Campeones 5",
    "M+ Liga de Campeones 6", "M+ Liga de Campeones 7", "M+ Liga de Campeones 8",
    "M+ Liga de Campeones 9", "M+ Liga de Campeones 10", "Primera Federación 1",
    "Primera Federación 2", "Primera Federación 3", "DAZN 1", "DAZN 2", "DAZN 3",
    "DAZN 4", "DAZN F1", "DAZN MotoGP", "DAZN ACB", "M+ Baloncesto",
    "DAZN Baloncesto 2", "DAZN Baloncesto 3",
    "M+ Baloncesto 2", "M+ Baloncesto 3", "M+ Baloncesto 4", "M+ Baloncesto 5",
]


def validate_mapping(name: str, mapping: dict[str, Any], catalog: list[dict]) -> list[str]:
    errors = []
    for source_id, target in mapping.items():
        index = target[0] if isinstance(target, (tuple, list)) else target
        if not isinstance(index, int) or not 0 <= index < len(catalog):
            errors.append(f"{name}: {source_id!r} apunta a índice inválido {index!r}")
            continue
        actual = catalog[index].get("name")
        expected = EXPECTED_CHANNELS[index]
        if actual != expected:
            errors.append(
                f"{name}: {source_id!r} apunta a {index} ({actual!r}); "
                f"el catálogo esperado contiene {expected!r}"
            )
    return errors


def validate(package: Path) -> dict[str, int]:
    catalog_path = package / "channels.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    if not isinstance(catalog, list) or len(catalog) != len(EXPECTED_CHANNELS):
        raise ValueError(
            f"Catálogo inesperado: se esperaban {len(EXPECTED_CHANNELS)} canales; "
            f"se encontraron {len(catalog) if isinstance(catalog, list) else 'datos inválidos'}"
        )

    for index, expected in enumerate(EXPECTED_CHANNELS):
        actual = catalog[index].get("name")
        if actual != expected:
            raise ValueError(
                f"Catálogo cambiado en posición {index}: esperado {expected!r}, recibido {actual!r}"
            )

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from scripts import orange_epg, movistarplus_epg, movistar_api_epg, open_epg

    maps = {
        "Orange TV": orange_epg.CHANNEL_MAP,
        "Movistar Plus XMLTV": movistarplus_epg.CHANNEL_MAP,
        "Movistar Plus HTML": movistarplus_epg.HTML_CHANNEL_MAP,
        "Movistar Plus landing pages": movistarplus_epg.LANDING_CHANNEL_MAP,
        "Movistar OTT API": movistar_api_epg.CHANNEL_NAME_MAP,
        "Open-EPG Spain": open_epg.CHANNEL_MAP,
    }
    errors = []
    counts = {}
    for name, mapping in maps.items():
        errors.extend(validate_mapping(name, mapping, catalog))
        counts[name] = len(mapping)
    if errors:
        raise ValueError("\n".join(errors))
    return counts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    args = parser.parse_args()
    counts = validate(args.package)
    print(
        "Correspondencias verificadas contra el catálogo real: "
        + ", ".join(f"{name}={count}" for name, count in counts.items())
    )
    print(f"Catálogo validado: {len(EXPECTED_CHANNELS)} canales; ningún índice apunta a otro canal.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
