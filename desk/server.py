"""Loopback-only project desk. Run with Python 3.10+ from any directory."""
import argparse
import hashlib
import json
import os
import tempfile
import threading
import urllib.request
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / 'project'
STATES = ['Active', 'Next', 'Blocked', 'Done', 'Parked']
TABLES = ('nine-third-group', 'nine-trim-cost', 'nine-hold-decay', 'nine-holdout-joint', 'nine-region-trim', 'nine-trim-stance', 'nine-region-joint', 'nine-region-motion', 'nine-region', 'nine-band-transfer', 'nine-free-frames', 'harness-chart', 'harness-omit', 'body-step', 'body-balance', 'body-motion', 'body-panels', 'body-sizes', 'harness-height', 'fit', 'fit-forms', 'budget', 'budget-preferences', 'coverage', 'cost-options', 'adjustment', 'body-envelope', 'arm-width', 'arm-reach',
          'mass-evidence', 'mass-bridge', 'adjustment-shortcuts', 'climb-scope', 'site-boundary',
          'rig-poses', 'rig-profiles', 'rig-comparison', 'rig-replay', 'rig-population', 'rig-bands',
          'carried-mass', 'carried-space', 'carried-balance', 'carried-motion', 'fixed-motion', 'fixed-rise', 'fixed-joint',
          'hand-replay', 'wrist-replay', 'leg-drop', 'leg-gap-survey', 'arm-sections', 'chest-shapes', 'combined', 'thigh-shape', 'carried-split', 'carried-reverse', 'carried-light', 'carried-middle', 'segment-identity', 'band-settings', 'band-replay', 'panel-spacing', 'torso-markers', 'torso-holdout', 'band-joins', 'waist-ring', 'waist-rims', 'rim-edges', 'waist-width', 'waist-anchor', 'width-check', 'anchor-fine', 'shoulder-shape', 'belt-curve', 'belt-joint', 'belt-between', 'current-survey', 'shoulder-front', 'front-survey', 'choice-motion', 'head-control', 'head-holdout', 'head-zero', 'thigh-choice', 'turn-check', 'turn-steps', 'step-replay', 'path-fallback', 'path-clips', 'path-blend', 'share-grid', 'share-exception', 'panel-opposition', 'chest-rim', 'rim-sample', 'belt-front', 'front-motion', 'block-volume', 'block-fit', 'pack-motion', 'pack-height', 'pack-frames', 'pack-offset', 'pack-rear', 'pack-tilt', 'segment-results', 'segment-inventory', 'segment-depth', 'spatial-sweep', 'spatial-start', 'posture-side', 'divided-report', 'divided-cases', 'lateral-report', 'flank-report', 'pair-clearance', 'weight-report', 'traction-ledger', 'traction-motion', 'traction-peak', 'approach-study', 'approach-results', 'cargo-choices', 'cargo-results', 'front-recheck', 'rear-cases', 'rear-results', 'side-results', 'adjust-layout', 'adjust-results', 'packed-layout', 'packed-results', 'loaded-start', 'loaded-fixed', 'loaded-settle', 'drive-comparison', 'light-balance', 'shift-study', 'slide-ranges', 'system-screen', 'drive-prices', 'turn-travel', 'central-pull', 'roll-response', 'roll-timing', 'common-command', 'pulse-response', 'raised-response', 'line-clearance', 'torso-routes', 'reach-paths', 'shoulder-travel', 'waist-route', 'rear-start', 'endpoint-clearance', 'endpoint-effects', 'bent-support', 'arm-gaps', 'fixed-bends', 'pull-occupancy', 'pull-locations', 'high-paths', 'end-routes', 'high-start', 'high-response', 'twist-response', 'light-pulse-response', 'wide-contact', 'contact-fit', 'guided-fit', 'return-trip', 'descent-loss', 'equal-motion', 'single-motor', 'basket-limits', 'geared-screen', 'light-gear', 'sole-return', 'floor-response', 'drive-window', 'return-energy', 'charge-replay', 'start-shift', 'soft-contact', 'shared-depth', 'midpoint', 'contact-entry', 'entry-distance', 'fixed-entry', 'fixed-ascent', 'frame-fit', 'slower-climb', 'line-inventory', 'lower-hold', 'lower-ascent', 'torso-hold', 'size-spans', 'size-choice', 'panel-spans', 'panel-split', 'panel-bands', 'setting-motion', 'fixed-targets', 'ascent-panels', 'start-floor', 'static-entry', 'posture-path', 'fixed-foot', 'foot-offset', 'slip-path', 'entry-length', 'equal-length', 'foot-response', 'timed-floor', 'drive-transfer', 'transfer-control', 'continuous-climb', 'climb-range', 'landing-check', 'stance-return', 'joint-cost', 'stop-cost', 'limited-stop', 'heavy-return', 'second-reading', 'shape-climb', 'shape-return', 'shape-return-light', 'shared-pickup', 'smooth-pickup', 'pause-pickup', 'shared-trip', 'mass-trip', 'fit-budget', 'technic-budget', 'stop-room', 'lower-stop', 'lower-stop-fine', 'return-clearance', 'floor-interrupt', 'floor-refine', 'floor-line', 'floor-ramp', 'late-floor', 'contact-work', 'free-motion', 'harness-room', 'brake-options', 'layout-split', 'split-motion', 'entry-panels', 'stance-scale', 'panel-proportions', 'panel-ends', 'panel-waist', 'panel-range', 'panel-pilot', 'panel-chest', 'chest-entry', 'chest-turn', 'band-turn', 'box-audit', 'nine-boxes', 'nine-motion', 'nine-axes', 'nine-clip', 'nine-second', 'nine-shift', 'nine-regression', 'nine-balance', 'nine-groups', 'nine-front', 'nine-replay', 'nine-core', 'nine-column', 'nine-height', 'nine-stagger', 'nine-pelvis', 'nine-thigh', 'small-brake', 'small-stop', 'nine-pair', 'nine-divide', 'nine-pull', 'nine-brace', 'nine-detour', 'nine-close', 'nine-spacing', 'nine-reach', 'nine-ends', 'nine-via', 'nine-persist', 'nine-branch', 'nine-hold', 'nine-rise', 'nine-trip', 'nine-floor', 'nine-recovery', 'nine-balance-return', 'nine-bias', 'nine-elbow', 'nine-wrist', 'nine-grip', 'nine-midpoint', 'nine-grip-recheck', 'nine-grip-overlap', 'nine-lower', 'nine-bends', 'nine-bend-replay', 'nine-bend-trade', 'nine-split-map', 'nine-spans', 'nine-spans-replay', 'nine-radii', 'nine-levels', 'nine-targets', 'nine-both', 'nine-revised', 'nine-observe', 'nine-infer-return', 'nine-warning', 'nine-expand', 'nine-ledger', 'nine-weights', 'nine-power', 'nine-load', 'nine-pack', 'nine-weighted', 'nine-reverse', 'nine-near', 'nine-depth', 'nine-depth-fit', 'nine-depth-lower', 'nine-depth-stance', 'nine-depth-edge', 'nine-chest-dip', 'nine-chest-arm', 'nine-chest-angles', 'nine-remaining', 'nine-bands-together', 'nine-row-choice', 'nine-row-motion', 'nine-row-gap', 'nine-row-heavy-motion', 'nine-row-heavy-gap', 'nine-contact', 'nine-donning', 'nine-delay', 'nine-sample', 'nine-hip-joint', 'nine-turn-joint', 'nine-return-matrix', 'nine-profile-link', 'nine-mid', 'nine-reserve', 'nine-location-link', 'nine-sweep-map', 'nine-map-transfer', 'nine-stock-motion', 'nine-range-motion', 'nine-range-landing')
