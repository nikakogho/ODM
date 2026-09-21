# R37: recorded receiver/person 3D replay

`work/r37-finite-receiver-replay-v4/replay.html` is a self-contained, offline
replay of 203 saved frames from 0 to 1.75 s. It uses the 8-cell branch, not a
new simulation or the later finer-mesh results. The four component boundaries
match their actual physical states exactly.

The view reconstructs the cable from saved cell gradients, displays actual
receiver and harness attachment points, and derives the person segment centres
and orientations from the articulated model. Equipment and person mass remain
separate. Camera changes do not recalculate physics or magnify motion. The
segment markers are explicitly not measured anatomical silhouettes.

Three geometry tests pass: terminal/attachment recovery and mass ownership,
translation covariance without changing dimensions, and refusal of nonfinite
or nonclosing cable states. Routed straps/contact surfaces are rejected by
this exporter rather than silently drawn as straight straps or omitted.

Browser verification covered scrubbing to the final frame, playback through
completion, front/side camera controls, the normal desktop width, and 390/320 px
responsive widths. The final frame reports 30.006 mm root rise, 0.871 mm/s
person speed and 0.087 mm/s equipment speed. No browser error/warning logs or
horizontal document overflow were observed. The tested browser was in dark
mode; a separate light-mode/device/browser matrix is not claimed.

Retained revisions: V1 exported geometry but its test setup incorrectly passed
NumPy scalars to a strict native-number input; no tests ran. V2 fixed that
fixture but browser review found Windows-default decoding corrupting Unicode.
V3 reads the template as UTF-8; 320 px inspection found a clipped canvas caption.
V4 wraps that caption and was rechecked. None of these fixes changed physics.

This advances replay usability, not full R37 acceptance: there is no
launch/capture sequence, arbitrary parameter recomputation, measured body fit,
strap pressure map, CAD geometry or full dual-line/fault viewer here. The early
failed stopping gate stays visible in the narrative; subsequent ideal isolation
must not be mistaken for original 0.7 s stop success or indefinite support.

## Delayed-brake branch replay

`work/r37-delayed-receiver-replay-v1/replay.html` adds a separate 209-frame
recording through 1.78 s. It uses the delayed 8-cell chain and labels the
zero-capacity response delay from saved brake modes, rather than describing
that interval as brake application. Five geometry/phase tests pass. Browser
checks cover the 1.540/1.545 s label transition, endpoint values, playback,
front/side controls and 320 px wrapping; see its `browser-qa.md` receipt.
The older V4 replay is retained unchanged as the zero-delay baseline.
