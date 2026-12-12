import os
from django.conf import settings
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

import rag

UPLOAD_DIR = os.path.join(settings.BASE_DIR, "docs")
os.makedirs(UPLOAD_DIR, exist_ok=True)


@api_view(["POST"])
def upload(request):
    file = request.FILES.get("file")
    if not file or not file.name.lower().endswith(".pdf"):
        return Response({"error": "Please upload a PDF file."}, status=status.HTTP_400_BAD_REQUEST)

    path = os.path.join(UPLOAD_DIR, os.path.basename(file.name))
    with open(path, "wb") as f:
        for chunk in file.chunks():
            f.write(chunk)

    count = rag.ingest(path)
    if count == 0:
        return Response({"error": "No text found in this PDF (scanned image?)."}, status=status.HTTP_400_BAD_REQUEST)

    return Response({"message": "Uploaded and indexed.", "file": file.name, "chunks": count})


@api_view(["POST"])
def ask(request):
    question = (request.data.get("question") or "").strip()
    if not question:
        return Response({"error": "Question is required."}, status=status.HTTP_400_BAD_REQUEST)

    return Response(rag.ask(question))