CAD_FILES = {
    'index.html': 'text/html', 'viewer.js': 'text/javascript', 'viewer.css': 'text/css',
    'report.json': 'application/json', 'preview.png': 'image/png',
    'short.glb': 'model/gltf-binary', 'tall.glb': 'model/gltf-binary',
    'short.step': 'model/step', 'tall.step': 'model/step',
    'r1/short.glb': 'model/gltf-binary', 'r1/tall.glb': 'model/gltf-binary',
    'r1/report.json': 'application/json',
}
SOURCES = ['assembly.md', 'nine-trim-descent.md', 'nine-spatial-sole.md', 'nine-hold-decay.md', 'nine-contact-groups.md', 'nine-upper-tensor.md', 'nine-fit-change.md', 'nine-trim-hold-3d.md', 'nine-trim-cost.md', 'nine-third-group.md', 'nine-trim-space.md', 'nine-donning-range.md', 'nine-support-gap.md', 'nine-descent-input.md', 'nine-trip-charge.md', 'nine-descent-replay.md', 'nine-span-transfer.md', 'nine-three-settings.md', 'nine-decay-sensitivity.md',
           'nine-region-tensor.md', 'nine-hold-modes.md', 'nine-twist-hold.md', 'nine-bias-bounds.md', 'nine-region-trim.md', 'nine-scope-cost.md', 'nine-trim-stance.md', 'nine-trim-holdout.md', 'nine-hold-state.md', 'nine-trim-mass.md', 'nine-trim-view.md', 'nine-flex-hold.md', 'nine-holdout-stance.md', 'nine-holdout-complete.md', 'nine-holdout-joint.md', 'nine-flex-tangent.md',
           'nine-roll-hold.md', 'nine-region-bias.md', 'nine-lateral-law.md', 'nine-region-complete.md', 'nine-region-joint.md', 'nine-direct-field.md', 'nine-region-mass.md', 'nine-retained.md', 'nine-region-motion.md', 'nine-region-scope.md', 'nine-region.md', 'nine-region-view.md', 'nine-region-transfer.md', 'nine-region-access.md', 'nine-lateral-split.md', 'nine-region-interior.md', 'nine-region-stance.md',
           'nine-free-margin.md', 'nine-exterior.md', 'nine-free-frames.md', 'nine-site-scope.md', 'nine-package-room.md', 'nine-site-stock.md',
           'nine-free-shape.md', 'nine-free-limit.md', 'nine-band-transfer.md', 'nine-adjust-hit.md', 'nine-band-inset.md', 'nine-adjust-mass.md', 'nine-adjust-view.md', 'nine-band-survey.md', 'nine-band-replay.md', 'nine-band-adjust.md', 'nine-fit-audit.md', 'nine-small-catalogue.md', 'nine-short-stock.md', 'nine-enclosure-mass.md', 'nine-band-pair.md',
           'nine-light-landing.md', 'nine-offset-guard.md', 'nine-offset-motion.md', 'nine-offset-space.md', 'nine-band-view.md', 'nine-offset-cut.md', 'nine-lower-map.md', 'nine-lower-shift.md', 'nine-range-landing.md', 'nine-split-budget.md', 'nine-leg-coverage.md', 'nine-lower-pair.md', 'nine-lower-capacity.md', 'nine-lower-limit.md', 'nine-lower-offset.md', 'nine-wall-hold.md', 'nine-lower-view.md', 'nine-offset-shift.md', 'nine-range-motion.md', 'nine-lower-match.md', 'nine-box-trim.md', 'nine-stock-moments.md', 'nine-map-split.md', 'nine-stock-motion.md', 'nine-stock-budget.md', 'nine-inventory-scope.md', 'nine-map-consistency.md', 'nine-box-witness.md', 'nine-box-frames.md', 'nine-stock-scope.md', 'nine-box-view.md', 'nine-stock-return.md', 'nine-map-adjust.md', 'nine-inventory-runs.md', 'nine-inventory-span.md', 'nine-map-bound.md', 'nine-map-transfer.md', 'nine-sweep-map.md', 'nine-sweep-balance.md', 'nine-wall-range.md', 'nine-pose-holdout.md', 'nine-stock-trade.md', 'nine-raised-balance.md', 'nine-hand-review.md', 'nine-location-link.md', 'nine-elevation.md', 'nine-follow.md', 'nine-space-audit.md', 'nine-space-scale.md', 'nine-packspace.md', 'nine-frame-store.md', 'nine-placebalance.md', 'nine-place.md', 'nine-reserve.md', 'nine-reserve-moment.md', 'nine-volume.md', 'nine-profile-link.md', 'nine-mid.md', 'nine-lateral.md', 'nine-stock.md', 'nine-line-cost.md', 'nine-chest-turn.md', 'nine-return-matrix.md', 'nine-tall-flat.md', 'nine-turn-arm.md', 'nine-turn-view.md', 'nine-turn-joint.md', 'nine-turn-pair.md', 'nine-thermal.md', 'nine-tall.md', 'nine-low-speed.md', 'nine-hip-joint.md', 'nine-hip-cell.md', 'nine-sample.md', 'nine-delay.md', 'nine-duty.md', 'nine-package.md', 'nine-fit-misses.md', 'nine-reuse-evidence.md', 'nine-contact.md', 'nine-donning.md', 'nine-loss-cross.md', 'nine-cost-room.md', 'nine-drive-gap.md', 'nine-row-motion.md', 'nine-row-choice.md', 'nine-bands-together.md', 'nine-system-gaps.md', 'nine-remaining.md', 'nine-chest-dip.md', 'nine-depth-stance.md', 'nine-heel-evidence.md', 'nine-depth-lower.md', 'nine-depth-fit.md', 'nine-depth.md', 'nine-scope.md', 'nine-near.md', 'nine-return-review.md', 'nine-reverse.md', 'nine-dwell.md', 'nine-heel.md', 'nine-weighted.md', 'nine-foot.md', 'nine-stance.md', 'nine-stance-review.md', 'nine-load.md', 'nine-pack.md', 'nine-power.md', 'nine-weights.md', 'nine-ledger.md', 'nine-expand.md', 'nine-warning.md', 'nine-observe.md', 'nine-revised.md', 'nine-both.md', 'nine-levels.md', 'nine-radii.md', 'nine-spans.md', 'nine-bends.md', 'nine-grip.md', 'nine-elbow.md', 'nine-bias.md', 'nine-recovery.md', 'nine-floor.md', 'nine-trip.md', 'nine-rise.md', 'nine-hold.md', 'nine-branch.md', 'nine-ends.md', 'nine-spacing.md', 'nine-detour.md', 'nine-pull.md', 'nine-divide.md', 'nine-pair.md', 'small-stop.md', 'small-brake.md', 'nine-pelvis.md', 'nine-stagger.md', 'nine-column.md', 'nine-replay.md', 'nine-groups.md', 'nine-balance.md', 'nine-regression.md', 'nine-recheck.md', 'nine-shift.md', 'nine-second.md', 'nine-clip.md', 'nine-motion.md', 'nine-boxes.md', 'box-audit.md', 'band-turn.md', 'chest-turn.md', 'chest-entry.md', 'panel-chest.md', 'panel-pilot.md', 'panel-range.md', 'panel-waist.md', 'panel-ends.md', 'panel-proportions.md', 'stance-scale.md', 'entry-panels.md', 'split-motion.md', 'layout-split.md', 'brake-options.md', 'harness-room.md', 'free-motion.md', 'contact-work.md', 'late-floor.md', 'floor-ramp.md', 'floor-line.md', 'floor-refine.md', 'floor-interrupt.md', 'return-clearance.md', 'lower-stop.md', 'stop-room.md', 'technic-budget.md', 'fit-budget.md', 'mass-trip.md', 'shared-pickup.md', 'limited-stop.md', 'stop-cost.md', 'joint-cost.md', 'stance-return.md', 'floor-return.md', 'continuous-climb.md', 'drive-transfer.md', 'timed-floor.md', 'foot-response.md', 'slip-path.md', 'posture-path.md', 'start-floor.md', 'ascent-panels.md', 'panel-spans.md', 'size-choice.md', 'size-spans.md', 'torso-hold.md', 'lower-ascent.md', 'line-inventory.md', 'slower-climb.md', 'frame-fit.md', 'fixed-ascent.md', 'fixed-entry.md', 'entry-distance.md', 'contact-entry.md', 'midpoint.md', 'shared-depth.md', 'soft-contact.md', 'start-shift.md', 'charge-replay.md', 'return-energy.md', 'drive-window.md', 'floor-response.md', 'sole-return.md', 'light-gear.md', 'geared-screen.md', 'basket-limits.md', 'single-motor.md', 'equal-motion.md', 'descent-loss.md', 'return-trip.md', 'waist-datum.md', 'guided-fit.md', 'contact-fit.md', 'wide-contact.md', 'light-pulse-response.md', 'twist-response.md', 'high-response.md', 'end-routes.md', 'high-start.md', 'high-paths.md', 'pull-locations.md', 'pull-occupancy.md', 'fixed-bends.md', 'arm-gaps.md', 'bent-support.md', 'endpoint-review.md', 'rear-start.md', 'waist-route.md', 'shoulder-travel.md', 'reach-paths.md', 'torso-routes.md', 'line-clearance.md', 'raised-response.md', 'pulse-response.md', 'common-command.md', 'roll-timing.md', 'roll-response.md', 'central-pull.md', 'turn-travel.md', 'drive-prices.md', 'system-screen.md', 'slide-ranges.md', 'shift-study.md', 'light-balance.md', 'drive-comparison.md', 'reference-weight.md', 'loaded-study.md', 'packed-study.md', 'adjust-study.md', 'side-study.md', 'rear-study.md', 'front-share.md', 'cargo.md', 'approach-range.md', 'approach-study.md', 'traction-motion.md', 'traction-support.md', 'traction-ledger.md', 'weight-study.md', 'pair-clearance.md', 'flank.md', 'lateral.md', 'divided.md', 'posture.md', 'spatial-start.md', 'segment-results.md', 'pack-tilt.md', 'pack-rise.md', 'pack-frames.md', 'pack-offset.md', 'block-volume.md', 'belt-front.md', 'chest-rim.md', 'panel-opposition.md', 'panel-share.md', 'path-clips.md', 'path-menu.md', 'step-replay.md', 'turn-check.md', 'hip-origin.md', 'head-motion.md', 'choice-motion.md', 'shoulder-front.md', 'panel-exception.md', 'current-survey.md', 'belt-curve.md', 'shoulder-map.md', 'waist-width.md', 'waist-rims.md', 'band-joins.md', 'torso-markers.md', 'panel-motion.md', 'band-settings.md', 'rig-profiles.md', 'rig-poses.md', 'rig-adjust.md', 'rig-comparison.md', 'rig-replay.md', 'rig-population.md',
           'rig-bands.md', 'rig-failures.md', 'rig-arms.md', 'rig-coverage.md',
           'thigh-shape.md', 'combined.md', 'chest-edges.md', 'arm-sections.md', 'leg-conflicts.md', 'leg-drop.md', 'leg-gap.md', 'hand-coverage.md', 'hand-replay.md', 'waist-axis.md', 'waist-tilt.md', 'waist-joint.md',
           'fixed-motion.md', 'fixed-between.md', 'fixed-survey.md', 'carried-middle.md', 'carried-reverse.md', 'carried-split.md', 'carried-peak.md', 'carried-space.md',
           'carried-mass.md', 'carried-motion.md', 'carried-balance.md',
           'harness-research.md', 'harness-measurements.md', 'harness-chart.md', 'harness-motion-sources.md',
           'harness-design-sources.md', 'harness-shoulders.md',
           'body-regions.md', 'body-registration.md', 'body-lateral.md', 'body-start.md', 'body-balance.md', 'body-sections.md', 'body-motion.md', 'body-crossings.md', 'body-sizes.md', 'system-scope.md', 'full-body-evidence.md', 'full-body-catalogue.md', 'harness-height.md',
           'fit-perimeter.md', 'fit-flare.md', 'fit-profile.md', 'fit-sweep.md', 'fit-shell.md', 'fit-forms.md', 'waist-shape.md',
           'phase-boundary.md', 'span-refine.md', 'articulated-overlay.md', 'arm-reach.md', 'arm-width.md',
           'motion-replay.md', 'tilt-replay.md', 'contact-passive.md', 'contact-refine.md',
           'span-disturbance.md', 'span-bounds.md', 'span-proxy.md', 'span-offset.md', 'frame-audit.md',
           'site-boundary.md', 'span-sensitivity.md', 'span-motion.md', 'span-replay.md',
           'contact-inverse.md', 'contact-rows.md', 'contact-start.md', 'contact-span.md', 'climb-scope.md',
           'adjustment-trial.md', 'adjustment-shortcuts.md', 'box-clearance.md',
           'contact-face.md', 'relative-clearance.md', 'contact-relative.md', 'contact-rotation.md', 'contact-lateral.md', 'mass-bridge.md',
           'contact-clearance.md', 'body-envelope.md', 'mass-evidence.md',
           'contact-centre.md', 'contact-mass.md', 'adjustment.md', 'contact-convergence.md', 'fit-coverage.md', 'cost-options.md', 'fit-study.md', 'evidence-review.md', 'cost-review.md', 'operating-model.md',
           'contact-first-decision-2026-10-23.md', 'stage-09a.md']
STATIC = {'/': 'index.html', '/app.js': 'app.js', '/guided-view.js': 'guided-view.js', '/style.css': 'style.css',
          '/belt-curve.js': 'belt-curve.js', '/chest-rim.js': 'chest-rim.js',
          '/divided-view.js': 'divided-view.js', '/divided-boxes.js': 'divided-boxes.js',
          '/posture-view.js': 'posture-view.js', '/side-boxes.js': 'side-boxes.js',
          '/pack-view.js': 'pack-view.js', '/pack-size.js': 'pack-size.js',
          '/belt-front.js': 'belt-front.js', '/front-view.js': 'front-view.js',
          '/shoulder-front.js': 'shoulder-front.js', '/shoulder-blend.js': 'shoulder-blend.js',
          '/setting-view.js': 'setting-view.js', '/head-view.js': 'head-view.js',
          '/shoulder-shape.js': 'shoulder-shape.js', '/shoulder-view.js': 'shoulder-view.js',
          '/waist-width.js': 'waist-width.js', '/waist-anchor.js': 'waist-anchor.js',
          '/waist-rims.js': 'waist-rims.js', '/rim-view.js': 'rim-view.js',
          '/rig-joins.js': 'rig-joins.js', '/waist-ring.js': 'waist-ring.js', '/join-view.js': 'join-view.js',
          '/torso-view.js': 'torso-view.js', '/panel-spacing.js': 'panel-spacing.js', '/rig-model.js': 'rig-model.js', '/rig-panels.js': 'rig-panels.js', '/rig-bands.js': 'rig-bands.js',
          '/carried.js': 'carried.js', '/fixed.js': 'fixed.js', '/hand.js': 'hand.js', '/hand-view.js': 'hand-view.js',
          '/balance-view.js': 'balance-view.js', '/thigh-view.js': 'thigh-view.js', '/leg-choice-view.js': 'leg-choice-view.js', '/chest-view.js': 'chest-view.js', '/arm-view.js': 'arm-view.js', '/leg-audit.js': 'leg-audit.js', '/rig-view.js': 'rig-view.js', '/rig-audit.js': '../scripts/rig_audit.js',
          '/body-motion.js': 'body-motion.js',
          '/body-map.js': 'body-map.js', '/system-view.css': 'system-view.css', '/system-view.js': 'system-view.js',
          '/fit-flare.js': 'fit-flare.js',
          '/fit-view.css': 'fit-view.css', '/fit-view.js': 'fit-view.js', '/fit-model.js': 'fit-model.js',
          '/fit-glb.js': 'fit-glb.js', '/fit-render.js': 'fit-render.js', '/fit-intersections.js': 'fit-intersections.js',
          '/climb.css': 'climb.css', '/climb.js': 'climb.js', '/climb-scene.js': 'climb-scene.js',
          '/trial.html': 'trial.html', '/trial.js': 'trial.js', '/trial.css': 'trial.css',
          '/clearance.js': 'clearance.js', '/clearance.css': 'clearance.css',
          '/rig.svg': 'rig.svg', '/mark.svg': 'mark.svg',
          '/adjustment-sheet.svg': 'adjustment-sheet.svg', '/adjustment.js': 'adjustment.js'}
MIME = {'.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css',
        '.svg': 'image/svg+xml', '.md': 'text/plain'}
LOCK = threading.Lock()


def snapshot():
    raw = (DATA / 'board.json').read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def update(payload):
    """Called while holding LOCK. Reject stale edits, including manual file changes."""
    board, revision = snapshot()
    if payload.get('revision') != revision:
        raise RuntimeError('The board changed. Refresh before saving again.')
    item = payload['task']
    if not isinstance(item, dict):
        raise ValueError()
    task = {}
    for key, limit in [('title', 100), ('finding', 1200), ('next', 800), ('ask', 500)]:
        value = item[key]
        if not isinstance(value, str) or len(value) > limit:
            raise ValueError()
        task[key] = value.strip()
    if not task['title'] or not task['next']:
        raise ValueError('Enter a task and a next step.')
    if item['state'] not in STATES or item['source'] not in ['', *SOURCES]:
        raise ValueError()
    if type(item['owner']) is not int or not 0 <= item['owner'] < len(board['roles']):
        raise ValueError()
    if item['state'] == 'Done' and not task['finding']:
        raise ValueError('Record the result before closing a task.')
    if item['state'] in ('Done', 'Parked') and task['ask']:
        raise ValueError('Clear the decision request before closing or parking this task.')
    task.update({key: item[key] for key in ['owner', 'state', 'source']})
    items = board['tasks']
    old = None
    if item.get('id') is None:
        task['id'] = max((t['id'] for t in items), default=0) + 1
        items.append(task)
        change = 'Added'
    else:
        if type(item['id']) is not int:
            raise ValueError()
        old = next((t for t in items if t['id'] == item['id']), None)
        if not old:
            raise ValueError()
        task['id'] = old['id']
        if old == task:
            return
        items[items.index(old)] = task
        change = 'Updated' if old['state'] == task['state'] else old['state'] + ' → ' + task['state']
    board['updated'] = datetime.now(timezone.utc).date().isoformat()
    event = dict(date=board['updated'], text=change + ' · ' + task['title'], id=task['id'])
    if old:
        event['before'] = old
    board['history'].insert(0, event)
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', delete=False, dir=DATA) as out:
        json.dump(board, out, ensure_ascii=False, indent=2)
        out.write('\n')
    try:
        os.replace(out.name, DATA / 'board.json')
    finally:
        Path(out.name).unlink(missing_ok=True)


def balance_comparison():
    """Draw only matched samples through the first tilt at the finer step."""
    study = json.loads((ROOT / 'work/span-disturbance-v1/verified.json').read_bytes())
    trials = {r['sign']:r for r in study['rows'] if r['kg']==120 and r['dt_s']==.00025}
    fault = next(s['sampled_s'] for s in trials[1]['transitions'] if s['state'][1]=='BODY_TILT_LIMIT')
    def series(row):
        history = row['reactions']['time_and_forces_s_N_N']
        return [[t,round(100*low/(low+high),3)] for t,low,high in history if 1.5<=t<=fault]
    positive, negative = series(trials[1]), series(trials[-1])
    finer = json.loads((ROOT / 'work/span-refine-v1/summary.json').read_bytes())
    diagnostic = json.loads((ROOT / 'work/phase-boundary-v1/summary.json').read_bytes())
    conflict, = [e for r in diagnostic['traces'] for e in r['events'] if e['sensor'][1]!=e['frame'][1]]
    return dict(positive=positive,negative=negative,tilt=fault,
                refined=dict(accepted=finer['numerical_agreement'],conflict=conflict,
                             limit=diagnostic['limit_rad'],pairs=finer['comparisons']),
                zero=next(t for t,p in positive if p==0),verified=study['verified'],
                incomplete=sum(not r['checks']['reconstruction'] for r in study['rows']))


