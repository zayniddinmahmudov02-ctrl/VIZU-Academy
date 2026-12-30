type PdfDoc = import("pdfjs-dist").PDFDocumentProxy;

/** Opens a PDF with the "legacy" build of pdf.js: it carries the polyfills (Uint8Array toHex / fromBase64 …) that older Android WebViews and phone
 * browsers lack — the modern build fails there with an unreadable error. */
export async function loadPdf(url: string): Promise<PdfDoc> {
  const pdfjs = await import("pdfjs-dist/legacy/build/pdf.mjs");
  pdfjs.GlobalWorkerOptions.workerSrc = new URL("pdfjs-dist/legacy/build/pdf.worker.min.mjs", import.meta.url).toString();
  return pdfjs.getDocument({ url, withCredentials: false }).promise;
}
