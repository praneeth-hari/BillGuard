export interface ImageDataLike {
  width: number;
  height: number;
  data: Uint8ClampedArray | number[];
}

export interface ImageQualityDetails {
  width: number;
  height: number;
  shortSide: number;
  meanLuminance: number;
  laplacianVariance: number;
}

export interface ImageQualityResult {
  tooSmall: boolean;
  tooDark: boolean;
  tooBright: boolean;
  blurry: boolean;
  hasIssue: boolean;
  details: ImageQualityDetails;
}

export const MIN_SHORT_SIDE_PX = 700;
export const MIN_MEAN_LUMINANCE = 70;
export const MAX_MEAN_LUMINANCE = 245;
export const BLUR_LAPLACIAN_THRESHOLD = 800;
const LAPLACIAN_TARGET_WIDTH = 800;

export function checkImageQuality(imageData: ImageDataLike): ImageQualityResult {
  const { width, height, data } = imageData;
  const shortSide = Math.min(width, height);
  const totalPixels = width * height;

  if (width <= 0 || height <= 0 || totalPixels === 0) {
    return {
      tooSmall: true,
      tooDark: true,
      tooBright: false,
      blurry: true,
      hasIssue: true,
      details: {
        width,
        height,
        shortSide,
        meanLuminance: 0,
        laplacianVariance: 0,
      },
    };
  }

  const gray = new Float64Array(totalPixels);
  let lumSum = 0;
  for (let i = 0; i < totalPixels; i++) {
    const idx = i * 4;
    const r = data[idx] ?? 0;
    const g = data[idx + 1] ?? 0;
    const b = data[idx + 2] ?? 0;
    const lum = 0.299 * r + 0.587 * g + 0.114 * b;
    gray[i] = lum;
    lumSum += lum;
  }
  const meanLuminance = lumSum / totalPixels;

  let scaled = gray;
  let sw = width;
  let sh = height;
  if (width > LAPLACIAN_TARGET_WIDTH) {
    sw = LAPLACIAN_TARGET_WIDTH;
    sh = Math.max(1, Math.round((height * LAPLACIAN_TARGET_WIDTH) / width));
    scaled = new Float64Array(sw * sh);
    const xRatio = width / sw;
    const yRatio = height / sh;
    for (let y = 0; y < sh; y++) {
      const srcY = Math.min(height - 1, Math.floor(y * yRatio));
      for (let x = 0; x < sw; x++) {
        const srcX = Math.min(width - 1, Math.floor(x * xRatio));
        scaled[y * sw + x] = gray[srcY * width + srcX];
      }
    }
  }

  let laplacianVariance = 0;
  if (sw >= 3 && sh >= 3) {
    const count = (sw - 2) * (sh - 2);
    let sum = 0;
    let sumSq = 0;
    for (let y = 1; y < sh - 1; y++) {
      const row = y * sw;
      for (let x = 1; x < sw - 1; x++) {
        const lap =
          scaled[row - sw + x] +
          scaled[row + sw + x] +
          scaled[row + x - 1] +
          scaled[row + x + 1] -
          4 * scaled[row + x];
        sum += lap;
        sumSq += lap * lap;
      }
    }
    const mean = sum / count;
    laplacianVariance = Math.max(0, sumSq / count - mean * mean);
  }

  const tooSmall = shortSide < MIN_SHORT_SIDE_PX;
  const tooDark = meanLuminance < MIN_MEAN_LUMINANCE;
  const tooBright = meanLuminance > MAX_MEAN_LUMINANCE;
  const blurry = laplacianVariance < BLUR_LAPLACIAN_THRESHOLD;

  return {
    tooSmall,
    tooDark,
    tooBright,
    blurry,
    hasIssue: tooSmall || tooDark || tooBright || blurry,
    details: {
      width,
      height,
      shortSide,
      meanLuminance,
      laplacianVariance,
    },
  };
}

function nextFrame(): Promise<void> {
  return new Promise((resolve) => {
    if (typeof requestAnimationFrame === "function") {
      requestAnimationFrame(() => resolve());
    } else {
      window.setTimeout(resolve, 0);
    }
  });
}

export async function inspectImageFileQuality(file: File): Promise<ImageQualityResult | null> {
  const isImage =
    file.type.startsWith("image/") || /\.(png|jpe?g|webp)$/i.test(file.name);
  if (!isImage) {
    return null;
  }

  const url = URL.createObjectURL(file);
  try {
    const img = await new Promise<HTMLImageElement>((resolve, reject) => {
      const el = new Image();
      el.onload = () => resolve(el);
      el.onerror = () => reject(new Error("Could not decode image."));
      el.src = url;
    });

    await nextFrame();

    const canvas = document.createElement("canvas");
    canvas.width = img.naturalWidth || img.width;
    canvas.height = img.naturalHeight || img.height;
    const ctx = canvas.getContext("2d");
    if (!ctx) {
      return null;
    }
    ctx.drawImage(img, 0, 0);

    await nextFrame();
    const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
    return checkImageQuality(imageData);
  } catch {
    return null;
  } finally {
    URL.revokeObjectURL(url);
  }
}