def climb_comparison():
    """Compare like timesteps. Exclude the numerically rejected coarse 120 kg result."""
    single = json.loads((ROOT / 'work/contact-passive-v1/summary.json').read_bytes())
    double = json.loads((ROOT / 'work/span-motion-v1/summary.json').read_bytes())
    rows = []
    for kg, dt in [(60, .00025), (90, .0005), (120, .00025)]:
        def match(cases):
            case, = [r for r in cases if r['kg'] == kg and r['dt_s'] == dt]
            return case
        moving, fixed, pair = map(match, [single['active'], single['fixed'], double['rows']])
        fault = next((s for s in fixed['transitions'] if s['state'][1] == 'BODY_TILT_LIMIT'), None)
        rows.append(dict(kg=kg, step_ms=dt*1000,
                         moving_ok=moving['decision']['reduced_pad_case_passed'],
                         fixed_tilt_s=fault['sampled_s'] if fault else None,
                         pair_ok=all(pair['checks'].values()),
                         pair_rise_m=pair['summary'].get('achieved_rise_m'),
                         pair_minimum=pair['summary'].get('row_audit', {}).get('minimum_share')))
    return dict(cases=rows, retained=double['retain_for_modelling'], balance=balance_comparison(),
                masses=[int(r['kg']) for r in double['rows']
                        if r['dt_s']==.0005 and all(r['checks'].values())])


def entry_summary(rows,modes=('reference','allocated')):
    grid = {}
    for kg in (60,90,120):
        for mode in modes:
            group = sorted((r for r in rows if (r['kg'],r['mode'])==(kg,mode)),key=lambda r:r['dt'])
            if [r['dt'] for r in group]!=[.00025,.0005,.001]:
                raise ValueError('Incomplete preparation comparison')
            fine = group[0]
            grid.setdefault(str(kg),{})[mode] = dict(
                shiftMm=fine.get('shiftMm',0.),
                minShare=min((r['minShare'] for r in group if 'minShare' in r),default=None),
                continuous=all(r['continuous'] for r in group),
                lateHold=all(r['lateHold'] for r in group),
                firstMs=None if fine['firstGoodTick'] is None else fine['firstGoodTick']*.25,
                peakN=fine['peakStateRowN'],peakMs=fine['peakStateTick']*.25,
                peakMin=min(r['peakStateRowN'] for r in group),peakMax=max(r['peakStateRowN'] for r in group),
                samples=[s for s in fine['samples'] if s[0]<=500])
    return grid


def depth_grid(rows):
    """Show a hold only if both step sizes passed for that shift."""
    groups = {}
    for r in rows:
        key = (str(r['kg']),r['mode'],r.get('variant','separate'),str(r['mm']))
        groups.setdefault(key,[]).append(r)
    grid = {}
    for (kg,mode,variant,mm),pair in groups.items():
        group = grid.setdefault(kg,{}).setdefault(mode,{}).setdefault(variant,{})
        reasons = {'passed' if r['passed'] else (r['firstState'] or {}).get('reason','check') for r in pair}
        ok = sorted(r['dt'] for r in pair)==[.0005,.001] and len(reasons)==1
        group[mm] = dict(status=reasons.pop() if ok else 'check',share=min(r['minShare'] for r in pair))
    return grid


