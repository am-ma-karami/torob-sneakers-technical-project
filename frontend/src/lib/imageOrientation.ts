import manifest from "./imageOrientation.json";

const mirrored = new Set(manifest.mirrored);
const encoder = new TextEncoder();

/** Presentation metadata is keyed to the exact reviewed source, never to a whole brand/model. */
export function mirrorShoeImage(src: string | null | undefined): boolean {
  return !!src && mirrored.has(photoFingerprint(src));
}

export function photoFingerprint(src: string): string {
  let hash = 14695981039346656037n;
  for (const byte of encoder.encode(src)) {
    hash = BigInt.asUintN(64, (hash ^ BigInt(byte)) * 1099511628211n);
  }
  return hash.toString(16).padStart(16, "0");
}
