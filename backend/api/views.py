import os
from django.conf import settings
from google.genai import errors
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

import rag
import usage
import groq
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

    rag.reset_index()
    # count = rag.ingest(path)
    try:
        count = rag.ingest(path)
    except errors.APIError as e:
        print("Gemini error:", e)
        return Response({"error": "AI service error while indexing."}, status=e.code)

    return Response({
        "message": "Uploaded and indexed.",
        "file": file.name,
        "chunks": count,
        "total_in_index": rag.count(),
    })


@api_view(["POST"])
def ask(request):
    question = (request.data.get("question") or "").strip()
    if not question:
        return Response({"error": "Question is required."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        return Response(rag.ask(question))
    except errors.APIError as e:
        print("Gemini error:", e)
        return Response({"error": "AI service error."}, status=e.code)
    except groq.RateLimitError as e:
        print("Groq limit:", e)
        return Response({"error": "limit"}, status=429)

@api_view(["GET"])          
def usage_view(request):
    return Response(usage.get_usage())