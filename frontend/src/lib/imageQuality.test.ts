import { describe, expect, it } from "vitest";
import { checkImageQuality } from "./imageQuality";

function makeSolidImage(width: number, height: number, r: number, g: number, b: number) {
  const data = new Uint8ClampedArray(width * height * 4);
  for (let i = 0; i < width * height; i++) {
    data[i * 4] = r;
    data[i * 4 + 1] = g;
    data[i * 4 + 2] = b;
    data[i * 4 + 3] = 255;
  }
  return { width, height, data };
}

function makeSharpTextLikeImage(width: number, height: number) {
  const data = new Uint8ClampedArray(width * height * 4);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      // Crisp high-contrast stripes simulating printed text rows
      const isDark = y % 12 < 3 && x % 8 < 5;
      const v = isDark ? 20 : 235;
      const idx = (y * width + x) * 4;
      data[idx] = v;
      data[idx + 1] = v;
      data[idx + 2] = v;
      data[idx + 3] = 255;
    }
  }
  return { width, height, data };
}

describe("checkImageQuality", () => {
  it("passes a sharp, well-lit, sufficiently large image", () => {
    const img = makeSharpTextLikeImage(800, 1000);
    const res = checkImageQuality(img);
    expect(res.tooSmall).toBe(false);
    expect(res.tooDark).toBe(false);
    expect(res.tooBright).toBe(false);
    expect(res.blurry).toBe(false);
    expect(res.hasIssue).toBe(false);
  });

  it("flags a small image (short side < 700 px)", () => {
    const img = makeSharpTextLikeImage(500, 900);
    const res = checkImageQuality(img);
    expect(res.tooSmall).toBe(true);
    expect(res.hasIssue).toBe(true);
  });

  it("flags a dark image (mean luminance < 70)", () => {
    const img = makeSolidImage(800, 800, 30, 30, 30);
    const res = checkImageQuality(img);
    expect(res.tooDark).toBe(true);
    expect(res.tooBright).toBe(false);
    expect(res.hasIssue).toBe(true);
  });

  it("flags an overexposed/glare image (mean luminance > 245)", () => {
    const img = makeSolidImage(800, 800, 252, 252, 252);
    const res = checkImageQuality(img);
    expect(res.tooBright).toBe(true);
    expect(res.tooDark).toBe(false);
    expect(res.hasIssue).toBe(true);
  });

  it("flags a blurred/flat image with low Laplacian variance", () => {
    const img = makeSolidImage(800, 800, 180, 180, 180);
    const res = checkImageQuality(img);
    expect(res.blurry).toBe(true);
    expect(res.tooDark).toBe(false);
    expect(res.tooBright).toBe(false);
    expect(res.hasIssue).toBe(true);
  });
});
