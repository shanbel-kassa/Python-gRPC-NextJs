import os
import grpc
import time
import tracemalloc
import json
import csv
from uuid import uuid4
from pathlib import Path
from multiprocessing import Process
from dotenv import load_dotenv

from rest_framework import status
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet
from rest_framework.decorators import action
from django.http import FileResponse

from grpc_service import csv_upload_pb2 as pb2
from grpc_service import csv_upload_pb2_grpc as pb2_grpc


# --- Initialization ---
load_dotenv()
STORAGE_DIR = Path('./grpc_service/storage')
JOBS_DIR = STORAGE_DIR / "jobs"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)
JOBS_DIR.mkdir(parents=True, exist_ok=True)



def count_rows(file_path: str) -> int:
    try:
        with open(file_path, newline='', encoding='utf-8') as f:
            reader = csv.reader(f)
            next(reader, None)  # skip header
            return sum(1 for _ in reader)
    except Exception:
        return 0
    
    
# --- Background Worker ---
def process_csv_via_grpc(job_id: str, file_path: str, filename: str):
    """Handles actual CSV upload to gRPC server in a background process."""
    tracemalloc.start()
    start_time = time.perf_counter()

    job_file = JOBS_DIR / f"{job_id}.json"

    def write_job(status_text, **extra):
        payload = {
            "job_id": job_id,
            "status": status_text,
            "timestamp": time.time(),
            **extra
        }
        job_file.write_text(json.dumps(payload, indent=2))

    write_job("running", file=filename)

    try:
        host = os.environ.get("GRPC_SERVER_ADDR", "localhost:50051")
        with grpc.insecure_channel(host) as channel:
            stub = pb2_grpc.CsvServiceStub(channel)

            def request_generator():
                yield pb2.UploadRequest(meta=pb2.FileMeta(filename=filename))
                with open(file_path, "rb") as f:
                    while chunk := f.read(64 * 1024):
                        yield pb2.UploadRequest(chunk=chunk)

            resp = stub.Upload(request_generator())

        # Metrics
        rows_processed = count_rows(file_path)
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        duration = time.perf_counter() - start_time

        write_job(
            "finished",
            processing_time=round(duration, 3),
            peak_memory_bytes=peak,
            file_id=resp.file_id,
            departments=resp.departments,
            download_url=resp.download_url,
            rows_processed=rows_processed
        )

    except grpc.RpcError as e:
        write_job("failed", error=f"gRPC error: {e.details()}")
    except Exception as e:
        write_job("failed", error=str(e))


# --- Main ViewSet ---
class CsvProcessingView(GenericViewSet):
    """
    API for:
      - Uploading CSVs asynchronously via gRPC (POST /api/files/upload_file/)
      - Downloading processed CSVs (GET /api/files/{file_id}/get_file/)
    """

    @action(detail=False, methods=['post'])
    def upload_file(self, request, format=None):
        """Receives a CSV upload and dispatches a background gRPC processing job."""
        upload = request.FILES.get('file')
        if not upload:
            return Response({'detail': 'No file uploaded.'}, status=status.HTTP_400_BAD_REQUEST)

        if not upload.name.endswith('.csv'):
            return Response({'detail': 'Only CSV files are allowed.'}, status=status.HTTP_400_BAD_REQUEST)

        # Save temp copy
        tmp_id = str(uuid4())
        temp_path = STORAGE_DIR / f"{tmp_id}.csv"
        with open(temp_path, "wb") as f:
            for chunk in upload.chunks():
                f.write(chunk)

        # Launch background job
        job_id = str(uuid4())
        p = Process(target=process_csv_via_grpc, args=(job_id, str(temp_path), upload.name), daemon=True)
        p.start()

        return Response({
            "job_id": job_id,
            "status": "queued",
            "message": "File is being processed asynchronously.",
            "check_status": f"/api/jobs/{job_id}/"
        }, status=status.HTTP_202_ACCEPTED)

    @action(detail=True, methods=['get'])
    def get_file(self, request, pk=None, format=None):
        """Returns processed CSV file by file_id."""
        file_id = pk
        safe_file_id = Path(file_id).name
        file_path = STORAGE_DIR / f"{safe_file_id}.csv"

        if not file_path.exists():
            return Response({'detail': f'File {file_id} not found.'}, status=status.HTTP_404_NOT_FOUND)

        return FileResponse(open(file_path, 'rb'), filename=f"{safe_file_id}.csv", content_type='text/csv')
