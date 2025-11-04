import os
import django
import sys
from pathlib import Path
import unittest
from django.urls import reverse
from django.test import TestCase
from rest_framework import status
from unittest.mock import patch, MagicMock
from io import BytesIO

# --- NEW: Import the standard Django class for mock file uploads ---
from django.core.files.uploadedfile import SimpleUploadedFile

# --- 1. CONFIGURE DJANGO SETTINGS (REMAINS) ---
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'gateway.settings') 
try:
    django.setup() 
except Exception as e:
    print(f"Django setup failed: {e}")
    sys.exit(1)

# --- 2. CONFIGURE GRPC PATH (REMAINS) ---
GRPC_SERVICE_DIR = Path(__file__).resolve().parent.parent.parent / 'grpc_service'
if str(GRPC_SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(GRPC_SERVICE_DIR))
    
# Protobuf imports 
import csv_upload_pb2 as pb2 


# --- Helper Function for Non-Blocking Mock Execution ---
def consume_generator_and_return(generator_args, response):
    """
    Consumes the generator (the first argument) synchronously to prevent the test runner from hanging.
    """
    for _ in generator_args[0]:
        pass 
    return response


# --- Helper Class for gRPC Error Mocking ---
class MockRpcError(Exception):
    def details(self):
        return "gRPC server failed to connect."
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        return False


class CsvFileViewTest(TestCase):
    """Tests for the CsvFileViewSet (HTTP API Gateway integration)."""

    client = TestCase.client_class(enforce_csrf_checks=False) 
    
    def setUp(self):
        self.upload_url = reverse('csv-file-processing-upload-file')
        
    def create_mock_file(self, filename='test.csv', content=b'A,B,C\n1,2,3'):
        """
        FIX: Helper now returns a SimpleUploadedFile instance.
        This guarantees request.FILES is correctly populated.
        """
        return SimpleUploadedFile(
            filename,
            content,
            content_type='text/csv' if filename.endswith('.csv') else 'application/octet-stream'
        )
    
    # -------------------------------------------------------------------
    # Test 1: Successful Upload
    # -------------------------------------------------------------------
    @patch('gateway.views.grpc')
    def test_successful_csv_upload(self, mock_grpc):
        """Tests a successful file upload and gRPC response."""
        
        mock_response = pb2.UploadResponse(
            file_id="mock-file-123",
            download_url="http://localhost:8002/api/files/mock-file-123/get_file/", 
            departments=5
        )
        
        mock_stub = MagicMock()
        mock_stub.Upload.side_effect = lambda *args: consume_generator_and_return(args, mock_response)
        
        mock_channel = MagicMock()
        mock_channel.__enter__.return_value = mock_stub
        mock_channel.__exit__.return_value = False
        mock_grpc.insecure_channel.return_value = mock_channel

        # FIX: Call the new SimpleUploadedFile helper
        test_file = self.create_mock_file(filename='sales_data.csv', content=b'Dept, Sales\nA,10')
        
        response = self.client.post(
            self.upload_url,
            {'file': test_file}, # Passes SimpleUploadedFile instance
            format='multipart'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.json()['file_id'], 'mock-file-123')
        mock_stub.Upload.assert_called_once()
    
    # -------------------------------------------------------------------
    # Test 2: Input Validation Failure
    # -------------------------------------------------------------------
    def test_invalid_file_type(self):
        """Tests that non-CSV files are rejected."""
        
        # FIX: Call the new SimpleUploadedFile helper (uses non-CSV content type)
        test_file = self.create_mock_file(filename='image.jpg', content=b'some binary data')
        
        response = self.client.post(
            self.upload_url,
            {'file': test_file}, 
            format='multipart'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Only CSV files are allowed', response.json().get('detail'))
    
    # -------------------------------------------------------------------
    # Test 3: gRPC Server Unavailable (The Hang Fix)
    # -------------------------------------------------------------------
    @patch('gateway.views.grpc')
    def test_grpc_server_unavailable(self, mock_grpc):
        """Tests handling of a connection error to the gRPC server."""
        
        mock_grpc.RpcError = MockRpcError 
        
        mock_stub = MagicMock()
        mock_stub.Upload.side_effect = MockRpcError() 
        
        mock_channel = MagicMock()
        mock_channel.__enter__.return_value = mock_stub
        mock_channel.__exit__.return_value = False 
        mock_grpc.insecure_channel.return_value = mock_channel
        
        # FIX: Call the new SimpleUploadedFile helper
        test_file = self.create_mock_file(content=b'A,10')
        
        response = self.client.post(
            self.upload_url,
            {'file': test_file}, 
            format='multipart'
        )

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertIn('gRPC server error', response.json().get('detail'))