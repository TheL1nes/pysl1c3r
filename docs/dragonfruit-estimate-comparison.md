# Dragonfruit analytic estimate check

The Dragonfruit estimator has no independent upstream estimate command for
its automatic support generator. `test_dragonfruit_estimate_matches_analytic_box`
checks the installed native binding against independently calculated geometry
and timing for a 1 × 1 × 2 mm box, with and without one vertical support.
Both cases passed on Linux x86_64 and macOS 27 arm64.

The model volume is 2 mm³. With support enabled, the 5 mm column consists of
a 0.8 mm frustum with radii 1.5 and 0.5 mm, a 3.2 mm cylinder of radius
0.5 mm, and a 1 mm frustum with radii 0.5 and 0.2 mm. Using the circular
frustum formula `πh(R² + Rr + r²)/3`, their total is
5.64439480095 mm³. At 1.13 g/ml, the combined 7.64439480095 mm³ is
0.00863816613 g. The unexported estimate is compared to these values;
the test also checks that no output file is created.

At 0.05 mm per layer, the box has 40 layers without supports and 140 with
the 5 mm elevation. Five bottom layers at 30 s, the remaining layers at
2 s, 8 mm lift and retract at 360 mm/min, and waits of 0.5 and 1.25 s
give 396.666667 s and 1038.333333 s respectively. This checks the
estimator's documented single-stage motion model; it is not a measurement
of a physical printer or a comparison with an upstream Dragonfruit estimate.
Overlapping supports and the Sappho export are covered separately in the
integration suite and README.
