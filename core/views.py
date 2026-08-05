import io
import time
import logging,ast,json
from pathlib import path
from PIL import Image
from models import *
from tasks import *

from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from django.db import transaction
from django.contrib.auth.models import User
from django.shortcuts import render
from django.http import FileResponse
from django.conf import settings
from django.core.files.base import ContentFile
from django.shortcuts import get_object_or_404

logger = logging.getLogger(__name__)



def parse_level_map(raw_value):
    if isinstance(raw_value, dict):
        parsed = raw_value

    elif raw_value is None:
        return {}

    elif isinstance(raw_value, str):
        text = raw_value.strip()

        if not text:
            return {}

        parsed = None

        try:
            parsed = json.loads(text)

        except Exception:
            try:
                # JSON না হলে Python dictionary string হিসেবে parse করার চেষ্টা করো
                parsed = ast.literal_eval(text)

            except Exception:
                # কোনোটাই parse না হলে খালি dictionary return করো
                return {}

    # raw_value যদি dict, string বা None কোনোটাই না হয়
    else:
        # খালি dictionary return করো
        return {}

    # parse করার পরে result dictionary কিনা check করো
    if not isinstance(parsed, dict):
        # dictionary না হলে খালি dictionary return করো
        return {}
    
    normalized = {}

    for level in ['N5', 'N4', 'N3', 'N2', 'N1']:
        value = parsed.get(level)

        if value is None:
            value = parsed.get(level.lower())

        normalized[level] = value if isinstance(value,str) else ''

    return normalized

def dashboard(request):
    index_path = path(settings.BASE_DIR) / 'AI_detection_sentence_maker' / 'index.html'
    return FileResponse(index_path.open('rb'), content_type = 'text/html; charset=utf-8')


# Create your views here.
class ImageUploadView(APIView):

    def post(self, request, *args, **kwargs):
        start_time = time.time()

        image_file = request.FILES.get('image')
        if not image_file:
            return Response({"Error: No image provided:"}, status = status.HTTP_400_BAD_REQUEST)

        image = Image.open(image_file)

        pure_image = Image.new(image.mode, image.size)
        pure_image.putdata(image.getdata())

        buffer = io.BytesIO()
        img_format = image.format if image.format else 'JPEG'
        pure_image.save(buffer, format=img_format)

        cleaned_file = ContentFile(buffer.getvalue(), name=image_file.name)
        try:
            with transaction.atomic():
                if request.user and request.user.is_authenticated:
                    user = request.user
                else:
                    user = User.objects.first()
                    if not user:
                        user = User.objects.create_user(username = 'demo_user', password = "abcde")

                document = Document.objects.create(
                    user = user,
                    file_path = cleaned_file
                )

                job = ProcessingJob.objects.create(
                    document = document,
                    status = JobStatus.PENDING,
                    progress = 0
                )

                latency = (time.time() - start_time) * 1000
                ProcessingLog.objects.create(
                    job = job,
                    log_level = "INFO",
                    triad_type = AITriadLayer.EXECUTING,
                    message = f"Image Upload recieved, EXIF metadata stripped.Document ID:{document.id}",
                    latency_ms = latency
                )

                transaction.on_commit(lambda:
                   process_ai_pipeline.delay(str(job.id))
                )
            return Response({
                "message":"Image uploaded successfully.AI processing started.....",
                "job_id": str(job.id),
                "status":job.status
            }, status = status.HTTP_202_ACCEPTED)
        
        except Exception as e:
            logger.error(f"Upload and processing setup failed: {str(e)}")
            latency = (time.time() - start_time) * 1000

            temp_job = job if 'job' in locals() else None
            ProcessingLog.objects.create(
                job = temp_job,
                log_level = "ERROR",
                triad_type = AITriadLayer.CONTROLLING,
                message = f"Critical error during upload or memory handling: {str(e)}"

            )
            return Response({"Error":"Failed to process image metadata."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        


class JobStatus(APIView):
    def get(self, request, job_id):
        job = get_object_or_404(ProcessingJob, id = job_id)

        print("=" * 50)
        print("JOB STATUS:", job.status)
        print("JOB PROGRESS: ", job.progress)

        analysis = DocumentAnalysis.objects.filter(document = job.document).first()
        print("ANALYSIS:", analysis)

        if analysis:
            print("LABEL:", analysis.detected_label)
            print("SENTENCE:", analysis.gemini_sentence)

        response_data ={
            "status":job.status,
            "progress": job.progress
        }

        if job.status == JobStatus.COMPLETED:
            if analysis:
                response_data["analysis"] = {
                    "detected_label":analysis.detected_label,
                    "gemini_sentence":parse_level_map(analysis.gemini_sentence),
                    "translation":parse_level_map(analysis.translation),
                    "pitch_curve_data":analysis.pitch_curve_data
                }
        return Response(response_data)
    

class LatestResultView(APIView):
    def get(self, request):
        job = ProcessingJob.objects.order_by("-created_at").first()

        if not job:
            return Response({"error":"No Job found"}, status=404)

        analysis = job.document.analysis.first()

        if not analysis:
            return Response({"error": "Analysis not ready"}, status = 404)

        return Response({
            "analysis":{
                "detected_label":analysis.detected_label,
                "gemini_sentence":parse_level_map(analysis.gemini_sentence),
                "translation":parse_level_map(analysis.translation),
                "pitch_curve_data":analysis.pitch_curve_data

            }
        })
    








         



