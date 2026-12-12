// Generate the image locally. Load the encoder only when a panel needs a QR.
export async function encodeQr(payload: string): Promise<string> {
  const { default: encoder } = await import("qrcode");
  return encoder.toDataURL(payload);
}
