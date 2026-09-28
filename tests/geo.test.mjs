import test from "node:test";
import assert from "node:assert/strict";
import {
  milesBetween,
  withinRadius,
  parseRadius,
  MILES_TO_METERS,
} from "../career_platform/static/career_platform/geo.js";
test("distance handles equal points, symmetry, antipodes and date line", () => {
  assert.equal(milesBetween(0, 0, 0, 0), 0);
  assert.ok(Math.abs(milesBetween(0, 0, 1, 0) - 69.094) < 0.01);
  assert.equal(milesBetween(33, -84, 42, -71), milesBetween(42, -71, 33, -84));
  assert.ok(Number.isFinite(milesBetween(90, 0, -90, 180)));
  assert.ok(milesBetween(0, 179.99, 0, -179.99) < 2);
});
test("radius is inclusive and any-distance resets filtering", () => {
  assert.equal(withinRadius(10, 10), true);
  assert.equal(withinRadius(10.0001, 10), false);
  assert.equal(withinRadius(1000, null), true);
  assert.equal(10 * MILES_TO_METERS, 16093.44);
});
test("stored preferences only accept offered positive radii", () => {
  for (const value of ["", null, "NaN", "-1", "Infinity", "10000", "10junk"])
    assert.equal(parseRadius(value), null);
  assert.equal(parseRadius("10"), 10);
});
