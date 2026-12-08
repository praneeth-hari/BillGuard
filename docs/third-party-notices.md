# Third-party notices

## OCRia-nano-1 (second OCR reader)

BillGuard reads every bill with two OCR engines and combines the results (see
`backend/pipeline/ocr/ocria.py` and `backend/pipeline/extraction/ensemble.py`). The second reader is
**OCRia-nano-1** by **LlamaIndex, Inc.**, run locally through **LiteParse** (Apache-2.0) and ONNX Runtime (MIT).

- Model: <https://huggingface.co/orz99/OCRia-nano-1> (original: LlamaIndex, OCRia)
- License: OCRia-nano-1 Model License, based on the AI Pubs Open RAIL-M License. A copy is in
  [`licenses/OCRia-nano-1-LICENSE.txt`](licenses/OCRia-nano-1-LICENSE.txt).
- BillGuard does not modify the model files. It does not suggest any endorsement by LlamaIndex.

What the license means for BillGuard:

- Allowed for this project: use by an individual or organisation with under US$2 million in revenue and
  funding, that is not a competing document-parsing or OCR service.
- BillGuard is a bill-auditing tool, not a general document-parsing service, and is a student project.
- If BillGuard were ever offered commercially, the revenue/funding limit and the competing-service
  restriction would have to be checked again, or a commercial licence requested from LlamaIndex.
- Anyone who receives the model through BillGuard receives the licence copy above and is bound by its
  use restrictions.

The model is optional. Set `BILLGUARD_SECOND_READER=off` to run with the first reader only.

## RapidOCR (first OCR reader)

RapidOCR (Apache-2.0), with PaddleOCR models, runs through ONNX Runtime.