class Desk(BaseHTTPRequestHandler):
    def reply(self, code, data, mime='application/json'):
        if not isinstance(data, bytes):
            data = json.dumps(data).encode()
        self.send_response(code)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        csp = "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        if self.path == '/adjustment-sheet.svg':
            csp += "; style-src 'unsafe-inline'"  # Fixed SVG contains A4 print rules.
        self.send_header('Content-Security-Policy', csp)
        self.end_headers()
        self.wfile.write(data)

    @property
    def host(self):
        return '127.0.0.1:' + str(self.server.server_port)

    def do_GET(self):
        if self.headers.get('Host') != self.host:
            return self.reply(403, {})
        route = urlsplit(self.path).path
        try:
            if route.startswith('/cad/') and route[5:] in CAD_FILES:
                name = route[5:]
                return self.reply(200, (ROOT / 'cad' / name).read_bytes(), CAD_FILES[name])
            if route == '/api/position-view':
                return self.reply(200, (DATA / 'nine-position-view.json').read_bytes())
            if route == '/api/trim-view':
                return self.reply(200, (DATA / 'nine-trim-view.json').read_bytes())
            if route == '/api/region-view':
                return self.reply(200, (DATA / 'nine-region-view.json').read_bytes())
            if route == '/api/adjust-hit':
                return self.reply(200, (DATA / 'nine-adjust-hit.json').read_bytes())
            if route == '/api/adjust-view':
                return self.reply(200, (DATA / 'nine-adjust-view.json').read_bytes())
            if route == '/api/band-view':
                return self.reply(200, (DATA / 'nine-band-view.json').read_bytes())
            if route == '/api/lower-view':
                return self.reply(200, (DATA / 'nine-lower-view.json').read_bytes())
            if route == '/api/box-view':
                return self.reply(200, (DATA / 'nine-box-view.json').read_bytes())
            if route == '/api/high-view':
                return self.reply(200, (DATA / 'nine-high-view.json').read_bytes())
            if route == '/api/reserve-view':
                return self.reply(200, (DATA / 'nine-reserve-view.json').read_bytes())
            if route == '/api/named-views':
                return self.reply(200, (DATA / 'nine-named-views.json').read_bytes())
            if route == '/api/turn-view':
                return self.reply(200, (DATA / 'nine-turn-view.json').read_bytes())
            if route == '/api/motion':
                return self.reply(200, (DATA / 'motion-replay.json').read_bytes())
            if route == '/api/span':
                return self.reply(200, (DATA / 'span-replay.json').read_bytes())
            if route == '/api/tilt':
                return self.reply(200, (DATA / 'tilt-replay.json').read_bytes())
            if route == '/api/labels':
                grids = json.loads((DATA / 'adjustment.json').read_bytes())['comparisons']
                grid = next(g for g in grids if g['levels'] == 9)
                return self.reply(200, {k: grid[k] for k in ('presets', 'linked_path')})
            if route == '/api/board':
                board, revision = snapshot()
                tables = {k: json.loads((DATA / (k + '.json')).read_bytes()) for k in TABLES}
                for report in ('waist-width', 'waist-anchor', 'width-check', 'anchor-fine', 'shoulder-shape', 'belt-curve'):
                    tables[report] = {'sampled': tables[report]['sampled']}
                tables['belt-between'] = {'between': tables['belt-between']['between']}
                tables['current-survey'] = {n: tables['current-survey'][n] for n in ('28', '56')}
                tables['shoulder-front'] = tables['shoulder-front']['sampled']['28']
                tables['front-survey'] = tables['front-survey']['28']['either']
                tables['choice-motion'] = tables['choice-motion']['sampled']['28']
                tables['head-control'] = tables['head-control']['switched']['28']
                tracks = tables['head-holdout']
                tables['head-holdout'] = {'all': tracks['complete'],
                                          **{k: v['complete'] for k, v in tracks['clips'].items()}}
                recorded = tables.pop('path-clips')
                blends = tables.pop('path-blend')
                tables['path-clips'] = {}
                for key in ('shorter', 'longer', 'combined'):
                    row = recorded[key]
                    small = [key] if key != 'combined' else ['shorter', 'longer']
                    tables['path-clips'][key] = dict(n=row['library']['n'], library=row['library']['bothBetter'],
                        recorded=row['paired']['gainBothClips'], loss=row['paired']['lossEitherClip'],
                        quarter=sum(blends[g]['standing']['quarter']['gainBothClips'] for g in small))
                tables['block-volume'] = {k: tables['block-volume'][k] for k in ('pairLitres', 'unionLitres', 'viewerMm')}
                tables['block-fit'] = {k: tables['block-fit'][k] for k in ('turned', 'leastDepth', 'smallest')}
                align = tables['pack-height']['grids']['28']
                tables['pack-height'] = {p: {k: {s: v[s]['any'] for s in ('centre','bottom')}
                                            for k,v in align[p]['pivot'].items()}
                                         for p in ('recorded','left-bent')}
                motion = tables['traction-motion']
                peaks = tables.pop('traction-peak')
                cargo = tables['cargo-results']
                designs = tables.pop('cargo-choices')
                _, split, rear = cargo['layouts']
                tables['cargo-results'] = dict(example=cargo['example'],
                    items=[designs[key]['layouts']['split']['items'] for key in ('selection','sampled')],
                    frames=split['frames'],overlaps=[split['overlaps'],rear['overlaps']],
                    best=max(r['bestMm'] for r in rear['properties']),
                    limit=min(r['minDepthMm'] for r in cargo['limits']))
                tests = tables.pop('front-recheck')['cases']
                clear = [c for c in tests if not c['motion']['overlap'] and not c['poses']['overlap']]
                chosen = max(clear,key=lambda c:c['gap'])
                tables['front-recheck'] = dict(example=cargo['example'],
                    items=[tables['cargo-results']['items'][0],chosen['items']],
                    clear=len(clear),tried=len(tests),gap=chosen['gap'],frames=chosen['motion']['drawings'],
                    best=max(v['bestMm'] for v in chosen['properties']),
                    limit=min(v['minDepthMm'] for v in cargo['limits'] if v['kg']==60 and v['profile']=='short'))
                tables['side-results'] = [{k:r[k] for k in ('placedKg','marginMm','shortfallMm')}
                                          for r in tables['side-results']['rows']]
                layouts = tables.pop('adjust-layout')
                close, separate = layouts['settings'][:2]
                short = [r for r in tables['adjust-results']['rows']
                         if r['name']=='close' and r['kg']==60 and r['placement']=='front']
                tables['adjust-results'] = dict(example=layouts['example'],items=[close['items'],separate['items']],
                    offsets=separate['offsets'],frames=close['checks'][1]['motion']['drawings'],
                    overlaps=[r['checks'][1]['motion']['overlap'] for r in [close,separate]],
                    shares=[r['hip']['witness']['minimumShare'] for r in short])
                imports = tables['loaded-start']['checks']
                ordinary = tables.pop('loaded-settle')['rows']
                settled = tables.pop('loaded-fixed')['checks']
                tables['loaded-start'] = dict(
                    matched=sum(r['matched'] for r in imports),
                    rows=[dict(kg=x['placedKg'],imported=x['share'],active=y['setting']['share'],
                               final=z['final']['share'],minimum=z['contacts']['minimum_share'])
                          for x,y,z in zip([r for r in imports if r['depthMm']==20],
                                           [r for r in ordinary if r['step']==.0005],
                                           [r for r in settled if r['step']==.0005],strict=True)
                          if x['placedKg']==y['properties']['placedKg']==z['placedKg']])
                packed = tables.pop('packed-layout')['cases'][1]
                selected = [r for r in tables['packed-results']['rows'] if r['name']=='refined' and r['location']=='front']
                tables['packed-results'] = dict(example=dict(layouts['example'],profile='short'),
                    items=[close['items'],packed['items']],
                    frames=packed['checks'][1]['motion']['drawings']//3,
                    rows=[dict(kg=r['placedKg'],extra=r['missingKg'],samples=len(r['attempts']['hip']),
                               solutions=sum(bool(w) for w in r['attempts']['hip']),
                               best=max(w['share'] for w in r['attempts']['hip'] if w)) for r in selected])
                balance = tables['rear-start']
                tables['rear-start'] = {kg:dict(height=c['heightM'],
                    need=[v['needM'] for v in c['cases']],
                    ready=next(v['ready'] for v in balance['rows'] if v['kg']==int(kg)
                               and v['rearMm']==v['riseMm']==300 and v['settleMs']==1))
                    for kg,c in balance['limits'].items()}
                corrected = tables.pop('endpoint-clearance')['cases']
                tables['pull-occupancy'] = {kg:dict(blocked=r['blocked'],everyPath=r['everyPath'])
                    for kg,r in tables['pull-occupancy']['cases'].items()}
                tables['end-routes'] = tables['end-routes']['cases']
                tables['high-start'] = [{key:v[key] for key in ['kg','ready','settleMs']}
                                        for v in tables['high-start']['rows'] if v['riseMm']==450]
                tables['high-paths'] = tables['high-paths']['cases']
                positions = tables['pull-locations']
                tables['pull-locations'] = dict(scenes=positions['scenes'],cases={kg:[
                    {k:r[k] for k in ('rise','out','spanMm','hits','within10','within30')} for r in rows]
                    for kg,rows in positions['cases'].items()})
                bends = tables['bent-support']
                tables['bent-support'] = dict(preview=bends['preview'])
                tables['fixed-bends'] = tables['fixed-bends']['cases']
                tables['arm-gaps'] = {kg:r['matched'] for kg,r in tables['arm-gaps']['cases']['32'].items()}
                waist = tables['waist-route']
                tables['waist-route'] = dict(preview=waist['preview'],rear={kg:dict(
                    scenes=c['scenes'],hits=[r['after'] for r in c['rows']]) for kg,c in corrected.items()})
                tables['shoulder-travel'] = {kg: {k: dict(scenes=v['scenes'], shoulder=v['shoulder'])
                    for k,v in c['common'].items()} for kg,c in tables['shoulder-travel']['drawings'].items()}
                tables['reach-paths'] = {kg: dict(frames=c['common']['frames'], scenes=c['common']['scenes'],
                    shoulder=c['common']['shoulder']['both']['hits'], waist=c['common']['waist']['both']['hits'],
                    leftMm=c['wristShift']['L'][1]) for kg, c in tables['reach-paths']['cases'].items()}
                routes = tables['torso-routes']
                tables['torso-routes'] = dict(preview=routes['preview'],
                    elbows={kg: c['elbows'] for kg, c in routes['motion'].items()})
                gaps = tables['line-clearance']
                tables['line-clearance'] = dict(probes=gaps['probes'], scheduled=gaps['disjoint']['scheduled'],
                    cases={kg: {key: dict(windows=c[key]['windows'], complete=c[key]['complete'],
                                    rows=[dict(height=r['height'], windows=r['windows']) for r in c[key]['rows']])
                                for key in ('reference', 'linked')} for kg, c in gaps['disjoint']['cases'].items()})
                equal = tables['equal-motion']
                equal_cases = {}
                for row in equal['rows']:
                    if row['dt']!=.00025 or row['sign']<0:
                        continue
                    kg,sign = str(row['kg']),str(row['sign'])
                    plot = equal['plots'][kg][sign]
                    equal_cases.setdefault(kg,{})[sign] = dict(
                        gap=row['before']['peakGapMm'],oldGap=row['before']['tensionGapN'],
                        newGap=row['after']['tensionGapN'],oldTilt=row['oldTilt'],newTilt=row['result']['peakRad'],
                        **{key:[[t,v] for t,_,v in series if 1<=t<=5] for key,series in plot.items()})
                tables['equal-motion'] = dict(cases=equal_cases,price=equal['price'])
                fit = tables.pop('frame-fit')['results']['64']
                tables['frame-fit'] = {}
                for kg,loads in fit.items():
                    for mode,group in loads.items():
                        tables['frame-fit'].setdefault(kg,{})[mode] = {
                            pose:dict(gap=r['arm']['mm'],direct=r['direct'],belt=r['viaBelt'],
                                      earlier=len({h['profile'] for h in group['waist'][pose]['crossings'].get('top',[])
                                                   if h['group']==pose}))
                            for pose,r in group['joint'].items()}
                tables['lower-hold'] = entry_summary(tables['lower-hold']['rows'],('lower',))
                tables['pickup'] = {}
                for key in ('shared','smooth','pause'):
                    trials = tables.pop(key+'-pickup')['runs']
                    tables['pickup'][key] = [
                        dict(kg=r['kg'],profile=r['profile'],stop=r['stop'],packJ=r['packJ'],
                             release=next((x['s'] for x in r['events'] if x['mode']=='free'),None))
                        for r in trials]
                trips = tables.pop('shared-trip')['cases']
                def fine_trips(cases):
                    return {(r['kg'],r['profile']):r for c in cases
                            if (r:=c['trip'] or c['ascent'])['dt']==.00025}

                common = fine_trips(trips)
                by_mass = fine_trips(tables.pop('mass-trip')['cases'])

                adjusted = (tables.pop('stance-return')['runs'] + tables.pop('heavy-return')['runs']
                            + tables.pop('second-reading')['runs'])

                def return_key(r):
                    if r['method']=='hindsight':
                        return 'hindsight' if r['kg']==90 else 'hindsight120'
                    return ('second-' if r['method']=='second' else '') + str(r['kg'])

                tables['stance-return'] = {
                    return_key(r): dict(kg=r['kg'],method=r['method'],
                        stop=r['stop'],end=r['end'],pause=r['pause'],
                        airMs=1000*r['observation']['freeAfterWindowS'],wallN=r['trace'][-1]['wallN'],
                        trace=[{k:t[k] for k in ('s','riseMm','gapMm','loadN','pullN')} for t in r['trace']])
                    for r in adjusted if r['dt']==.00025}
                returns = tables.pop('landing-check')['runs']
                tables['landing-check'] = {str(r['kg']): dict(stop=r['stop'],end=r['end'],
                    trace=[{k:t[k] for k in ('s','riseMm','gapMm','loadN')} for t in r['trace']])
                    for r in returns if r['dt']==.00025}
                climb = tables.pop('continuous-climb')['runs'] + tables.pop('climb-range')['runs']
                variants = tables.pop('shape-return')['runs'] + tables.pop('shape-return-light')['runs']
                landings = {(r['kg'],r['profile'],r['method']):r for r in adjusted + variants
                            if r['dt']==.00025 and r['method'] in ('sample','second')}

                tables['pickup']['trips'] = [
                    dict(kg=kg,profile=profile,impulseNs=r['observation']['impulseNs'],
                         individualNs=landings[kg,profile,'second']['observation']['impulseNs'],
                         massNs=by_mass[kg,profile]['observation']['impulseNs'],
                         end=r['end'],stop=r['stop'],errorN=r['pause']['maxLoadErrorN'])
                    for (kg,profile),r in common.items()]

                def landing_summary(kg,profile,method):
                    r = landings[kg,profile,method]
                    complete = not r['stop'] and r['end']==24 and r['pause'] and r['pause']['count']==4001
                    return dict(stop=r['stop'],end=r['end'],
                                errorN=r['pause']['maxLoadErrorN'] if complete else None,
                                airMs=1000*r['observation']['freeAfterWindowS'],
                                wallN=r['trace'][-1]['wallN'])

                tables['shape-climb'] = [dict(kg=r['kg'],profile=r['profile'],stop=r['stop'],
                    end=r['end'],riseMm=r['trace'][-1]['riseMm'],
                    release=next((x['s'] for x in r['events'] if x['mode']=='free'),None),
                    one=landing_summary(r['kg'],r['profile'],'sample'),
                    two=landing_summary(r['kg'],r['profile'],'second'))
                    for r in climb + tables['shape-climb']['runs'] if r['dt']==.00025 and r['kg']!=90]
                tables['continuous-climb'] = {str(r['kg']): [
                    {k:t[k] for k in ('s','riseMm','gapMm','loadN')} for t in r['trace'][::4]]
                    for r in climb if r['dt']==.00025}
                motors = tables.pop('drive-transfer')['runs']
                control = tables.pop('transfer-control')['runs'][-1]
                trials = {'matched': control}
                for run in motors:
                    if run['dt'] == control['dt']:
                        trials['feedback' if run['trim'] else 'speed'] = run
                tables['drive-transfer'] = {key: dict(
                    peakMm=run.get('stats', {}).get('maxTrackMm'),
                    trace=[{k:t[k] for k in ('s','loadN','gapMm')} for t in run['trace']])
                    for key,run in trials.items()}
                timed = tables.pop('timed-floor')['cases']
                tables['timed-floor'] = {str(r['kg']): [
                    {k: t[k] for k in ('s', 'loadN', 'gapMm')} for t in r['runs'][-1]['trace']]
                    for r in timed}
                response = tables.pop('foot-response')['cases']
                tables['foot-response'] = []
                for r in response:
                    if r['profile'] != 'middle' or 'nearby' not in r:
                        continue
                    near = {v['shiftMm']: v for v in r['nearby'] if v['status'] == 'balanced'}
                    tables['foot-response'].append(dict(kg=r['kg'], mu=r['mu'],
                        loads=[near[-.1]['floorN'], r['earlier']['floorN'], near[.1]['floorN']]))
                slips = tables.pop('slip-path')['cases']
                lengths = tables.pop('entry-length')['cases']
                same = tables.pop('equal-length')['cases']
                tables['slip-path'] = []
                for a,b,c in zip(slips,lengths,same,strict=True):
                    if len({(v['kg'],v['profile'],v['mu']) for v in (a,b,c)})!=1:
                        raise ValueError('Mismatched foot comparisons')
                    tables['slip-path'].append(dict(kg=a['kg'],profile=a['profile'],mu=a['mu'],
                        first=a['fine']['firstSlip'],travel=a['fine']['netMm'],back=a['fine']['backMm'],
                        payout=b['fine']['payoutMm'],duplicate=c['fine']))
                moving = tables.pop('posture-path')['cases']
                pinned = tables.pop('fixed-foot')['cases']
                offsets = tables.pop('foot-offset')['cases']
                tables['posture-path'] = {}
                for a,b,c in zip(moving,pinned,offsets,strict=True):
                    if len({(r['kg'],r['profile']) for r in (a,b,c)})!=1:
                        raise ValueError('Different transfer cases')
                    tables['posture-path'].setdefault(str(a['kg']),{})[a['profile']] = dict(
                        travel=max(a['summary']['travelMm']),share=c['freeFirstShare'],
                        firstN=b['firstWallN'],lastN=[x['near'][-1]['horizontalN'] for x in c['offsets']])
                starts = tables.pop('start-floor')
                handoff = tables.pop('static-entry')
                tables['start-floor'] = {str(c['kg']):{
                    r['profile']:dict(gap=c['profiles'][r['profile']]['startMm'][0],
                                      relaxed=[p['bandPossible'] for p in r['points']])
                    for r in handoff['cases'] if r['kg']==c['kg']} for c in starts['cases']}
                landing_study = tables.pop('nine-contact')
                observed_landings = [r for r in tables.pop('nine-delay')['rows'] if r['policy']=='delayed']
                observed_landings.extend(tables.pop('nine-sample')['rows'])
                tables['nine-contact'] = [
                    dict(kg=r['kg'],dt=r['dt'],policy=r['policy'],free=r['summary']['freeMs'],
                         stop=r['summary']['stop']) for r in landing_study['rows'] + observed_landings]
                tables['nine-profile-link'] = tables['nine-profile-link']['profiles']
                tables['nine-mid'] = tables['nine-mid']['matrix']
                tables['nine-location-link'] = tables['nine-location-link']['results']
                tables['regionFit'] = tables.pop('nine-region-joint')['rows']['all']
                estimate = tables.pop('nine-trim-cost')
                if estimate['paidUsd']!=tables['budget']['paid'] or estimate['completeProjectUsd'] is not None:
                    raise ValueError('Recheck priced inventory')
                tables['priceComparison'] = dict(
                    base=round(estimate['otherWithPaidUsd']+estimate['priorPackUsd'],2),
                    larger=min(r['listedWithPaidUsd'] for r in estimate['rows']))
                hold = tables.pop('nine-hold-decay')
                series = []
                for kg in (60,120):
                    run, = [r for r in hold['rows'] if r['kg']==kg and r['dt']==.00025]
                    case, = [c for c in run['cases'] if c['momentKgMm']==65.8]
                    if case['stop'] or case['endS']!=12 or hold['traceColumns'][:2]!=['s','eyeShiftMm']:
                        raise ValueError('Unmatched sway record')
                    series.append(dict(kg=kg,points=[[t,round(x,4)] for t,x,*_ in case['trace']],
                                       energy=round(100*case['remainingJ']/case['disturbanceJ'])))
                tables['sway'] = series
                trimmed = tables.pop('nine-region-trim')
                ledger = tables.pop('nine-trim-stance')
                if trimmed['cellsPerSide']!=ledger['cellsPerSide']:
                    raise ValueError('Mismatched trim comparison')
                tables['trimLitres'] = trimmed['perSideL']
                tables['trimPass'] = ledger['rows'][-1]['matched']['pass60']
                fresh = tables.pop('nine-holdout-joint')
                old, new = fresh['rows']
                if (old['case'],new['case']) != ('original','trimmed') or fresh['drawings']!=128:
                    raise ValueError('Unknown comparison')
                third = tables.pop('nine-third-group')
                a,z = third['rows']
                if (third['participantOverlap'] or third['profileOverlap'] or third['drawings']!=128 or
                        (a['case'],z['case'])!=('original','trimmed') or third['gearKg']!=fresh['gearKg'] or
                        third['trimmedCells']!=trimmed['cellsPerSide'] or
                        a['joint60']+third['gained']-third['lost']!=z['joint60']):
                    raise ValueError('Check comparison groups')
                tables['thirdFit'] = dict(before=a['joint60'],after=z['joint60'],lost=third['lost'],
                                          gained=third['gained'],geometry=z['missGeometry'],
                                          storage=z['missStorage'],standing=z['missStanding'])
                tables['freshFit'] = dict(before=old['joint60'],after=new['joint60'],
                                          geometry=new['missGeometry'],storage=new['missStorage'],
                                          standing=new['missStanding'])
                tables['regionLitres'] = tables.pop('nine-region')['perSideL']
                region_motion = tables.pop('nine-region-motion')
                if region_motion['gate']['volumeAvailableL'] != 2*tables['regionLitres']:
                    raise ValueError('Different storage region')
                tables['regionReturns'] = []
                for r in region_motion['rows']:
                    trial = r['trial']
                    metrics = r['trialMetrics']
                    tables['regionReturns'].append(dict(
                        kg=r['kg'], shape=r['shape'], gearKg=r['frozen']['gearKg'], stepMs=r['dt']*1000,
                        endS=trial['summary']['endS'] if trial else None,
                        stop=trial['summary']['stop'] if trial else r['static']['stop'],
                        gaps=len(metrics['floorGaps']) if metrics else None,
                        freeMs=metrics['freeMs'] if metrics else None,
                        wallMinN=metrics['transferWallMinN'] if metrics else None,
                        beforeN=r['controlMetrics']['transferWallMinN'],
                        peakL=r['volumeNeededL']/2 if 'volumeNeededL' in r else None))
                tables['handTransfer'] = tables.pop('nine-band-transfer')['summary']['prior']
                field = tables.pop('nine-free-frames')
                tables['freeVolume'] = {k:v['mirrored']['largestL'] for k,v in field['rows'].items()}
                stock = tables.pop('nine-stock-motion')
                intermediate = tables.pop('nine-range-motion')
                if intermediate['control'] != stock['control']:
                    raise ValueError('Different 50 m controls')
                groups = [(50,stock['control']), (32,intermediate['rows']), (10,stock['rows'])]
                tables['stockMotion'] = [
                    dict(carriedM=length,gearKg=r['gearKg'],stepMs=1000*r['dt'],endS=r['summary']['endS'],
                         stop=r['summary']['stop'],freeMs=r['summary']['freeMs'],
                         minWallN=r['pause']['minWallN'] if r.get('pause') else None)
                    for length,group in groups for r in group]
                landing = tables.pop('nine-range-landing')
                tables['wallTransfer'] = []
                for run in landing['rows']:
                    control, = [r for r in intermediate['rows'] if r['dt']==run['dt']]
                    if run['rawHash']!=control['rawHash'] or run['pause']!=control['pause']:
                        raise ValueError('Unmatched landing replay')
                    step = run['dt']*1000
                    tables['wallTransfer'].append(dict(
                        stepMs=step,zeroMs=run['support'][0]['zeroWallMs'],
                        gapsMs=[[a*step-22000,b*step-22000] for a,b in run['wallGaps']]))
                grid = tables.pop('nine-sweep-map')
                transfer = tables.pop('nine-map-transfer')
                common, = [r for r in transfer['rows'] if r['shape']=='common']
                tables['chestSpace'] = {
                    'dims':grid['dims'], 'cellMm':grid['stepMm'],
                    'views':[dict(samples=n, blocked=r['blocked'], box=r['solution']['box'])
                             for n,r in [(51,grid['original']), (grid['poses'],grid['common'])]] + [
                        dict(samples=grid['poses']+transfer['totalAdditional'],
                             blocked=common['pooled']['blocked'], box=common['pooled']['box'])]}
                tables['nine-reserve'] = {r['shape']:r['byMesh']['either']['poses']
                                          for r in tables['nine-reserve']['rows']}
                turns = tables.pop('nine-turn-joint')['rows']
                tables['nine-turn-joint'] = {
                    group:{variant:sum(r['cases']['both']['allClear'] for r in turns
                                       if r['group']==group and r['variant']==variant)
                           for variant in ('baseline','right','paired')}
                    for group in ('old','all')}
                hip_joint = tables.pop('nine-hip-joint')
                tables['nine-hip-joint'] = {variant:sum(
                    r['cases']['both']['allClear'] for r in hip_joint['rows'] if r['variant']==variant)
                    for variant in ('refined','bow')}
                donning = tables.pop('nine-donning')
                tables['nine-donning'] = dict(total=2*donning['drawingsPerGroup'],
                    clear=sum(donning[group]['standing']['geometryClear'] for group in ('original','next')),
                    both=sum(donning[group]['standing']['cases']['both']['allClear']
                             for group in ('original','next')))
                row_motion = tables.pop('nine-row-motion')
                row_gaps = tables.pop('nine-row-gap')
                heavy_motion = tables.pop('nine-row-heavy-motion')
                heavy_gaps = tables.pop('nine-row-heavy-gap')
                row_distance = {r['rawHash']: r for r in row_gaps['rows'] + heavy_gaps['rows']}
                tables['nine-row-motion'] = dict(radius=row_gaps['radiusMm'], rows=[
                    dict(kg=run['kg'], case=r['case'], dt=r['dt'], rise=r['summary']['riseMm'],
                         low=r['summary']['lowPercent'], free=r['summary']['freeMs'],
                         stop=r['summary']['stop'], gap=row_distance[r['rawHash']]['lowerMm'])
                    for run in (row_motion,heavy_motion) for r in run['rows']])
                dip = tables.pop('nine-chest-dip')
                arm = tables.pop('nine-chest-arm')['all']['all']['either']
                total = dip['all']
                def counts(item):
                    return [item['before'], item['after']]
                angles = tables.pop('nine-chest-angles')
                left = tables.pop('nine-remaining')['all']
                tables['nine-remaining'] = dict(
                    apart=left['apart']['flagged']['drawings'], overlap=left['overlap']['flagged']['drawings'],
                    waist=left['all']['classes']['drawings']['waistArm'],
                    angles=[dict(chest=counts(angles[k]['chestArm']['either']),
                                 total=counts(angles[k]['combined']['either']))
                            for k in ('closer','original','wider')])
                bands = tables.pop('nine-bands-together')
                together = bands['all']['all']
                tables['nine-bands-together'] = dict(
                    drawings=dip['drawings'],
                    misses=[total['combined']['either']['drawings']['after'],
                            together['vsWaist']['either']['drawings']['before'],
                            *counts(together['combined']['either']['drawings'])],
                    closer=bands['closer']['all']['combined']['either']['drawings']['after'])
                choice = tables.pop('nine-row-choice')
                tables['nine-row-choice'] = {
                    group:{k:dict(gear=r['gear'], harness=r['harness'], chosen20=r['chosen20'],
                                  counts={p:{m:[case['failAny'],case['allClear']] for m,case in masses.items()}
                                          for p,masses in r['cases'].items()})
                           for k,r in choice[group]['combined'].items()}
                    for group in ('original','next')}
                tables['nine-chest-dip'] = dict(
                    dips=dip['dips'], samples=total['n'], drawings=dip['drawings'],
                    above=arm['aboveOnly']['scenes'], overlap=arm['atColumns']['scenes'],
                    arm=counts(total['chestArm']['either']),
                    gear=counts(total['equipment']['either']),
                    issues=counts(total['combined']['either']),
                    affected=counts(total['combined']['either']['drawings']))
                stance = tables.pop('nine-depth-stance')
                edge = tables.pop('nine-depth-edge')
                cases = {}
                for pack, masses in stance['cases'].items():
                    cases[pack] = {}
                    for mass, result in masses.items():
                        shifts = edge['cases'][pack][mass]
                        cases[pack][mass] = dict(
                            rows=[dict(mm=int(mm), gear=r['gear'], failed=r['failAny'], clear=r['allClear'],
                                       heel=r['minMm']) for mm, r in result['offsets'].items()],
                            forward=shifts['forward']['failAny'])
                tables['nine-depth-stance'] = dict(cases=cases, drawings=stance['drawings'],
                                                   gear=stance['gearKg'], shift=edge['contrastMm'])
                survey = tables.pop('nine-depth-fit')['all']
                lower = tables.pop('nine-depth-lower')['all']['all']
                options = [dict(gear=r['either'], scenes=r['combined'], builds=r['combinedDrawings'])
                           for r in (survey['fixed'], survey['adjusted'])]
                combined = lower['combined']['either']
                options.append(dict(gear=lower['equipment']['either']['lower'], scenes=combined['lower'],
                                    builds=combined['drawings']['lower']))
                tables['nine-depth-fit'] = dict(options=options, samples=survey['paired'],
                                                drawings=lower['drawings'], newPairs=lower['combined']['newOnFlagged'])
                depth = tables.pop('nine-depth')
                tables['nine-depth'] = [dict(back=r['planeMm'],heel=r['heelMm'],loaded=r['loadedHeelMm'])
                                        for r in depth['rows']]
                fields = ('mode','stop','freeMs','lowPercent','finalPercent')
                tables['nine-near'] = [dict({k:r['summary'][k] for k in fields},
                    case=r['case'], gearKg=r['gearKg'], dt=r['dt'], k=r['k'],
                    deltaMm=r['target']['deltaMm']) for r in tables['nine-near']['rows']]
                def summarize_return(row):
                    trip = row['trip']
                    finished = trip and trip['end']==24 and trip['stop'] is None
                    fraction = trip['trace'][-1]['loadN']/trip['initialLoadN'] if finished else None
                    return dict(case=row['case'], gearKg=row['gearKg'], dt=row['dt'],
                                mode=row['observed'].get('mode'), footN=row['observed'].get('loadN'),
                                stop=trip['stop'] if trip else row['noEstimate'],
                                finalPercent=100*fraction if finished else None)
                tables['nine-reverse'] = [summarize_return(r) for r in tables['nine-reverse']['rows']
                                          if r['method']=='pitch']
                fields = ('case','gearKg','dt','riseMm','stage','stop','freeMs','finalPercent')
                tables['nine-weighted'] = [dict({k:r[k] for k in fields},
                    footN=r['pitch'].get('observation',{}).get('loadN'),
                    mode=r['pitch'].get('observation',{}).get('mode'))
                    for r in tables['nine-weighted']['rows']]
                for study in ('nine-load', 'nine-pack'):
                    fields = ('kg','shape','pairKg','gearKg','heelMm','stop','checked','fullShare')
                    tables[study] = [{k:r[k] for k in fields} for r in tables[study]['rows']]
                power = tables.pop('nine-power')
                tables['nine-power'] = dict(ratio=power['model']['ratio'],
                    pricedRatio=power['priced']['pricedDrive']['ratio'],
                    combined=power['mass']['controllerAndCoolingKg'],
                    rows=[dict(kg=r['kg'],shape=r['shape'],seconds=r['phases'][1]['negativeS'],
                               peakW=-r['phases'][1]['minW']) for r in power['rows'] if r['dt']==.00025])
                weights = tables.pop('nine-weights')
                tables['nine-weights'] = dict(shipping=weights['shippingPairKg'],
                    excluded=list(weights['excludedShippingG']),reference=weights['scenarios']['maker'][0],
                    alternatives=weights['scenarios']['technical'])
                ledger = tables.pop('nine-ledger')
                frames = ledger['frames']
                tables['nine-ledger'] = dict(allowance=ledger['harnessAllowanceKg'],
                    unassigned=min(r['unassignedUpperKg'] for r in frames),
                    frame=max(r['frameKg'] for r in frames),
                    rows=[r for r in ledger['comparisons'] if r['brakeSource']=='catalogue'],
                    motionAh=ledger['engine'][0]['packAh'],pricedAh=ledger['pricedPackNominalAh'])
                expanded = tables.pop('nine-expand')['rows']
                def return_summary(shape,kg,motion):
                    load = motion['load']
                    return dict(shape=shape,kg=kg,stop=motion['stop'],minimum=load and load['minFraction'],
                                final=load and load['endFraction'],lateMs=load and load['gap']['lateMs'])
                tables['nine-expand'] = [return_summary(row['shape'],row['kg'],row['pitch'])
                                         for row in expanded if row['dt']==.00025]
                warning = tables.pop('nine-warning')
                def pull_summary(layout,kind):
                    row, = [x for x in warning['rows'] if (x['dt'],x['layout'],x['kind'])==(.00025,layout,kind)]
                    return dict(drops=[p['drop'] for p in row['series'] if p['ms'] in (22600,22700)],
                                stop=row['stop'],final=row['final'])
                tables['nine-warning'] = [pull_summary(*pair) for pair in [
                    ('shortOriginal','same'),('shortEarlier','exact'),('revised','same'),('tallOriginal','exact')]]
                observed = tables.pop('nine-observe')['studies']
                inferred = tables.pop('nine-infer-return')['rows']
                fine = next(x for x in inferred if x['dt']==.00025)
                tables['nine-expand'].append(return_summary('short',120,fine['results']['pitch']['motion']))
                def inferred_summary(v):
                    load = v['motion']['load']
                    return dict(error=v['errorMm'],minimum=load and load['minFraction'],
                                final=load and load['endFraction'])
                tables['nine-observe'] = dict(
                    readings=sum(len(x['readings']) for x in observed),
                    estimates={k:inferred_summary(v) for k,v in fine['results'].items()})
                revised = tables.pop('nine-revised')
                def return_summary(record):
                    motion = record['motion']
                    load = motion['load']
                    return dict(bias=record['biasMm'],stop=motion['stop'],end=motion['endS'],
                                final=load and load['endFraction'],minimum=load and load['minFraction'])
                tables['nine-revised'] = [return_summary(x) for x in revised['results'][-1]['rows']]
                both = tables.pop('nine-both')['totals']['combined']
                tables['nine-both'] = [dict(after=t['blocked'],wall=t['wall'],support=t['support'],
                                            outside=t['range'],**t['comparisons']['selective'])
                                       for t in both]
                levels = tables.pop('nine-levels')['totals']['combined']
                targets = tables.pop('nine-targets')['totals']['combined']
                def level_summary(group, target):
                    end = group['levels'][-1]
                    blocked = end['wall']+end['arm']
                    return dict(wall=end['wall'],arm=end['arm'],blocked=blocked,
                                remaining=blocked-target['clear'],same=group['sameSpan'])
                tables['nine-levels'] = [level_summary(g,t) for g,t in zip(levels,targets,strict=True)]
                radii = tables.pop('nine-radii')
                study = next(s for s in radii['studies'] if s['mesh']==64)
                tables['nine-radii'] = dict(
                    margin=min(radii['interiorMinMm']), positions=study['values'][0]['combined']['n'],
                    rows=[dict(radius=v['radiusMm'], worst=max(c['union'] for c in v['combined']['counts']))
                          for v in study['values']])
                spans = tables.pop('nine-spans')
                span_map = tables.pop('nine-split-map')['summary']
                replays = tables.pop('nine-spans-replay')['reports']
                def span_summary(report):
                    modes = ('original','turn','midpoint','both')
                    totals = [sum(report['totals'][k][mode]['includingWall'] for k in ('first','second'))
                              for mode in modes]
                    return dict(totals=totals,
                                room=min(r['geometry']['roomKg'] for r in report['results']),
                                margin=min(min(r['geometry']['interiorMm']) for r in report['results']))
                tables['nine-spans'] = dict(
                    candidates=len(spans['options']), forearms=span_map['bend']['count'],
                    before=spans['options'][0]['counts'],
                    options=[span_summary(replays[k]) for k in ('best','sameJunction')])
                bends = tables.pop('nine-bends')
                locations = tables.pop('nine-lower')['summary']['second']['both']['common']
                routes = [tables.pop(k) for k in ('nine-bend-replay','nine-bend-trade')]
                def conflicts(route):
                    return [sum(route['totals'][clip][mode]['includingWall'] for clip in ('first','second'))
                            for mode in ('original','turn','midpoint','both')]
                tables['nine-bends'] = dict(
                    samples=locations['allLayouts'], endpoints=locations['endpoints'],
                    options=len(bends['options']),
                    totals=[bends['options'][0]['combined']]+[conflicts(route) for route in routes],
                    both=[[route['totals'][k]['both']['includingWall'] for k in ('first','second')]
                          for route in routes])
                grip = tables.pop('nine-grip')['totals']
                mid = tables.pop('nine-midpoint')
                checks = [r for r in tables.pop('nine-grip-recheck')['rows'] if r['before']]
                common = tables.pop('nine-grip-overlap')['clips']['second']['shared']
                tables['nine-grip'] = dict(
                    lower=[common[m]['allLower'] for m in ('original','turn','midpoint','both')],
                    clips=[dict(shared=grip[k]['shared'],counts=[
                        grip[k]['modes'][m]['shared']['blocked'][::8]
                        for m in ('original','turn','midpoint','both')]) for k in ('first','second')],
                    old=len(checks), retained=mid['retained'],
                    clear=sum(r['both']['deg'] is not None for r in checks),
                    wall=sum(r['both']['code']<0 for r in checks))
                elbows = tables.pop('nine-elbow')['summary']
                wrists = tables.pop('nine-wrist')
                tables['nine-elbow'] = dict(
                    forced=wrists['both'], frames=len({c['index'] for c in wrists['rows'] if c['both']}),
                    layouts=[dict(branch=layout['branch'],
                                  blocked=sum(layout[k]['blocked'] for k in ('first','second')),
                                  fixed=sum(layout[k]['fixed']['clear'] for k in ('first','second')),
                                  turned=sum(layout[k]['rigid']['clear'] for k in ('first','second')))
                             for layout in elbows])
                bias_rows = tables.pop('nine-bias')['rows']
                tables['nine-bias'] = [
                    dict(kg=row['kg'], readings=[
                        dict(bias=x['biasMm'], stop=x['motion']['stop'], end=x['motion']['endS'],
                             support=x['motion']['load']['endFraction'] if x['motion']['load'] else None)
                        for x in row['motion']])
                    for row in bias_rows if row['dt']==.00025 and row['motion']]
                recovery = tables.pop('nine-recovery')['pairs']
                static = tables.pop('nine-balance-return')['rows']
                tall = next(p for p in recovery if p['variant']=='original' and p['kg']==60)['runs'][-1]
                measured = [r['measured']['load'] for p in recovery for r in p['runs']]
                tables['nine-recovery'] = dict(
                    minShort=min(r['differenceMm'] for r in static),
                    maxShort=max(r['differenceMm'] for r in static),
                    recovered=min(r['endFraction'] for r in measured),
                    low=min(r['minFraction'] for r in measured),
                    curves=[tall[k]['load']['curve'] for k in ('single','measured')],
                    initial=tall['measured']['load']['initialN'])
                landing = tables.pop('nine-floor')['pairs']
                def recovered(kind, kg):
                    pair = next(p for p in landing if p['kg']==kg and p['name']==kind)
                    return 100*pair['runs'][-1]['trip']['load']['endFraction'] if pair['complete'] else None
                tables['nine-floor'] = dict(
                    examples=[dict(kg=kg,old=recovered('old',kg),wide=recovered('original',kg))
                              for kg in (60,120)],
                    earlier=recovered('earlier',120))
                trips = tables.pop('nine-trip')['pairs']
                deepest = min(trips, key=lambda p:p['runs'][-1]['foot']['minimumMm'])
                foot = deepest['runs'][-1]['foot']
                tables['nine-trip'] = dict(
                    passed=sum(p['passed'] for p in trips), total=len(trips),
                    maxError=max(abs(r['endMm']) for p in trips for r in p['runs']),
                    shape=deepest['shape'], kg=deepest['kg'], branch=deepest['branch'],
                    low=foot['minimumMm'], step=foot['stepMinimumMm'], trace=foot['inset'])
                pilots = tables.pop('nine-rise')['pairs']
                highest = max(pilots, key=lambda p:p['runs'][-1]['peakRiseM'])
                tables['nine-rise'] = dict(
                    passed=sum(p['passed'] for p in pilots), total=len(pilots),
                    shape=highest['shape'], kg=highest['kg'], branch=highest['branch'],
                    peak=round(1000*highest['runs'][-1]['peakRiseM']),
                    final=round(1000*highest['runs'][-1]['riseM']),
                    trace=highest['trace'])
                hold = tables.pop('nine-hold')
                tables['nine-hold'] = dict(
                    seconds=hold['seconds'], runs=len(hold['rows']),
                    passed=sum(r['passed'] for r in hold['rows']),
                    layouts=len({r['branch'] for r in hold['rows']}),
                    cases=len({(r['shape'],r['kg']) for r in hold['rows']}))
                branch = tables.pop('nine-branch')
                tables['nine-branch'] = dict(
                    count=len(branch['summary']),
                    clips=[[sum(g['common'][j]['any'] for r in branch['rows']
                                for g in r['groups'] if g['label'] in names) for j in (0,-1)]
                           for names in [('firstA','firstSingle'),('second',)]])
                ends = tables.pop('nine-ends')
                via = tables.pop('nine-via')
                persist = tables.pop('nine-persist')
                tall = next(v for v in via['rows'] if v['shape']=='tall' and v['mesh']==64)
                groups = {v['label']:v['common'] for v in tall['groups']}
                tables['nine-ends'] = dict(
                    occupied=next(v for v in ends['rows'] if v['mesh']==64 and v['shape']=='tall')['stats'][0]['eye'],
                    width=via['candidates'][via['selected']]['widthMm'],
                    clips=[[sum(groups[k][j]['any'] for k in names) for j in (0,1)]
                           for names in [('second',),('firstA','firstSingle')]],
                    affected=sum(v['groups'][0]['high']>0 for v in persist['rows']))
                spacing = tables.pop('nine-spacing')
                reach = tables.pop('nine-reach')
                tall = next(v for v in reach['rows'] if v['shape']=='tall' and v['mesh']==64)
                clip = next(v for v in tall['result'] if v['label']=='second')
                tables['nine-spacing'] = dict(
                    baseline=spacing['summary']['10']['clear'], common=clip['common'],
                    lines=[v['lineAway'] for v in clip['stats']], lower=clip['stats'][1]['lowAway'],
                    eligible=[clip['size']-v['wall'] for v in clip['stats']])
                close = tables.pop('nine-close')
                detour = tables.pop('nine-detour')
                tables['nine-detour'] = dict(
                    preview=next(r['preview'] for r in detour['rows'] if r['preview']),
                    room=detour['rows'][0]['fixed']['roomKg'], gap=close['results'][-1]['gapMm'],
                    clear=detour['summary']['centred']['clear'], rear=detour['summary']['rear']['clear'])
                pull = tables.pop('nine-pull')
                brace = tables.pop('nine-brace')['rows']
                tables['nine-pull'] = {key:dict(
                    paths=vals['centred']['paths'], rear=vals['rear']['paths'],
                    margin=vals['centred']['minHeelMm'],
                    clear=sum(not r['end'] for r in brace if r['layout']==key and r['other']=='centred'))
                    for key,vals in pull['summary'].items()}
                divide = tables.pop('nine-divide')
                tables['nine-divide'] = dict(
                    upper=max(r['fixed']['upper'] for r in divide['channels']),
                    mirrored=max(r['uprightBoth']['upper'] for r in divide['channels']),
                    counts=[t['summary']['rear']['count'] for t in divide['trials']],
                    excluded=divide['fixedExcluded'] and divide['bothExcluded'])
                pair = tables.pop('nine-pair')
                tables['nine-pair'] = dict(moments=pair['moments'],hit=pair['anyHit'],
                    mirrored=pair['worstReflectedBoundMm'],trial=pair['channels'][0]['trial'],
                    hits=[any(v['reflectedHits'][i] for v in pair['channels']) for i in (0,1)])
                stops = tables.pop('small-stop')['rows']
                tables['small-stop'] = [{k:v[k] for k in ('limitNm','dropSeriesMm','over150S','completed')}
                                        for v in stops]
                small = tables.pop('small-brake')['rows']
                tables['small-brake'] = [
                    dict(nm=v['nm'], pair=v['pairUsd'], total=v['costs']['regular']['withPaidUsd'],
                         kg=v['weights']['catalogue']['partialKg']) for v in small[:3]]
                lower = tables.pop('nine-pelvis')['summary']
                thigh = tables.pop('nine-thigh')['channels']
                tables['nine-pelvis'] = dict(
                    counts=[lower[k]['count'] for k in ('centred','rear','forward')],
                    moments=sum(thigh[0][k] for k in ('paired','firstSingle','secondSingle')),
                    ruledOut=all(not v['openBands'] for r in thigh for v in r['findings'].values()))
                stagger = tables.pop('nine-stagger')
                tables['nine-stagger'] = dict(
                    moments=sum(stagger['counts'].values())-stagger['counts']['reference'],
                    checks=sum(len(r['checks']) for r in stagger['channels']),
                    excluded=stagger['excluded'])
                columns = tables.pop('nine-column')['summary']
                tables['nine-column'] = {k: v['oldHits'] for k,v in columns.items()}
                height = tables.pop('nine-height')
                tables['nine-height'] = {k: height[k] for k in ('boundMm','requiredMm')}
                tables['nine-core'] = sum(r['brakeCore'] for r in tables.pop('nine-core')['groups'].values())
                groups = tables.pop('nine-replay')['groups']
                def clip_counts(keys):
                    rows = [groups[k] for k in keys]
                    return dict(drawings=sum(r['drawings'] for r in rows),
                                split=sum(r['split']['any']['drawings'] for r in rows),
                                extra=sum(r['extra']['any']['drawings'] for r in rows),
                                every=sum(r['split']['every'] for r in rows),
                                brakes=sum(r['split']['onlyBrakes']+r['split']['both'] for r in rows),
                                battery=sum(r['split']['onlyPower']+r['split']['both'] for r in rows),
                                added=sum(r['added'] for r in rows),cleared=sum(r['cleared'] for r in rows))
                tables['nine-replay'] = [clip_counts(['firstPaired','firstSingle']),clip_counts(['secondSingle'])]
                tables['nine-front'] = dict(total=len(tables.pop('nine-groups')['rows']),
                    results=[{k:r[k] for k in ('extraMm','affected','balanced')}
                             for r in tables.pop('nine-front')['results']])
                tables['nine-balance'] = [
                    dict(kg=r['kg'],profile=r['profile'],
                         **{k:v['gapMm'] for k,v in r['layouts'].items()})
                    for r in tables.pop('nine-balance')['cases']]
                replay = tables.pop('nine-regression')
                def recording(keys):
                    groups = [replay['groups'][k] for k in keys]
                    return {field:sum(r[field] for r in groups)
                            for field in ('drawings','original','cleared','newEither')}
                tables['nine-regression'] = [recording(['firstPaired','firstSingle']),
                                             recording(['secondSingle'])]
                shifts = tables.pop('nine-shift')['layouts']
                def counts(mode):
                    return [dict(key=k,recorded=r['recorded']['any'],reference=r['reference']['any'])
                            for k,r in shifts[mode].items()]
                tables['nine-shift'] = counts('flat')
                if tables['nine-shift'] != counts('stack'):
                    raise ValueError('Show placement counts for each layout separately')
                second = tables.pop('nine-second')
                tables['nine-second'] = {
                    mode: dict(**second['agreement'][mode]['consistent'],
                               boxes=sorted({int(pair.split(' / ')[0]) for pair in second['agreement'][mode]['pairs']}),
                               exclusive=second['agreement'][mode+'Only']['consistent']['drawings'])
                    for mode in ('flat','stack')}
                clip_report = tables.pop('nine-clip')
                clip_rows = clip_report['matched']['agreement']
                tables['nine-clip'] = {
                    mode: dict(original=clip_rows[mode]['originalBoth'],alternative=clip_rows[mode]['alternativeBoth'],
                               common=clip_rows[mode]['consistent']['drawings'],
                               pair=clip_rows[mode]['samePair']['drawings'],
                               times=clip_rows[mode]['consistent']['times'],
                               sampled=clip_rows[mode]['consistent']['sampled'],
                               unmatched=clip_report['originalOnly'][mode]['both'])
                    for mode in ('flat','stack')}
                axes = tables.pop('nine-axes')
                tables['nine-axes'] = {
                    group: {key: axes[group][key]['flat']['both'] for key in ('original','alternative')}
                    for group in ('missed','scheduled')}
                nine_motion = tables.pop('nine-motion')
                tables['nine-motion'] = {
                    group: dict(samples=nine_motion[group]['samples'],times=nine_motion[group]['times'],
                                **{k: {field: nine_motion[group][k][field] for field in ('both','either','times')}
                                   for k in ('flat','stack')})
                    for group in ('turn','missed','scheduled')}
                nine = tables.pop('nine-boxes')
                tables['nine-boxes'] = {
                    mode: dict(items=row['items'],width=row['widthMm'],height=row['heightMm'],depth=row['depthMm'],
                               fixed=row['fixed']['both'],adjusted=row['adjusted']['both'],
                               samples=row['adjusted']['56']['samples'])
                    for mode,row in nine['layouts'].items()}
                boxes = tables.pop('box-audit')
                tables['box-audit'] = {k: boxes[k] for k in ('brake','oldSlots','boxes','boxCount','boxLitres',
                                                             'oldLitres','assumedLitres','viewerLitres')}
                band_turn = tables.pop('band-turn')
                tables['band-turn'] = {
                    name: {grid: {key: band_turn[name]['apart'][grid][key] for key in ('any','byName')}
                           for grid in ('28','56')} for name in ('step','turn')}
                turns = tables.pop('chest-turn')
                tables['chest-turn'] = {
                    name: {grid: {key: turns[name]['apart'][grid][key] for key in ('n','overlap','direct')}
                           for grid in ('28','56')} for name in ('step','turn')}
                tables['chest-entry'] = tables['chest-entry']['cases']
                tables['panel-chest'] = tables['panel-chest']['cases']
                pilot = tables.pop('panel-pilot')['pilot']
                tables['panel-pilot'] = {k: pilot[k] for k in
                                         ('total','paired','pickedSeparate','comparisons')}
                transfers = tables.pop('panel-range')
                tables['panel-range'] = [
                    dict(kg=r['kg'], profile=r['profile'],
                         errors={d['id']: [d[k]['moving'] for k in ('uniform','separate')]
                                 for d in r['drawings']})
                    for r in transfers['runs'] if r['dt'] == .00025]
                waist = tables.pop('panel-waist')
                fine, = [i for i, c in enumerate(waist['cases'])
                         if c['layout'] == 'prior' and c['dt'] == .00025]
                tables['panel-waist'] = {
                    r['id']: {k: {phase: r[k]['runs'][fine][phase] for phase in ('before','after')}
                              for k in ('uniform','separate')} for r in waist['drawings']}
                ends = tables['panel-ends']
                for drawing in ends['drawings']:
                    for kind in ('uniform', 'separate'):
                        drawing[kind].pop('panels')
                proportions = tables.pop('panel-proportions')
                tables['panel-proportions'] = {r['layout']: r for r in proportions['cases'] if r['dt'] == .00025}
                scales = tables.pop('stance-scale')
                tables['stance-scale'] = {r['layout']: r for r in scales['cases'] if r['dt'] == .00025}
                entry = tables.pop('entry-panels')
                tables['entry-panels'] = [r for r in entry['cases'] if r['dt'] == .00025]
                movement = tables.pop('ascent-panels')
                fixed = tables.pop('fixed-targets')
                menu = tables.pop('setting-motion')
                tables['ascent-panels'] = dict(
                    control=movement['control'],cases=movement['cases'],
                    sizes=[menu['summary'][k]['motion']['p95'] for k in ('one','two','twoReverse','three')],
                    pairCount=fixed['edge']['limiting']['pair']['right-step to left-bent'])
                panels = tables.pop('panel-spans')['summaries']
                options = tables.pop('panel-split')['complete']
                bands = tables.pop('panel-bands')['complete']
                if options['best']!='torso' or bands['best']!='torso':
                    raise ValueError('Review panel choice')
                tables['panel-split'] = [
                    dict(name='One group',retained=[1.]*4),
                    dict(name='Two by back length',retained=options['retained']),
                    dict(name='Three by back length',retained=bands['retained']),
                    *[dict(name=name,retained=[v/base for v,base in zip(r['worst'],panels[0]['worst'],strict=True)])
                      for name,r in zip(('Two by thigh and back','Three by thigh and back'),panels[1:],strict=True)]]
                tables['size-choice'] = dict(prices=tables['size-choice']['prices'])
                spans = tables['size-spans']
                tables['size-spans'] = {k:spans[k] for k in ('n','rangesMm','sensitivity')}
                torso = tables['torso-hold']['rows']
                tables['torso-hold'] = {}
                for kg in (60,120):
                    def by_distance(level):
                        if level=='middle':
                            return tables['lower-hold'][str(kg)]['lower']
                        rows = [v for v in torso if v['kg']==kg and v['level']==level]
                        if sorted(r['dt'] for r in rows)!=[.00025,.0005,.001]:
                            raise ValueError('Missing distance case')
                        return dict(continuous=all(v['continuous'] for v in rows),minShare=min(v['minShare'] for v in rows))
                    tables['torso-hold'][str(kg)] = [by_distance(v) for v in ('shorter','middle','longer')]
                for key in ('fixed-ascent','slower-climb','lower-ascent'):
                    ascent = tables[key]['pairs']
                    tables[key] = {}
                    for pair in ascent:
                        fine = min(pair['runs'],key=lambda r:r['dt'])
                        tables[key].setdefault(str(pair['kg']),{})[pair['mode']] = dict(
                            passed=pair['passed'],trace=pair['trace'],peak=1000*fine['peakRiseM'],
                            settleS=pair['timing']['settleS'],peakS=pair['timing']['sampledPeakS'],
                            final=1000*fine['riseM'],end=fine['endS'],
                            share=min(r['contact']['minShare'] for r in pair['runs']),
                            maxPeak=max(1000*r['peakRiseM'] for r in pair['runs']))
                tables['fixed-entry'] = {v:entry_summary([r for r in tables['fixed-entry']['rows']
                                                           if r['variant']==v]) for v in ('frame','both')}
                tables['entry-distance'] = entry_summary(tables['entry-distance']['rows'])
                tables['contact-entry'] = entry_summary(tables['contact-entry']['rows'])
                tables['midpoint'] = depth_grid(tables['midpoint']['rows'])
                tables['soft-contact'] = depth_grid(tables['soft-contact']['rows'])
                tables['shared-depth'] = depth_grid(tables['shared-depth']['rows'])
                shifts = tables['start-shift']['rows']
                tables['start-shift'] = {}
                for row in shifts:
                    group = tables['start-shift'].setdefault(str(row['kg']),{}).setdefault(row['mode'],{})
                    mm = format(row['mm'],'g')
                    status = 'passed' if row['passed'] else (row['firstState'] or {}).get('reason','check')
                    if mm in group and group[mm]!=status:
                        status = 'check'
                    group[mm] = status
                charge = tables['charge-replay']['rows']
                tables['charge-replay'] = {
                    str(kg):{r['mode']:[dict(percent=round(t['start']*100,1),
                        time=t['first']['timeS'] if t['first'] else None,
                        phase=t['first']['phase'] if t['first'] else None,
                        missing=t['bound']['minimumMissingJ']) for t in r['trials']]
                        for r in charge if r['kg']==kg and r['dt']==.00025 and r['sourceNumerical']}
                    for kg in (60,120)}
                energy = tables['return-energy']['rows']
                tables['return-energy'] = {}
                for kg in (60,120):
                    normal, = [r for r in energy if r['kg']==kg and r['dt']==.00025 and r['mode']=='control']
                    loss, = [r for r in energy if r['kg']==kg and r['dt']==.00025 and r['mode']=='loss']
                    down = normal['periods']['descent']
                    interrupted = loss['periods']['interrupted']
                    tables['return-energy'][str(kg)] = dict(draw=down['drawJ'],charge=down['chargeJ'],
                        net=down['netBatteryJ'],line=-down['netLineJ'],copper=down['copperJ'],
                        stages=[normal['descentParts'][key]['netBatteryJ']
                                for key in ['release','lowering','settling']]+[normal['periods']['hold']['netBatteryJ']],
                        brake=interrupted['brakeJ'],normalBrake=normal['matchedAfter']['brakeJ'],
                        idle=interrupted['controllerJ'],lossNet=interrupted['netBatteryJ'])
                floor = tables['floor-response']['rows']
                tables['floor-response'] = {
                    str(kg):dict(
                        times=sorted({r['faultS'] for r in floor if r['kg']==kg and r['faultS'] is not None}),
                        stepHolds=sum(r['held'] for r in floor if r['kg']==kg and r['pose']=='left-step'),
                        stops=sum(r['fault']=='UNDECLARED_GROUND_CONTACT' for r in floor if r['kg']==kg))
                    for kg in (60,120)}
                tables['sole-return'] = {
                    str(r['kg']):{key:dict(ground=p['joint']['lowestGroundMm'],
                        start=p['joint']['startMm'],cross=p['joint']['crossS'],outlines=p['outlines'],
                        minimum={pose:p['poses'][pose]['minimumMm'] for pose in p['outlines']},
                        time=p['joint']['lowestS']) for key,p in r['profiles'].items()}
                    for r in tables['sole-return']['rows'] if r['dt']==.00025}
                bounds = tables['drive-window']['all']
                tables['drive-window'] = dict(peakW=bounds['peakW'],reverseW=bounds['payoutW'],
                    options=[r for r in bounds['examples'] if r['efficiency']==.85])
                gear = tables['light-gear']
                load_summary = {}
                for kg in (60,120):
                    load_summary[str(kg)] = []
                    for name,period in [('proportional','before'),('proportional','after'),('allocated','after')]:
                        rows = [r for r in gear[name]['rows'] if r['kg']==kg]
                        values = [v[period] for r in rows for v in r['loads'].values() if v[period] is not None]
                        fractions = [v['above20Fraction'] for v in values]
                        complete = len(values)==12 and (period=='before' or all(
                            p['passed'] and p['continuous'] for p in gear[name]['pairs'] if p['kg']==kg))
                        load_summary[str(kg)].append(dict(complete=complete,
                            peak=max((v['peakNm'] for v in values),default=None),
                            fraction=[min(fractions),max(fractions)] if fractions else []))
                tables['light-gear'] = load_summary
                tables['line-inventory'] = tables['line-inventory']['inventory']
                study = tables['geared-screen']
                tables['geared-screen'] = dict(integrated=study['integrated'],originalKg=study['originalKg'],
                    peakNm=max(r['peakNm'] for r in study['loads']['records'] if r['person']==120))
                limits = tables['basket-limits']
                tables['basket-limits'] = {k:limits[k] for k in ('stock','historicalUsd','trialKg','metres')}
                motor_report = tables['single-motor']
                motor_cases = {}
                for row in motor_report['rows']:
                    if row['dt'] == .00025 and row['sign'] >= 0:
                        motor_cases.setdefault(str(row['kg']), {})[str(row['sign'])] = {
                            side:{k:row[side][k] for k in ('batteryJ','copperJ')} for side in ('before','after')}
                tables['single-motor'] = motor_cases
                loss = tables['descent-loss']
                limited = tables['limited-stop']
                grid = limited['rows'][-1]['dt']
                def stop_summary(rows):
                    run, = [r for r in rows if r['kg']==120 and r['dt']==grid]
                    return {k:run[k] for k in ('dropMm','peakTensionN','dropAtS','finalDropMm')}
                tables['limited-stop'] = dict(original=stop_summary(loss['rows']),
                    limited=stop_summary(limited['rows']),limitNm=limited['limitNm'],
                    first=dict(original=limited['rows'][-1]['oldFirstLow']['timeS'],
                               limited=limited['rows'][-1]['firstLow']['timeS']),
                    passed=limited['pair']['passed'] if limited['pair'] else None)
                tables['descent-loss'] = {str(r['kg']):dict(
                    {k:r[k] for k in ('plot','dropMm','triggerS','startMm','minimumHeightMm','endS')},
                    verified=any(p['passed'] for p in loss['pairs'] if p['kg']==r['kg']),
                    coarseFailed=any(not p['passed'] for p in loss['pairs'] if p['kg']==r['kg']))
                    for r in loss['rows'] if r['dt']==.00025}
                tables['return-trip'] = {str(r['kg']):{k:r[k] for k in
                    ('plot','returnS','endS','returnErrorMm','minRiseMm','tension')}
                    for r in tables['return-trip']['rows'] if r['dt']==.00025}
                guided = tables['guided-fit']
                def counts(row):
                    flags = row['flags'].values()
                    return dict(direct=row['direct']['profiles'],belt=row['viaBelt']['profiles'],
                                paths=sum(bool(v & 31) for v in flags),
                                beltPaths=sum(bool(v & 61) for v in flags),
                                floor=row['each'][7]['profiles'],wall=row['each'][6]['profiles'],
                                gap=min(row['gapMm'][:5]),beltGap=min(row['gapMm'][:1]+row['gapMm'][2:]))
                def guided_cases(origin):
                    return {kg:{pose:counts(r) for pose,r in poses.items()}
                            for kg,poses in guided['results']['64'][origin].items()}
                tables['guided-fit'] = dict(preview=guided['preview'],profiles=guided_cases('joint'),
                                            earlier=guided_cases('waist'))
                fit = tables['contact-fit']
                tables['contact-fit'] = dict(motion=fit['motion'],layouts={
                    kg:dict(maxDepth=c['maxDepth']) for kg,c in fit['layouts'].items()})
                tables['wide-contact'] = dict(pairs=[
                    {k: r[k] for k in ('kg','sign','passed','continuous')} for r in tables['wide-contact']['pairs']])
                tables['light-pulse-response'] = dict(pairs=[
                    {k: r[k] for k in ('kg','sign','passed')} for r in tables['light-pulse-response']['pairs']])
                twist, = [r['hold'] for r in tables['twist-response']['rows']
                          if r['sign']==1 and r['dt']==.00025]
                tables['twist-response'] = {k:twist[k] for k in ('windows','early','late','limit','bestHoldS')}
                high = tables['high-response']
                tables['high-response'] = dict(plots=high['plots'], rows=[
                    {k: r[k] for k in ('kg','mode','sign','dt','passed','executed','tripS','peakRad')}
                    for r in high['rows']], pairs=[
                    {k: r[k] for k in ('kg','mode','sign','passed')} for r in high['pairs']])
                tables['raised-response'] = dict(plots=tables['raised-response']['plots'], rows=[
                    {k: r[k] for k in ('kg','mode','sign','dt','executed','passed','tripS')}
                    for r in tables['raised-response']['rows']])
                tables['pulse-response'] = dict(plots=tables['pulse-response']['plots'])
                tables['common-command'] = dict(rows=[
                    dict(kg=r['kg'], sign=r['sign'], dt=r['dt'], mission=r['mission'],
                         firstFaultS=r['firstFaultS'], referenceMission=r['referenceMission'],
                         referenceFaultS=r['comparison'].get('independent', {}).get('faultS'))
                    for r in tables['common-command']['rows']])
                tables['roll-timing'] = dict(rows=[
                    {k: r[k] for k in ('kg', 'sign', 'dt', 'faultS', 'firstMismatchS', 'energyPass')}
                    for r in tables['roll-timing']['rows']])
                tables['roll-response'] = dict(rows=[
                    dict(kg=r['kg'], dt=r['dt'], sign=r['sign'], firstFrameFault=r['firstFrameFault'],
                         motion=dict(tensionGapN=r['motion']['tensionGapN']))
                    for r in tables['roll-response']['rows']])
                updated = tables.pop('endpoint-effects')['turns']
                tables['central-pull'] = updated['moments']
                turns = tables['turn-travel']
                ref = turns['cases']['reference']
                tables['turn-travel'] = dict(matched=updated['matched'], n=ref['n'],
                    planned=sum(g['n'] + g['omitted'] for g in ref['groups']))
                slides = tables['slide-ranges']
                choices = {r['profile']:r['setting'] for r in slides['rows']}
                samples = {r['profile']:r for r in slides['replay'] if r['mesh']==28 and
                           r['setting']==choices[r['profile']]}
                tables['slide-ranges'] = dict(presets=slides['presets'],
                    simple=sum(bool(r['twoTrials']) for r in slides['rows']),
                    rows={r['profile']:dict(setting=r['setting'],count=samples[r['profile']]['count'],
                          frames=samples[r['profile']]['samples'],pose=samples[r['profile']]['example'],
                          first=samples[r['profile']]['first'][:2]) for r in slides['rows']})
                shift = tables['shift-study']
                tables['shift-study'] = dict(excluded=[r['profile'] for r in shift['rows'] if r['excluded']],
                                             total=len(shift['rows']),cut=abs(shift['cutMm']))
                light = tables['light-balance']
                tables['light-balance'] = dict(
                    rows=[dict(gear=r['gear'],placed=r['placedKg'],found=r['passed'],best=r['best'])
                          for r in light['rows'] if r['wearer']==60 and r['profile']=='short'],
                    settings=len(light['shiftsMm']),
                    standing={r['profile']:len({hit[0] for hit in r['standing']})
                              for r in light['geometry'] if r['mesh']==28},
                    clear=sorted({r['profile'] for r in light['geometry']} -
                                 {r['profile'] for r in light['geometry'] if r['count']}))
                rear_cases = tables.pop('rear-cases')['cases']
                study = tables['rear-results']
                matches = [(i, j, endpoint['witness']) for i, r in enumerate(study['rows'])
                           for j, endpoint in enumerate(r['endpoints']) if endpoint['witness']]
                (winner, endpoint, witness), = matches
                new = rear_cases[winner]
                tables['rear-results'] = dict(example=cargo['example'],items=[chosen['items'],new['items']],
                    share=witness['minimumShare'],trials=len(study['rows'])*2,
                    placed=new['properties'][endpoint]['placedKg'],extra=new['properties'][endpoint]['missingUpperKg'],
                    frames=new['motion']['drawings'],excluded=sum(c['shortfallMm']>0 for c in study['certificates']))
                comparison = tables['approach-results']
                tables['approach-results'] = dict(
                    equipment=comparison['equipment'],limit=comparison['limitM'],minimum=comparison['minimumShare'],
                    rows=[{k:v[k] for k in ('kg','sign','passed','peakM','share')} for v in comparison['rows']])
                approach = tables['approach-study']
                tables['approach-study'] = [
                    dict(kg=r['kg'],scale=r['scale'],peak=r['maximum'],entry=r['settle'][2],
                         motion=r['checks']['mission'],share=r['support']['minimum_share'],
                         trace=[[t,round(y,6)] for t,y,*_ in r['trace'] if t>=5])
                    for r in approach['rows'] if r['dt']==min(approach['protocol']['steps'])]
                fine = min(motion['protocol']['dt'])
                highest = {(r['kg'],r['sign'],r['lower']):r['maximum'] for r in peaks['rows']}
                tables['traction-motion'] = dict(
                    trial=motion['protocol']['equipment'], criterion=motion['protocol']['minimumShare'],
                    limit=peaks['limit'],target=peaks['rows'][0]['target'],
                    rows=[dict(kg=r['kg'],lower=r['lower'],sign=r['sign'],
                               share=r['support']['minimum_share'],peak=highest[r['kg'],r['sign'],r['lower']],
                               completed=r['checks']['mission'] and r['numerical'])
                          for r in motion['rows'] if r['dt']==fine])
                weights = tables['weight-report']
                tables['weight-report'] = dict(
                    categories=len(weights['single']), designs=len(weights['single']['motor']),
                    covered=sum(row['excluded'] for group in weights['single'].values() for row in group.values()),
                    wearer=weights['wearerKg'])
                flank = tables['flank-report']
                pair = tables['pair-clearance']
                updated = {r['group'] for r in pair['balance']}
                checks = pair['balance']+[r for r in flank['sensitivity'] if r['groups'][0] not in updated]
                tables['pair-clearance'] = dict(frames=flank['motion'],count=sum(
                    all(t['shortfallMm']>0 for t in v['limits']) for v in checks))
                wide = flank['cases']['wide']
                tables['flank-report'] = dict(frames=flank['motion'],offset=-wide['z'][1],limits=wide['limits'])
                lateral = tables['lateral-report']
                short = lateral['profiles']['short']
                group = short['checks']['expanded']
                tables['lateral-report'] = dict(
                    frames=lateral['frames']['sample']+lateral['frames']['between'],
                    front=group['frontKgMax'],mass=group['kg'],rearOffset=-group['z'][1],
                    limits=short['limits'],excluded=short['excluded'])
                split = tables['divided-report']
                key = str(split['chosen'])
                chosen, = [r['layout'] for r in tables.pop('divided-cases')['runs']
                           if r['search']['margin']==split['chosen']]
                tables['divided-report'] = dict(items=chosen['items'],example=split['example'],
                    sample=split['sample'][key]['both'],selection=split['selection'][key]['both'],
                    balanced=split['static'][key]['balanced'],gap=split['static'][key]['minGapMm'])
                side = tables['posture-side']
                tables['posture-side'] = dict(counts=side['counts'],cases=len(side['cases']),
                                              balanced=sum(r['balanced'] for r in side['cases']))
                tables['spatial-sweep'] = [dict(kg=v['kg'],origin=v['origin'],mm=-v['uniformBodyShiftMm'][2])
                                           for v in tables['spatial-sweep']['rows']]
                tables['spatial-start'] = [{k: v[k] for k in ('kg','origin','mode','dt','ready','error')}
                                          for v in tables['spatial-start']['rows']]
                tables['segment-results'] = tables['segment-results']['pairs']
                tables['segment-inventory'] = tables['segment-inventory']['scenarios']
                depth = tables['segment-depth']
                tables['segment-depth'] = dict(minimum=depth['minimumMidpointMm'],cases=depth['cases'])
                tilt = tables['pack-tilt']
                def movement(row):
                    return dict(half=row['turns']['either0.5']['any'], two=row['turns']['either2']['any'],
                                small=row['shifts']['slide1']['at11']['any'], large=row['shifts']['slide5']['at11']['any'])
                tables['pack-tilt'] = {k: movement(tilt['survey'][k]) for k in ('original','alternative')}
                tables['pack-tilt']['replay'] = movement(tilt['recorded']['28']['pivot'])
                rear = tables['pack-rear']
                tables['pack-rear'] = dict(firstMm=rear['firstMm'],
                    **{label: [rows['cases'][str(i)]['any'] for i in range(rear['firstMm']+1)]
                       for label,rows in [('original',rear['survey']['original']),
                                          ('alternative',rear['survey']['alternative']),
                                          ('replay',rear['recorded']['28']['pivot'])]})
                tables['pack-frames'] = tables['pack-frames']['grids']['28']['all']
                tables['pack-offset'] = tables['pack-offset']['standing']
                tables['pack-motion'] = tables['pack-motion']['grids']['28']['recorded']['pivot']
                tables['belt-front'] = {k: v['count'] for k,v in tables['belt-front']['grids']['28'].items()}
                tables['front-motion'] = {group: {k: dict(new=v['added'], removed=v['removed'], edge=v['edge']['worst'])
                                                   for k,v in rows.items()}
                                          for group, rows in tables['front-motion']['grids']['56'].items()}
                tables['panel-opposition'] = tables['panel-opposition']['turn']['shoulders']['unanimous']['inactive']
                joins = tables.pop('rim-sample')
                joins['recorded'] = tables['chest-rim']['all']
                tables['chest-rim'] = {}
                for key in ('standing', 'step', 'recorded'):
                    group = joins[key]
                    view = tables['chest-rim'][key] = dict(n=group['n'])
                    for style in ('original', 'remesh', 'direct'):
                        row = group[style]
                        view[style] = dict(edge=row['edge']['worst'], crossing=row['crossing']['n'],
                                           chest=row['chest']['n'], hits=row['hits']['n'])
                tables['share-grid'] = {key: tables['share-grid'][key]['drawings'] for key in ('survey', 'recorded')}
                tables['share-exception'] = tables['share-exception']['partial']
                tables['path-fallback'] = tables['path-fallback']['half20Axis']['ends']
                tables['step-replay'] = tables['step-replay']['agreement']
                replay = tables.pop('turn-check')['switched']
                finer = tables.pop('turn-steps')['five']
                tables['turn-check'] = {
                    n: dict(n=replay[n]['original']['n'], harness=replay[n]['original']['harness'],
                            newHip=replay[n]['original']['newHip'], smaller=finer[n]['anyNew'])
                    for n in ('28', '56')}
                choice = tables['thigh-choice']
                tables['thigh-choice'] = dict(n=choice['n'], selection=choice['selection'],
                                              survey=choice['28']['survey']['either'])
                origins = tables['head-zero']['examples']['28']
                tables['head-zero'] = {'all': origins['pooled'], **origins['byClip']}
                tables['climbs'] = climb_comparison()
                tables['waistShape'] = json.loads((ROOT / 'work/waist-shape-v1/summary.json').read_bytes())['minimax']
                sweep = json.loads((ROOT / 'work/fit-sweep-v1/summary.json').read_bytes())
                flare = json.loads((ROOT / 'work/fit-flare-v1/summary.json').read_bytes())
                tables['fitSweep'] = dict(total=sweep['valid'], independent=sweep['independent']['contact'],
                                          linked=sweep['linked']['contact'], k=flare['k'],
                                          hip=flare['hip']['contact'], fixed=flare['fixed']['contact'],
                                          preferred='hip' if flare['preferHipForDrawing'] else 'independent')
                overlay = json.loads((ROOT / 'work/articulated-overlay-v1/summary.json').read_bytes())
                runs = overlay['runs']
                tables['posture'] = dict(plot=overlay['plot'],checks=sum(r['frames']*2 for r in runs),
                    intersections={pose:sum(r['poses'][pose]['counts'].get('inside',0) for r in runs)
                                   for pose in ('closer','wider')})
                mass = json.loads((ROOT / 'work/contact-mass-v1/summary.json').read_bytes())
                centre = json.loads((ROOT / 'work/contact-centre-v1/summary.json').read_bytes())
                clearance = json.loads((ROOT / 'work/contact-clearance-v1/summary.json').read_bytes())
                lateral = json.loads((ROOT / 'work/contact-lateral-v1/summary.json').read_bytes())
                tables['lateral'] = {k: lateral[k]['off_centre'] for k in ('fixed', 'relaxed')}
                relative = json.loads((ROOT / 'work/contact-relative-v1/summary.json').read_bytes())
                tables['lateral']['relative'] = relative['off_centre']
                box = json.loads((ROOT / 'work/box-clearance-v1/summary.json').read_bytes())
                tables['box'] = {k: box[k] for k in ('centred', 'displaced')}
                tables['clearance'] = {k: clearance[k] for k in
                                       ('by_mass', 'historical_gap_mm', 'hypothetical_combined_radii_mm', 'stats')}
                moved = json.loads((ROOT / 'work/relative-clearance-v1/summary.json').read_bytes())
                tables['clearance']['displaced'] = moved['displaced']
                for layout in tables['clearance']['by_mass']:
                    layout['moved'] = [s for s in moved['viewer_scenes']
                                       if s['equipment_kg'] == layout['equipment_kg']]
                revised = {t['equipment_kg']: t for t in centre['by_mass']}
                tables['masses'] = [dict(kg=round(t['equipment_kg'], 3), passed=t['passed'],
                                         cases=len(t['shares']), minimum=min(t['shares']),
                                         revised=revised[t['equipment_kg']]['passed'],
                                         revised_min=revised[t['equipment_kg']]['minimum_share'],
                                         negative=t['negative_reaction'], nominal=t['nominal_passed'])
                                    for t in mass['trials']]
                tables['shared'] = {k: centre['common'][k] for k in ('passed', 'cases', 'minimum_share')}
                return self.reply(200, dict(board=board, revision=revision, states=STATES, sources=SOURCES, **tables))
            if route == '/health':
                return self.reply(200, {'app': 'odm-desk'})
            if route in STATIC:
                path = HERE / STATIC[route]
            elif route.removeprefix('/docs/') in SOURCES and route.startswith('/docs/'):
                path = ROOT / route[1:]
            else:
                return self.reply(404, {})
            self.reply(200, path.read_bytes(), MIME[path.suffix])
        except (OSError, ValueError):
            self.reply(500, {'error': 'Check the project files. A source is missing or unreadable.'})

    def do_POST(self):
        if (self.path != '/api/task' or self.headers.get('Host') != self.host or
                self.headers.get('Origin') != 'http://' + self.host or
                self.headers.get_content_type() != 'application/json'):
            # On Windows, closing with unread POST bytes can reset the connection
            # before the client receives the rejection. Never parse rejected data.
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if 0 < length <= 24000 and 'Transfer-Encoding' not in self.headers:
                    self.connection.settimeout(.5)
                    self.rfile.read(length)
            except (ValueError, OSError):
                pass
            return self.reply(403, {})
        try:
            length = int(self.headers['Content-Length'])
            if not 0 < length <= 24000:
                raise ValueError()
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError()
            with LOCK:
                update(payload)
            self.reply(200, {'saved': True})
        except RuntimeError as err:
            self.reply(409, {'error': str(err)})
        except (ValueError, TypeError, KeyError) as err:
            self.reply(400, {'error': str(err) or 'Check all fields and try again.'})
        except OSError:
            self.reply(500, {'error': 'Could not save the board. Check file permissions.'})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--open', action='store_true')
    parser.add_argument('--port', type=int, default=8765)
    args = parser.parse_args()
    url = f'http://127.0.0.1:{args.port}/'
    try:
        server = ThreadingHTTPServer(('127.0.0.1', args.port), Desk)
    except OSError:
        if args.open:
            with urllib.request.urlopen(url + 'health', timeout=2) as result:
                if json.load(result) == {'app': 'odm-desk'}:
                    webbrowser.open(url)
                    return
        raise
    print(url, flush=True)
    if args.open:
        webbrowser.open(url)
    server.serve_forever()


if __name__ == '__main__':
    main()
