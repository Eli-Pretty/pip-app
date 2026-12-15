import { describe, expect, it } from "vitest";
import { moodFor } from "./mood";

const pet = (health: number, in_peril = health <= 50) => ({
  health,
  max_health: 250,
  in_peril,
});

describe("moodFor", () => {
  it.each([
    [250, "happy"],
    [150, "happy"], // 60% is the first happy value
    [149, "okay"],
    [51, "okay"],
    [50, "peril"],
    [1, "peril"],
    [0, "faint"],
  ])("health %i is %s", (health, expected) => {
    expect(moodFor(pet(health))).toBe(expected);
  });

  it("trusts the server's in_peril flag over its own arithmetic", () => {
    expect(moodFor(pet(200, true))).toBe("peril");
  });
});
