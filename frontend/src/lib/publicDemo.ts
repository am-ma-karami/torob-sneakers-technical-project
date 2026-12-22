/** A labeled shared sample in the public lightweight build, never a variant photo. */
export const DEMO_IMAGE = "/demo/shoe.webp";
export function publicDemo() { return import.meta.env.VITE_PUBLIC_DEMO === "true"; }
export function demoImage(src: string | null | undefined) {
  return publicDemo() ? DEMO_IMAGE : src;
}
