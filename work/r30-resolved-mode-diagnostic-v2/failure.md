# Retained diagnostic failure

Requested meshes 128, 256, 512, 1024 through the original nodal model.
The 1024-cell construction raised `EnergyError: invalid cells` because that
model is explicitly bounded to 512. No completed report was produced.
The replacement v3 modal-only diagnostic assembles its analytical geometry
independently; the nonlinear model's domain limit remains unchanged.
