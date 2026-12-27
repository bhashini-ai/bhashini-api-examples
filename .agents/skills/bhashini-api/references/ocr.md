# OCR and searchable PDFs

Send a scanned image or PDF as multipart field file to POST /v1/ocr.
Store the returned XML before deriving text or a PDF. Parse with external
entities, DTDs and network resolution disabled. Preserve Unicode, page
boundaries and word order.

To make a searchable PDF from saved results, send the raw XML bytes to
POST /v1/ocr/text-pdf with Content-Type application/xml. Do not wrap it in
JSON or multipart, or repeat OCR. Expect application/pdf. Check the response
and PDF signature before publishing it. Store documents privately and avoid
logging recognized text.
