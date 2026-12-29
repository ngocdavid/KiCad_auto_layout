"""Conservative read-only pcbnew compatibility helpers; no routing authorization."""
import re


def via_geometry(p, board, via):
    """Read layer-specific pad diameters over the via's actual copper span.

    Only fall back to the legacy zero-argument API on identified KiCad 8/9
    and a Python signature mismatch. Never try it on KiCad 10 or unknown builds.
    """
    count = int(board.GetCopperLayerCount())
    if not 2 <= count <= 32:
        raise ValueError('Unsupported copper layer count')
    copper = [p.F_Cu] + [getattr(p, f'In{i}_Cu') for i in range(1, count-1)] + [p.B_Cu]
    top, bottom = via.TopLayer(), via.BottomLayer()
    if top not in copper or bottom not in copper or top == bottom:
        raise ValueError('Unsupported via layer span')
    lo, hi = sorted((copper.index(top), copper.index(bottom)))
    version = str(p.GetBuildVersion()) if hasattr(p, 'GetBuildVersion') else ''
    legacy = bool(re.match(r'^[vV]?[89](?:\.|$)', version))
    widths = {}
    for layer in copper[lo:hi+1]:
        try:
            width = via.GetWidth(layer)
        except TypeError:
            if not legacy:
                raise ValueError('Unverified layer-specific via width API')
            width = via.GetWidth()
        width = float(p.ToMM(width))
        if not 0 < width < float('inf'):
            raise ValueError('Invalid via diameter')
        widths[board.GetLayerName(layer)] = round(width, 6)
    return {'diameter_by_layer_mm': widths, 'diameter_mm': max(widths.values()),
            'span_layers': list(widths), 'full_span': lo == 0 and hi == len(copper)-1}
