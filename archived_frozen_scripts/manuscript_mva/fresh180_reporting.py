"""Frozen descriptive reporting. Pure functions: no image/model/file access."""
import collections
import math
import numpy as np

POSITIONS = ('front', 'up', 'down', 'left', 'right')
ATTRIBUTES = ('liquid_interface_visible', 'needle_crosses_interface', 'counterweight_prominent')

def make_detail(row, truth, seed, mode, threshold, choose, angle_error, zoom):
    B, C = truth['B'], truth['C']
    angle = math.degrees(math.atan2(C[1]-B[1], C[0]-B[0])) % 360
    pred, reason = choose(row['predictions'], threshold)
    if row['failure_reason']:
        pred, reason = None, row['failure_reason']
    return dict(id=row['id'], seed=seed, mode=mode, meter=truth['meter'],
                setting=truth['setting'], round=truth['round'], position=truth['position'],
                attributes=truth['attributes'], drift_flag=truth['drift_flag'],
                digital_zoom=zoom['digital_zoom'], is_zoom_10628=zoom['is_zoom_10628'],
                truth_angle_deg=angle, prediction_angle_deg=pred['angle_deg'] if pred else None,
                score=pred['score'] if pred else None,
                error_deg=angle_error(pred['angle_deg'], angle) if pred else None, reason=reason)

def summarize(rows):
    errors = [r['error_deg'] for r in rows if r['error_deg'] is not None]
    assert all(math.isfinite(x) and 0 <= x <= 180 for x in errors)
    n, k = len(rows), len(errors)
    enough = k >= 10
    # User's conservative small-cell rule: counts/coverage and max only below 10 valid outputs.
    return dict(n_truth=n, n_valid=k, n_invalid=n-k, coverage=k/n if n else None,
                mae_deg=float(np.mean(errors)) if enough else None,
                median_deg=float(np.median(errors)) if enough else None,
                p90_deg=float(np.quantile(errors, .9)) if enough else None,
                p95_deg=float(np.quantile(errors, .95)) if enough else None,
                max_deg=max(errors) if k else None,
                over5=sum(e > 5 for e in errors), over10=sum(e > 10 for e in errors),
                over20=sum(e > 20 for e in errors),
                error_distribution_reported=enough,
                suppression_reason=None if enough else 'n_valid_lt_10_counts_coverage_max_only',
                failure_reasons=dict(collections.Counter(r['reason'] for r in rows if r['error_deg'] is None)))

def summarize_groups(details, seeds, modes, meter_settings):
    results = []
    for seed in seeds:
        for mode in modes:
            base = [r for r in details if r['seed'] == seed and r['mode'] == mode]
            groups = [('all', 'all', 'all', base)]
            for meter, settings in meter_settings.items():
                sub = [r for r in base if r['meter'] == meter]
                groups.append(('meter', meter, 'all', sub))
                for setting in settings:
                    groups.append(('meter_setting', meter, setting,
                                   [r for r in sub if r['setting'] == setting]))
            for level, meter, setting, subset in groups:
                # Independent descriptive slices, NOT a Cartesian crossing of all attributes.
                slices = [('none', 'all', subset)]
                slices += [('position', v, [r for r in subset if r['position'] == v]) for v in POSITIONS]
                for attr in ATTRIBUTES:
                    slices += [(attr, v, [r for r in subset if r['attributes'][attr] == v])
                               for v in ('yes', 'no', 'unknown')]
                slices += [('drift_flag', v, [r for r in subset if r['drift_flag'] == v])
                           for v in ('yes', 'no', 'unknown')]
                slices += [('zoom_comparison', 'include_all', subset),
                           ('zoom_comparison', 'exclude_10628', [r for r in subset if not r['is_zoom_10628']]),
                           ('zoom_comparison', 'only_10628', [r for r in subset if r['is_zoom_10628']])]
                for field, value, rows in slices:
                    results.append(dict(seed=seed, mode=mode, level=level, meter=meter,
                                        setting=setting, stratum_field=field, stratum_value=value,
                                        **summarize(rows)))
    return results
